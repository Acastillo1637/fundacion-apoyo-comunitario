"""Decrypt and restore a backup into a new, temporary localhost PostgreSQL cluster."""
import argparse
import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import secrets
import shutil
import socket
import subprocess
import sys
import zipfile

spec = importlib.util.spec_from_file_location('backup_cloud', Path(__file__).with_name('backup-cloud.py'))
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backup', type=Path, required=True)
    parser.add_argument('--key-file', type=Path, required=True)
    parser.add_argument('--work-dir', type=Path, required=True)
    args = parser.parse_args()
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import psycopg
    from psycopg import sql
    encrypted = args.backup.read_bytes()
    assert encrypted.startswith(backup.MAGIC)
    n = len(backup.MAGIC)
    data = AESGCM(base64.urlsafe_b64decode(args.key_file.read_bytes())).decrypt(
        encrypted[n:n+12], encrypted[n+12:], backup.MAGIC)
    archive = zipfile.ZipFile(io.BytesIO(data))
    manifest = json.loads(archive.read('manifest.json'))
    work = args.work_dir.resolve()/('restore-'+secrets.token_hex(8))
    backup.private_directory(work)
    started = False
    pg_ctl = str(Path(shutil.which('pg_restore')).with_name('pg_ctl.exe' if os.name == 'nt' else 'pg_ctl'))
    initdb = str(Path(pg_ctl).with_name('initdb.exe' if os.name == 'nt' else 'initdb'))
    cluster = work/'cluster'
    password = secrets.token_urlsafe(32)
    password_file = work/'password'
    password_file.write_text(password, encoding='utf-8')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    env = dict(os.environ, PGHOST='127.0.0.1', PGPORT=str(port), PGUSER='restore_check',
               PGDATABASE='postgres', PGPASSWORD=password, PGSSLMODE='disable', PGCONNECT_TIMEOUT='5')
    # Clear inherited connection redirections: this process must only contact the isolated cluster.
    for name in ['PGSERVICE', 'PGSERVICEFILE', 'PGHOSTADDR', 'PGOPTIONS', 'PGSSLROOTCERT']:
        env.pop(name, None)
    def run(command):
        return subprocess.run(command, env=env, check=True, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL)
    try:
        for item in manifest['files']:
            name = PurePosixPath(item['path'])
            assert not name.is_absolute() and '..' not in name.parts
            payload = archive.read(item['path'])
            assert len(payload) == item['bytes'] and hashlib.sha256(payload).hexdigest() == item['sha256']
            target = work/'content'/item['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload)
        run([initdb, '-D', str(cluster), '-U', 'restore_check', '--pwfile', str(password_file),
             '--auth=scram-sha-256', '--encoding=UTF8', '--locale=C'])
        run([pg_ctl, '-D', str(cluster), '-l', str(work/'postgres.log'),
             '-o', f'-h 127.0.0.1 -p {port}', '-w', 'start'])
        started = True
        dump = work/'content/database.dump'
        entries = subprocess.check_output(['pg_restore', '--list', str(dump)], env=env, text=True)
        import re
        listing = work/'restore-list'
        listing.write_text('\n'.join(line for line in entries.splitlines()
                           if not re.match(r'^\d+; \d+ \d+ SCHEMA - public ', line)), encoding='utf-8')
        run(['pg_restore', '--use-list', str(listing), '--exit-on-error', '--single-transaction',
             '--no-owner', '--no-acl', '--dbname=postgres', str(dump)])
        with psycopg.connect(host='127.0.0.1', port=port, dbname='postgres', user='restore_check',
                             password=password, sslmode='disable') as conn:
            for name, count in manifest['tables'].items():
                actual = conn.execute(sql.SQL('SELECT count(*) FROM public.{}').format(sql.Identifier(name))).fetchone()[0]
                assert actual == count, 'El conteo restaurado no coincide.'
            has_incidents = conn.execute("SELECT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public' AND table_name='documents_volunteerdocument' AND column_name='original_unavailable_at')").fetchone()[0]
            document_query = 'SELECT storage_key, checksum FROM documents_volunteerdocument'
            if has_incidents:
                document_query += ' WHERE original_unavailable_at IS NULL'
            for name, checksum in conn.execute(document_query):
                if name in manifest.get('missing_documents', []):
                    continue
                assert hashlib.sha256((work/'content/documents'/name).read_bytes()).hexdigest() == checksum
            declared = {row[0] for row in conn.execute('SELECT storage_key FROM documents_volunteerdocument WHERE original_unavailable_at IS NOT NULL')} if has_incidents else set()
            assert declared == set(manifest.get('declared_unavailable_originals', []))
        report = {'result': 'restored_and_verified', 'tables': len(manifest['tables']),
                  'documents': manifest['document_count'],
                  'complete': manifest.get('complete', False),
                  'missing_documents': len(manifest.get('missing_documents', [])),
                  'declared_unavailable_originals': len(manifest.get('declared_unavailable_originals', [])),
                  'all_historical_originals_available': manifest.get('all_historical_originals_available', False),
                  'backup_sha256': hashlib.sha256(encrypted).hexdigest(),
                  'target': 'temporary_localhost_cluster', 'source_modified': False}
        args.backup.with_suffix('.verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report))
    finally:
        if started:
            subprocess.run([pg_ctl, '-D', str(cluster), '-m', 'fast', '-w', 'stop'],
                           env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # This is only the newly created disposable recovery target, never a supplied DB.
        assert work.parent == args.work_dir.resolve() and work.name.startswith('restore-')
        shutil.rmtree(work)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('Verificación no completada: '+type(error).__name__+'. No se modificó la base de origen.', file=sys.stderr)
        sys.exit(1)
