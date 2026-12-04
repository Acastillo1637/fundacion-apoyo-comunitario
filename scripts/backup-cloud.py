"""Create an encrypted PostgreSQL + private Storage backup, never uploading it."""
import argparse
import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MAGIC = b'FACBACKUP1\n'


def private_directory(path):
    path.mkdir(parents=True, exist_ok=False, mode=0o700)
    if os.name == 'nt':
        import ctypes
        user = subprocess.check_output(['whoami', '/user', '/fo', 'csv', '/nh'], text=True)
        import csv
        sid = next(csv.reader([user.strip()]))[1]
        subprocess.run(['icacls', str(path), '/inheritance:r', '/grant:r', f'*{sid}:(OI)(CI)F'],
                       check=True, stdout=subprocess.DEVNULL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--env-file', type=Path, required=True)
    parser.add_argument('--ca-file', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--key-dir', type=Path, required=True)
    parser.add_argument('--allow-missing-documents', action='store_true',
                        help='Crear copia explícitamente incompleta si faltan originales; nunca los inventa.')
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location('production_env', ROOT/'scripts/production-manage.py')
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    values = reader.read_env(args.env_file)
    values['POSTGRES_SSLMODE'] = 'verify-full'
    values['POSTGRES_SSLROOTCERT'] = str(args.ca_file.resolve(strict=True))
    os.environ.update(values)
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
    sys.path.insert(0, str(ROOT/'backend'))
    import django
    django.setup()
    from django.db import connection
    from django.conf import settings
    from documents.supabase_storage import SupabasePrivateStorage
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import psycopg
    from psycopg import sql

    assert settings.DOCUMENT_STORAGE_BACKEND == 'supabase', 'Se requiere Storage privado de Supabase.'
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+secrets.token_hex(4)
    output = args.output_dir.resolve()/stamp
    keys = args.key_dir.resolve()/stamp
    assert not (keys == output or keys.is_relative_to(output) or output.is_relative_to(keys))
    private_directory(output)
    private_directory(keys)
    work = output/'private-work'
    private_directory(work)
    manifest = {'format': 1, 'created_utc': stamp, 'schema': 'public', 'files': [],
                'limitations': ['No incluye esquemas internos de Supabase, roles del proveedor ni secretos.',
                                'Storage no ofrece snapshot transaccional conjunto con PostgreSQL.']}
    params = connection.get_connection_params()
    params['port'] = 5432 if str(params.get('port')) == '6543' else params.get('port', 5432)
    params['connect_timeout'] = 20
    env = dict(os.environ, PGHOST=params['host'], PGPORT=str(params['port']),
               PGUSER=params['user'], PGPASSWORD=params['password'], PGDATABASE=params['dbname'],
               PGSSLMODE='verify-full', PGSSLROOTCERT=str(args.ca_file.resolve()), PGCONNECT_TIMEOUT='20')
    dump = work/'database.dump'
    with psycopg.connect(**params) as source:
        source.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        snapshot = source.execute('SELECT pg_export_snapshot()').fetchone()[0]
        tables = source.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename").fetchall()
        manifest['tables'] = {name: source.execute(sql.SQL('SELECT count(*) FROM public.{}').format(sql.Identifier(name))).fetchone()[0] for name, in tables}
        docs = source.execute('SELECT storage_key, checksum FROM documents_volunteerdocument WHERE original_unavailable_at IS NULL').fetchall()
        declared = source.execute('SELECT storage_key FROM documents_volunteerdocument WHERE original_unavailable_at IS NOT NULL').fetchall()
        manifest['declared_unavailable_originals'] = [row[0] for row in declared]
        subprocess.run(['pg_dump', '--format=custom', '--schema=public', '--no-owner', '--no-acl',
                        '--snapshot='+snapshot, '--file', str(dump)], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    storage = SupabasePrivateStorage()
    storage.check_private_bucket()
    names = set()
    offset = 0
    while True:
        page = json.loads(storage.request('POST', '/object/list/'+storage.bucket,
                          json.dumps({'prefix': '', 'limit': 100, 'offset': offset,
                                      'sortBy': {'column': 'name', 'order': 'asc'}}).encode(), limit=1024*1024))
        if not isinstance(page, list):
            raise ValueError('Listado de Storage inválido.')
        for item in page:
            names.add(storage.validate_name(item['name']))
        if len(page) < 100:
            break
        offset += len(page)
    missing = [name for name, checksum in docs if name not in names]
    if missing and not args.allow_missing_documents:
        raise ValueError('Faltan documentos referenciados por la base.')
    manifest['missing_documents'] = missing
    manifest['complete'] = not missing
    manifest['all_historical_originals_available'] = not missing and not declared
    expected = dict(docs)
    folder = work/'documents'
    folder.mkdir()
    for name in sorted(names):
        data = storage.open(name).read()
        digest = hashlib.sha256(data).hexdigest()
        if name in expected and digest != expected[name]:
            raise ValueError('Un documento no coincide con su hash registrado.')
        (folder/name).write_bytes(data)
    for path in sorted(work.rglob('*')):
        if path.is_file():
            manifest['files'].append({'path': path.relative_to(work).as_posix(),
                                      'bytes': path.stat().st_size,
                                      'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    manifest['document_count'] = len(names)
    (work/'manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
    content = io.BytesIO()
    with zipfile.ZipFile(content, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(work.rglob('*')):
            if path.is_file():
                archive.write(path, path.relative_to(work).as_posix())
    if content.tell() > 512*1024*1024:
        raise ValueError('Respaldo demasiado grande para este procedimiento.')
    key = AESGCM.generate_key(bit_length=256)
    key_file = keys/'recovery.key'
    key_file.write_bytes(base64.urlsafe_b64encode(key))
    nonce = secrets.token_bytes(12)
    encrypted = MAGIC+nonce+AESGCM(key).encrypt(nonce, content.getvalue(), MAGIC)
    backup = output/'fundacion-backup.facbackup'
    backup.write_bytes(encrypted)
    # Verify decryptability and all archived hashes before removing working files.
    decoded = AESGCM(base64.urlsafe_b64decode(key_file.read_bytes())).decrypt(encrypted[len(MAGIC):len(MAGIC)+12], encrypted[len(MAGIC)+12:], MAGIC)
    with zipfile.ZipFile(io.BytesIO(decoded)) as archive:
        for item in manifest['files']:
            assert hashlib.sha256(archive.read(item['path'])).hexdigest() == item['sha256']
    (output/'sha256.txt').write_text(hashlib.sha256(encrypted).hexdigest()+'  '+backup.name+'\n')
    # Only the newly created, validated work directory is removed.
    assert work.resolve().parent == output and work.name == 'private-work'
    shutil.rmtree(work)
    print(json.dumps({'backup': str(backup), 'key_file': str(key_file),
                      'tables': len(manifest['tables']), 'documents': len(names),
                      'missing_documents': len(missing), 'complete': not missing, 'integrity': 'verified'}))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('Respaldo no completado: '+type(error).__name__+'. Revisa configuración y conserva cualquier archivo parcial en privado.', file=sys.stderr)
        sys.exit(1)
