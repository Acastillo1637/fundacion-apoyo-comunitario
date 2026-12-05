"""Standard-library HTTP load client. Called only by run-isolated.py."""
import http.cookiejar
import json
import math
import random
import threading
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen


def run(base, fixture, users, duration, burst=False):
    parsed = urlsplit(base)
    if parsed.scheme != 'http' or parsed.hostname != '127.0.0.1' or parsed.path or parsed.query:
        raise ValueError('La carga solo admite el servidor HTTP loopback efímero.')
    records, guard = [], threading.Lock()
    authenticated = []
    ramp = 0 if burst else min(2,duration/4)
    with urlopen(base+'/api/session/',timeout=5) as response:
        if json.load(response).get('foundation_name') != 'EVA3 ensayo aislado':
            raise ValueError('El servidor no es el ensayo aislado EVA3.')
    start = []
    barrier = threading.Barrier(users, action=lambda: start.append(time.monotonic()))
    volunteers = [a for a in fixture['accounts'] if a['role'] == 'volunteer']

    def worker(index):
        account = fixture['accounts'][index]
        role = account['role']; phase = 'authentication'; token = ''
        time.sleep(index * ramp / users)
        opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        rng = random.Random(index)
        def send(path, payload=None, method=None, expected_conflict=False):
            nonlocal token
            began = time.monotonic()
            request = Request(base+'/api/'+path, data=json.dumps(payload).encode() if payload is not None else None,
                method=method, headers={'Content-Type':'application/json', 'X-CSRFToken':token, 'Origin':base})
            status, data = 0, {}
            try:
                with opener.open(request, timeout=45) as response:
                    status = response.status; data = json.load(response)
            except HTTPError as exc:
                status = exc.code
                exc.close()
            except (URLError, TimeoutError, OSError, ValueError):
                pass
            with guard:
                records.append({'role':role, 'phase':phase, 'status':status, 'ms':round((time.monotonic()-began)*1000,3),
                    'expected_conflict':expected_conflict and status == 409, 'operation':path.split('?')[0]})
            if isinstance(data, dict) and data.get('csrf_token'): token = data['csrf_token']
            return status, data
        status, info = send('session/')
        if status == 200 and info.get('foundation_name') != 'EVA3 ensayo aislado':
            barrier.abort(); raise ValueError('El servidor no es el ensayo aislado EVA3.')
        if status == 200:
            status, _ = send('login/', {'email':account['email'], 'password':fixture['password']})
        if status == 200:
            with guard: authenticated.append(index)
        barrier.wait(timeout=120)
        if status != 200: return
        phase = 'load'
        # A documented two-second ramp models users starting their actions at
        # different instants, rather than a synchronized TCP connection burst.
        time.sleep(index * ramp / users)
        if role == 'volunteer':
            send('activities/participations/', {'position_id':fixture['position_id']}, expected_conflict=True)
        elif role == 'requester':
            send('requester/requests/', {'submission_id':str(uuid.uuid5(uuid.NAMESPACE_URL, account['email'])),
                'date':fixture['date'], 'start_time':fixture['start_time'], 'end_time':fixture['end_time'],
                'description':'Solicitud ficticia creada exclusivamente en la prueba aislada EVA3.',
                'quantity':1, 'address':'Lugar ficticio de prueba', 'commune':'Santiago', 'skills':[], 'privacy':True})
        elif role == 'secretary':
            profile = volunteers[(index//4) % len(volunteers)]['profile_id']
            send(f"activities/operations/events/{fixture['event_id']}/contacts/", {'profile_id':profile, 'position_id':fixture['position_id']})
        else:
            status, policy = send('management/matching-policy/')
            if status == 200:
                body = {key: policy[key] for key in ['skills_weight','experience_weight','distance_weight','distance_limit_km','experience_target','revision','geocoding_enabled']}
                body['reason'] = 'Cambio ficticio para comprobar concurrencia EVA3'
                send('management/matching-policy/', body, method='PUT', expected_conflict=True)
        while time.monotonic() < start[0]+duration:
            if role == 'volunteer':
                send('volunteer/availability/'); send('activities/participations/')
            elif role == 'requester':
                send('requester/profile/'); send('requester/requests/')
            elif role == 'secretary':
                send(f"activities/operations/events/{fixture['event_id']}/positions/{fixture['position_id']}/candidates/")
                status, participants = send(f"activities/operations/events/{fixture['event_id']}/participants/?compact=1")
                if status == 200:
                    candidate = next((p for p in participants.get('results',[]) if p['status'] == 'applied'), None)
                    if candidate:
                        send(f"activities/participations/{candidate['id']}/decision/", {'revision':candidate['revision'],'action':'confirm'}, expected_conflict=True)
            else:
                send('management/users/'); send('workspace-summary/?portal=administration')
            time.sleep(rng.uniform(.5,1.5))

    with ThreadPoolExecutor(max_workers=users) as pool:
        list(pool.map(worker, range(users)))
    elapsed = time.monotonic()-start[0]
    def metrics(rows, seconds):
        times = sorted(r['ms'] for r in rows)
        def percentile(n): return times[max(0, math.ceil(len(times)*n)-1)] if times else None
        return {'requests':len(rows), 'rps':round(len(rows)/seconds,3), 'mean_ms':round(sum(times)/len(times),3) if times else None,
            'p95_ms':percentile(.95), 'p99_ms':percentile(.99), 'http_statuses':dict(Counter(str(r['status']) for r in rows)),
            'non_2xx_percent':round(100*sum(not 200<=r['status']<300 for r in rows)/len(rows),3) if rows else 0,
            'unexpected_errors':sum(not 200<=r['status']<300 and not r['expected_conflict'] for r in rows),
            'expected_conflicts':sum(r['expected_conflict'] for r in rows)}
    load = [r for r in records if r['phase']=='load']
    return {'users':users, 'users_authenticated':len(authenticated), 'duration_requested_seconds':duration, 'ramp_up_seconds':ramp, 'elapsed_load_seconds':round(elapsed,3),
        'metrics':metrics(load,elapsed), 'by_role':{role:metrics([r for r in load if r['role']==role],elapsed)
            for role in ['volunteer','requester','secretary','admin']},
        'authentication_statuses':dict(Counter(str(r['status']) for r in records if r['phase']=='authentication')),
        'samples':records}
