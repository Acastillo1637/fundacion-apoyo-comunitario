"""Linux-only syntax check of the course proxy using temporary loopback paths."""
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile

if sys.platform == 'win32':
    raise SystemExit('La comprobación Nginx se ejecuta en Linux mediante GitHub Actions.')
if not shutil.which('nginx'):
    raise SystemExit('Se requiere nginx instalado para comprobar la plantilla.')
root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='fundacion-nginx-') as directory:
    folder = Path(directory)
    # CI is unprivileged: validate identical server blocks on disposable
    # loopback ports, without binding the host's public port 80.
    with socket.socket() as available:
        available.bind(('127.0.0.1', 0))
        port = available.getsockname()[1]
    temporary_paths = '\n'.join(f'{name}_temp_path {folder}/{name};' for name in ['client_body', 'proxy', 'fastcgi', 'uwsgi', 'scgi'])
    config = folder/'nginx.conf'
    template = (root/'deploy/nginx-course.conf.example').read_text(encoding='utf-8')
    template = template.replace('/var/log/nginx/fundacion-access.log', str(folder/'access.log'))
    template = template.replace('listen 80', f'listen 127.0.0.1:{port}')
    config.write_text(f'error_log stderr;\npid {folder}/nginx.pid;\nevents {{}}\nhttp {{\naccess_log off;\n{temporary_paths}\n{template}\n}}\n', encoding='utf-8')
    subprocess.run(['nginx', '-e', 'stderr', '-t', '-p', str(folder), '-c', str(config)], check=True)
    print('Plantilla del curso válida; comprobación aislada sin claves de producción.')
