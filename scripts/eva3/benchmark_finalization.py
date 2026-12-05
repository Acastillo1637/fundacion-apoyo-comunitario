"""Compare the committed baseline with the proposed finalizer, locally only."""
import ast
import hashlib
import inspect
import json
from pathlib import Path
import subprocess
import sys
import time
from datetime import timedelta

from fixtures import guard
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from activities import services
from activities.models import Event, EventTransition
from activities.test_participation import event_fixture
from accounts.models import AuditEvent


def main(destination):
    guard()
    root = Path(__file__).resolve().parents[2]
    commit = subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    source = subprocess.check_output(['git','show','HEAD:backend/activities/services.py'],cwd=root,text=True,encoding='utf-8')
    definition = next(node for node in ast.parse(source).body if isinstance(node,ast.FunctionDef) and node.name=='finalize_expired_events')
    scope = dict(vars(services))
    exec(compile(ast.Module(body=[definition],type_ignores=[]),'<committed-baseline>','exec'),scope)
    original = scope['finalize_expired_events']
    future, _ = event_fixture()
    results = []
    for size in [20,100]:
        for name, finalize in [('committed_baseline',original), ('proposed',services.finalize_expired_events)]:
            rows = Event.objects.bulk_create([Event(request=future.request,title='EVA3 benchmark',public_description='Ficticio',
                starts_at=timezone.now()-timedelta(hours=2),ends_at=timezone.now()-timedelta(hours=1),
                address='Referencia ficticia',commune='Santiago',status='open') for _ in range(size)])
            began = time.perf_counter()
            with CaptureQueriesContext(connection) as queries:
                finalize()
            elapsed = (time.perf_counter()-began)*1000
            ids = [row.pk for row in rows]
            assert Event.objects.filter(pk__in=ids,status='finished',revision=1).count()==size
            assert EventTransition.objects.filter(event_id__in=ids).count()==size
            assert AuditEvent.objects.filter(resource__in=[f'event:{pk}' for pk in ids],action='event.finished.automatic').count()==size
            results.append({'version':name,'events':size,'queries':len(queries),'elapsed_ms':round(elapsed,3)})
    result = {'environment':'isolated-loopback-postgresql','baseline_commit':commit,
        'proposed_function_sha256':hashlib.sha256(inspect.getsource(services.finalize_expired_events).encode()).hexdigest(),
        'includes_transaction_begin_commit':True,'rows':results,'production_latency_verified':False}
    Path(destination).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    main(sys.argv[1])
