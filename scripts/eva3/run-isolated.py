"""Create, exercise and stop an entirely disposable local PostgreSQL/Django stack.

No .env file is loaded, no target URL is accepted, no shared database is used.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
from urllib.error import HTTPError

from http_load import run

ROOT = Path(__file__).resolve().parents[2]


def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--levels', nargs='+', type=int, choices=[5,10,25,50,100], default=[5,10,25,50,100])
    parser.add_argument('--seconds', type=int, default=15)
    parser.add_argument('--tests-only', action='store_true', help='Ejecuta checks y la suite backend completa sin iniciar carga HTTP.')
    parser.add_argument('--shared-budgets', action='store_true', help='Conserva los contadores entre niveles para observar límites acumulados.')
    parser.add_argument('--benchmark-finalization', action='store_true', help='Compara finalización automática con Git HEAD en la base efímera.')
    parser.add_argument('--burst', action='store_true', help='Sin inicio gradual; registra también fallos de transporte o acceso.')
    parser.add_argument('--pg-bin', type=Path, default=Path('C:/Program Files/PostgreSQL/17/bin') if os.name=='nt' else Path('/usr/lib/postgresql/17/bin'))
    args = parser.parse_args()
    if not 3 <= args.seconds <= 300:
        parser.error('--seconds debe estar entre 3 y 300')
    work = ROOT/'backups'/('eva3-load-'+time.strftime('%Y%m%dT%H%M%S')+'-'+secrets.token_hex(3))
    work.mkdir(parents=True)
    database_port, web_port = port(), port()
    secret = secrets.token_urlsafe(32)
    env = {k:v for k,v in os.environ.items() if not k.startswith(('PG','POSTGRES_','DJANGO_','EMAIL_','GMAIL_','SUPABASE_','GEOAPIFY_','DOCUMENT_','CLAMAV_'))}
    env.update(DJANGO_DEBUG='true', DJANGO_SECRET_KEY=secrets.token_urlsafe(64), DATABASE_ENGINE='postgresql',
        POSTGRES_HOST='127.0.0.1', POSTGRES_PORT=str(database_port), POSTGRES_USER='eva3_test', POSTGRES_PASSWORD=secret,
        POSTGRES_DB='eva3_isolated', PGPASSWORD=secret, POSTGRES_SSLMODE='disable', DOCUMENT_STORAGE_BACKEND='filesystem',
        PRIVATE_DOCUMENT_ROOT=str(work/'documents'), EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
        PUBLIC_APP_URL=f'http://127.0.0.1:{web_port}', DJANGO_ALLOWED_HOSTS='127.0.0.1,localhost',
        DJANGO_CSRF_TRUSTED_ORIGINS=f'http://127.0.0.1:{web_port}', FOUNDATION_NAME='EVA3 ensayo aislado',
        DATA_RETENTION_NOTICE='Entorno ficticio, aislado y temporal.', EVA3_ISOLATED_TOKEN=secret, PYTHONIOENCODING='utf-8')
    password_file = work/'postgres-password'; password_file.write_text(secret)
    started = False; web = None
    pg = lambda name: str(args.pg_bin/(name+('.exe' if os.name=='nt' else '')))
    def command(*argv, output=None):
        subprocess.run(argv, cwd=ROOT, env=env, check=True, stdout=output or subprocess.DEVNULL, stderr=subprocess.STDOUT)
    manage = lambda *argv: command(sys.executable, str(ROOT/'backend/manage.py'), *argv)
    result = {'environment':'isolated-loopback-development-server', 'production_capacity_verified':False, 'levels':[]}
    try:
        command(pg('initdb'), '-D',str(work/'cluster'),'-U','eva3_test','--pwfile',str(password_file),
            '--auth=scram-sha-256','--encoding=UTF8','--locale=C')
        command(pg('pg_ctl'),'-D',str(work/'cluster'),'-l',str(work/'postgres.log'),'-o',f'-h 127.0.0.1 -p {database_port}','-w','start')
        started=True; password_file.unlink()
        command(pg('createdb'),'-h','127.0.0.1','-p',str(database_port),'-U','eva3_test','eva3_isolated', output=None)
        if args.tests_only:
            with (work/'backend-tests.log').open('w', encoding='utf-8') as output:
                for arguments in [('check',), ('makemigrations','--check','--dry-run'),
                        ('test','accounts','volunteers','documents','activities','--noinput')]:
                    command(sys.executable, str(ROOT/'backend/manage.py'), *arguments, output=output)
            text = (work/'backend-tests.log').read_text(encoding='utf-8')
            print('\n'.join(line for line in text.splitlines() if line.startswith(('Ran ', 'OK', 'FAILED', 'No changes', 'System check'))), flush=True)
            print('Registro local:', work/'backend-tests.log', flush=True)
            return
        manage('migrate','--noinput')
        if args.benchmark_finalization:
            command(sys.executable,str(ROOT/'scripts/eva3/benchmark_finalization.py'),str(work/'benchmark.json'),output=sys.stdout)
            print('Resultado local:',work/'benchmark.json',flush=True)
            return
        fixture = work/'fixture-private.json'
        command(sys.executable,str(ROOT/'scripts/eva3/fixtures.py'),'seed',str(fixture))
        with (work/'django.log').open('w',encoding='utf-8') as log:
            web = subprocess.Popen([sys.executable,str(ROOT/'backend/manage.py'),'runserver',f'127.0.0.1:{web_port}','--noreload'],
                env=env,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            base=f'http://127.0.0.1:{web_port}'
            for _ in range(120):
                if web.poll() is not None: raise RuntimeError('El servidor aislado no inició; revisa django.log privado.')
                try:
                    with urlopen(base+'/api/health/live/',timeout=1) as response:
                        if response.status==200: break
                except OSError: time.sleep(.25)
            else: raise RuntimeError('No se pudo comprobar el servidor aislado.')
            data=json.loads(fixture.read_text(encoding='utf-8'))
            for level in args.levels:
                if not args.shared_budgets:
                    command(sys.executable,str(ROOT/'scripts/eva3/fixtures.py'),'reset-budgets','unused')
                stage=run(base,data,level,args.seconds,burst=args.burst)
                stage['fresh_rate_budget'] = not args.shared_budgets
                integrity=work/f'integrity-{level}.json'
                command(sys.executable,str(ROOT/'scripts/eva3/fixtures.py'),'integrity',str(integrity))
                stage['integrity']=json.loads(integrity.read_text())
                for key,path in [('recovery_health_status','/api/health/live/'), ('recovery_session_status','/api/session/')]:
                    try:
                        with urlopen(base+path,timeout=15) as response: stage[key]=response.status
                    except HTTPError as exc:
                        stage[key]=exc.code; exc.close()
                    except OSError:
                        stage[key]=0
                result['levels'].append(stage)
                print(json.dumps({k:v for k,v in stage.items() if k not in ['samples','by_role']},ensure_ascii=False),flush=True)
                (work/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    finally:
        if web and web.poll() is None: web.terminate(); web.wait(timeout=15)
        if started: command(pg('pg_ctl'),'-D',str(work/'cluster'),'-m','fast','-w','stop')
        password_file.unlink(missing_ok=True)
        (work/'fixture-private.json').unlink(missing_ok=True)
    print('Resultado local:',work/'results.json',flush=True)
    if any(stage['metrics']['unexpected_errors'] or stage['users_authenticated'] != stage['users']
            or stage['recovery_health_status'] != 200 or stage['recovery_session_status'] != 200 for stage in result['levels']):
        raise SystemExit(1)


if __name__=='__main__':
    main()
