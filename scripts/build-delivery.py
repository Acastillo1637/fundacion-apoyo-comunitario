"""Rebuild the documentation bundle from current public, repository-owned files."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'docs/entrega/Evidencias_entrega_PRO12.zip'


def main():
    files = [ROOT / 'README.md', ROOT / '.env.example',
             ROOT / 'config/retention-policy.json', ROOT / 'config/shared-database.env.example',
             ROOT / 'deploy/fundacion.service.example', ROOT / 'deploy/nginx-course.conf.example']
    files += [path for path in (ROOT / 'docs').rglob('*')
              if path.is_file() and not path.name.startswith('~$') and path.suffix.lower() in {'.md', '.pdf', '.docx', '.sha256', '.json', '.txt', '.jpg', '.png'}
              and path != OUTPUT.with_suffix('.zip.sha256')]
    manifest = {'edition': '1.2', 'scope': 'current_documentation_and_dated_evidence', 'files': []}
    with zipfile.ZipFile(OUTPUT, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(set(files)):
            if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
                raise ValueError('La entrega no admite enlaces ni archivos fuera del proyecto.')
            name = path.relative_to(ROOT).as_posix()
            if path.name.startswith('.env') and path.name != '.env.example':
                raise ValueError('La entrega no admite entornos privados.')
            data = path.read_bytes()
            archive.writestr(name, data)
            manifest['files'].append({'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
        archive.writestr('MANIFEST.json', json.dumps(manifest, ensure_ascii=False, indent=2))
        archive.writestr('LEEME.txt',
            'Fundación Apoyo Comunitario, PRO-12. Entrega documental vigente.\n'
            'Abrir docs/ENTREGA_PRO12.md para ver los documentos y pendientes.\n'
            'Manuales actuales en docs/entrega; no se incluyen ediciones anteriores.\n'
            'Las evidencias conservan fechas y versiones de las comprobaciones reales.\n'
            'El paquete no contiene datos operativos, credenciales ni claves de recuperación.\n'
            'No es un respaldo de base de datos ni una publicación del servidor.\n')
    with zipfile.ZipFile(OUTPUT) as archive:
        assert archive.testzip() is None
        for row in manifest['files']:
            data = archive.read(row['path'])
            assert len(data) == row['bytes'] and hashlib.sha256(data).hexdigest() == row['sha256']
    OUTPUT.with_suffix('.zip.sha256').write_bytes(
        (hashlib.sha256(OUTPUT.read_bytes()).hexdigest() + '  ' + OUTPUT.name + '\n').encode('ascii'))
    print(f'Entrega comprobada: {len(manifest["files"])} archivos y dos índices; manuales vigentes, hashes coincidentes.')


if __name__ == '__main__':
    main()
