"""Read process information directly, without relying on the focused window."""
import json
import time
import psutil


def task_manager_read(parameters=None, **kwargs):
    p = parameters or {}
    query = str(p.get('app_name', '')).strip().lower()
    limit = max(1, min(100, int(p.get('limit', 20))))
    sort = p.get('sort', 'memory')
    rows, sampled = [], []
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            name = proc.info.get('name') or ''
            if query and query not in name.lower():
                continue
            proc.cpu_percent(None)
            sampled.append((proc, name))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    time.sleep(0.25)
    for proc, name in sampled:
        try:
            rows.append({'pid':proc.pid,'name':name,
                'memory_mb':round(proc.memory_info().rss / 1048576, 1),
                'cpu_percent':round(proc.cpu_percent(None), 1),
                'status':proc.status()})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    rows.sort(key=lambda r:r['cpu_percent'] if sort == 'cpu' else r['memory_mb'], reverse=True)
    return json.dumps({'process_count':len(rows),'shown':rows[:limit],
        'note':'Read-only snapshot. CPU sampled over 250 ms; process CPU may exceed 100% across cores. This does not end tasks.'})


TOOL = {'name':'task_manager_read',
    'description':'Read Task Manager-style process information: executable name, PID, status, CPU and memory. Use to check whether an app is running, including background tasks, or find high CPU/memory processes. Read-only. Cannot stop tasks; use end_task only upon an explicit local user request.',
    'parameters':{'type':'OBJECT','properties':{
        'app_name':{'type':'STRING','description':'Optional executable-name filter, e.g. Claude'},
        'sort':{'type':'STRING','enum':['memory','cpu']},
        'limit':{'type':'INTEGER','description':'1-100 processes; default 20'}}},
    'handler':task_manager_read}
