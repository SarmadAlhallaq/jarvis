"""Independent updater: backup, apply, startup observation, rollback on failure."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
import psutil
from core.self_update import ROOT, UPDATES, validate_file


def status(job, state, detail):
    data = {'job':str(job),'status':state,'detail':detail}
    for target in (job/'status.json', UPDATES/'latest-status.json'):
        target.write_text(json.dumps(data,indent=2),encoding='utf-8')


def backup_apply(job, paths):
    originals = {}
    for rel in paths:
        code = (job/'staged'/rel).read_text(encoding='utf-8')
        validate_file(rel,code)
        target = ROOT/rel
        originals[rel] = target.exists()
        if target.exists():
            backup = job/'backup'/rel
            backup.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(target,backup)
    (job/'originals.json').write_text(json.dumps(originals),encoding='utf-8')
    for rel in paths:
        target = ROOT/rel
        temporary = target.with_suffix('.update-tmp')
        shutil.copy2(job/'staged'/rel,temporary)
        os.replace(temporary,target)


def restore(job):
    originals = json.loads((job/'originals.json').read_text(encoding='utf-8'))
    for rel, existed in originals.items():
        if not rel.startswith('actions/user_') or not (ROOT/rel).resolve().is_relative_to(ROOT.resolve()):
            raise ValueError('Invalid recovery target')
        if existed:
            shutil.copy2(job/'backup'/rel,ROOT/rel)
        else:
            (ROOT/rel).unlink(missing_ok=True)


def launch(job, label):
    env = dict(os.environ,PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.browsers'))
    log = job/f'{label}.log'
    handle = log.open('w',encoding='utf-8')
    proc = subprocess.Popen([str(ROOT/'.venv/Scripts/pythonw.exe'),'-u',str(ROOT/'main.py')],
        cwd=str(ROOT),env=env,stdout=handle,stderr=subprocess.STDOUT,close_fds=True)
    handle.close()
    return proc, log


def stop_tree(proc):
    try:
        parent = psutil.Process(proc.pid)
        children = parent.children(recursive=True)
        for child in children:
            child.terminate()
        parent.terminate()
        psutil.wait_procs(children+[parent],timeout=5)
    except psutil.NoSuchProcess:
        pass


def run(job, old_pid):
    job = job.resolve()
    if job.parent != UPDATES.resolve() or not job.is_dir():
        raise ValueError('Invalid staged update directory')
    manifest = json.loads((job/'manifest.json').read_text(encoding='utf-8'))
    paths = manifest['paths']
    if not 1<=len(paths)<=3 or len(paths)!=len(set(paths)):
        raise ValueError('Invalid update manifest')
    # Validate all source before touching the running app.
    for rel in paths:
        validate_file(rel,(job/'staged'/rel).read_text(encoding='utf-8'))
    old = psutil.Process(old_pid)
    if old.name().lower() not in ('pythonw.exe','python.exe') or not any(
            Path(arg).resolve()==ROOT/'main.py' for arg in old.cmdline()[1:] if arg.endswith('main.py')):
        raise ValueError('Refusing to stop a process that is not this Jarvis installation')
    status(job,'applying','Backing up requested feature files.')
    proc = None
    try:
        backup_apply(job,paths)
        old.terminate()
        try: old.wait(timeout=8)
        except psutil.TimeoutExpired: raise RuntimeError('Old Jarvis did not exit')
        proc, log = launch(job,'updated-startup')
        ready = False
        deadline = time.monotonic()+60
        while time.monotonic()<deadline:
            if proc.poll() is not None:
                raise RuntimeError('Updated Jarvis exited during startup')
            output = log.read_text(encoding='utf-8',errors='replace')
            loaded = all(f'Action loaded: {Path(p).stem} ' in output for p in paths)
            if loaded and '[JARVIS] Connected.' in output:
                ready = True
                break
            time.sleep(1)
        if not ready:
            raise RuntimeError('Startup/connection was not verified within 60 seconds; restoring previous features')
        status(job,'startup_verified','Features loaded and Gemini connected. Functional behavior still needs testing.')
    except Exception as exc:
        if proc is not None: stop_tree(proc)
        if (job/'originals.json').exists(): restore(job)
        if not old.is_running(): launch(job,'restored-startup')
        status(job,'rolled_back',str(exc))


if __name__=='__main__':
    task = Path(sys.argv[1])
    try: run(task,int(sys.argv[2]))
    except Exception as exc:
        if task.resolve().parent==UPDATES.resolve() and task.is_dir():
            status(task,'failed',str(exc))
