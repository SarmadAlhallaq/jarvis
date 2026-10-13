"""Terminate only an explicitly named desktop app, including background processes."""
import psutil
from core.close_named_app import resolve_executable, target_pids


def end_task(parameters=None, **kwargs):
    name = str((parameters or {}).get('app_name', '')).strip().lower()
    try:
        executable = resolve_executable(name)
        pids = target_pids(executable)
    except ValueError as exc:
        return str(exc)
    if not pids:
        return f'{name} is not running.'
    targets, failed = [], []
    for pid in pids:
        try:
            proc = psutil.Process(pid)
            if proc.name().lower() != executable:
                continue  # PID may have been reused since enumeration.
            proc.terminate()
            targets.append(proc)
        except psutil.NoSuchProcess:
            pass
        except psutil.AccessDenied:
            failed.append(pid)
    _, alive = psutil.wait_procs(targets, timeout=3)
    if alive or failed:
        return f'{name}: some processes could not be stopped. Do not claim full completion.'
    if not targets:
        return f'{name} exited before termination. No process was stopped by this call.'
    remaining = target_pids(executable)
    if remaining:
        return f'{name}: stopped {len(targets)} processes, but the app still has running processes or restarted. Do not claim full completion.'
    return f'Ended {name} task ({executable}); {len(targets)} processes stopped and none remain.'


TOOL = {'name':'end_task',
    'description':'End a user-named running desktop app, including background processes. Resolves executable names and Windows product names automatically, without a fixed supported-app list. If ambiguous, ask for the exact executable shown by task_manager_read. Use only on explicit local request to end/force stop; ordinary close uses close_app. Report actual stopped/remaining processes. Protected runtimes and Windows components are excluded.',
    'parameters':{'type':'OBJECT','properties':{
        'app_name':{'type':'STRING','description':'Exact app name, e.g. Claude'}},'required':['app_name']},
    'handler':end_task}
