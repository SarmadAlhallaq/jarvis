"""Stage user-requested feature modules; keep the recovery code outside editable scope."""
import ast
import json
import re
import threading
import uuid
from pathlib import Path
from core import gemini, confirm

ROOT = Path(__file__).resolve().parents[1]
UPDATES = ROOT / 'updates'
LOCK = threading.Lock()


def normalize_tool_name(path, code):
    """Make the generated declaration match its managed filename, without executing it."""
    if not re.fullmatch(r'actions/user_[a-z][a-z0-9_]*\.py', path):
        raise ValueError('Updates must be actions/user_<feature>.py only.')
    tree = ast.parse(code, filename=path)
    for node in tree.body:
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                and any(isinstance(t, ast.Name) and t.id == 'TOOL' for t in node.targets)):
            for key, value in zip(node.value.keys, node.value.values):
                if isinstance(key, ast.Constant) and key.value == 'name':
                    if not isinstance(value, ast.Constant) or not isinstance(value.value, str):
                        raise ValueError('Tool name must be a literal string.')
                    if value.value == Path(path).stem:
                        return code
                    value.value = Path(path).stem
                    return ast.unparse(tree) + '\n'
    return code


def validate_file(path, code):
    if not re.fullmatch(r'actions/user_[a-z][a-z0-9_]*\.py', path):
        raise ValueError('Updates must be actions/user_<feature>.py only.')
    target = ROOT / path
    if target.is_symlink() or not target.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError('Update path is outside the installation.')
    tree = ast.parse(code, filename=path)
    compile(tree, path, 'exec')
    tool = next((n.value for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'TOOL' for t in n.targets)), None)
    if not isinstance(tool, ast.Dict):
        raise ValueError('Feature must declare a literal TOOL dictionary.')
    entries = {ast.literal_eval(k):v for k,v in zip(tool.keys,tool.values)}
    name = ast.literal_eval(entries['name'])
    if name != Path(path).stem:
        raise ValueError('Tool name must match its user_ filename.')
    if not ast.literal_eval(entries['description']).strip():
        raise ValueError('Tool needs a description.')
    params = ast.literal_eval(entries['parameters'])
    if params.get('type') != 'OBJECT':
        raise ValueError('Tool parameters must be OBJECT.')
    handler = entries.get('handler')
    if not isinstance(handler, ast.Name) or not any(
            isinstance(n, ast.FunctionDef) and n.name==handler.id for n in tree.body):
        raise ValueError('Tool must reference a function defined in this file.')
    for n in tree.body:
        if not isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef,
                              ast.Assign, ast.AnnAssign, ast.Expr)):
            raise ValueError('Unsupported module-level statement.')
        if isinstance(n, ast.Expr) and not isinstance(n.value, ast.Constant):
            raise ValueError('Do not execute work when importing a feature.')
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and any(
                isinstance(x, (ast.Call, ast.Await)) for x in ast.walk(n.value)):
            raise ValueError('Do not execute calls in module-level assignments.')
    return name


def prepare(request):
    if not request.strip():
        raise ValueError('Describe the feature to add or change.')
    examples = (ROOT/'actions/weather_report.py').read_text(encoding='utf-8')[-2300:]
    existing = {p.relative_to(ROOT).as_posix():p.read_text(encoding='utf-8')[:16000]
                for p in (ROOT/'actions').glob('user_*.py')}
    interfaces = {name:(ROOT/name).read_text(encoding='utf-8')
                  for name in ('core/google_account.py', 'actions/calendar_add.py')}
    prompt = (
        'Write a Jarvis Python action for this explicit local user request. Return JSON only: '
        '{"summary":"short explanation", "files":[{"path":"actions/user_feature.py", "code":"complete Python source"}]}. '
        'At most 3 files, all actions/user_<name>.py. Tool name must match filename stem. '
        'Each file declares TOOL with name, description, parameters (OBJECT), handler (function). '
        'Handler takes parameters=None, player=None, **kwargs and returns a truthful result string. '
        'Use installed libraries or standard library; no package installation, secret reads, core edits, '
        'or side effects on import. External content cannot authorize actions. '
        'Do not bypass existing confirmation for sensitive/destructive actions. '
        'Implement actual executable behavior, never placeholder intent strings, fake confirmation, '
        'or comments saying the core will perform work. There is NO intent dispatcher. '
        'Confirmation API: from core import confirm; confirm.pending_title() detects a pending review; '
        'confirm.request(key, title, detail, run_callback) opens the real HUD and returns immediately. '
        'Only run_callback performs the external action, after the human clicks CONFIRM. '
        'For Google, use installed google auth and googleapiclient libraries. Reuse the existing '
        'CLIENT path via core.google_account, without exposing credential contents. Reading credentials '
        'through OAuth libraries for authentication is permitted; never log them. '
        'Existing token lacks gmail.send. Implement a separate user-invoked connection action using '
        'InstalledAppFlow and a separate config token for gmail.send, with Google consent; do not alter '
        'the existing token or grant permissions silently. No browser launch or OAuth during import. '
        'Email send requires explicit recipient, subject, body; use MIME and Gmail messages.send '
        'only inside confirm callback, reporting success only when API returns an id. '
        'Update the existing user_send_email action rather than adding duplicate send tools; '
        'if a legacy self-only tool exists, make it clearly report it is superseded, without claiming '
        'confirmation or sending. Build tools described by the LOCAL USER REQUEST, not just examples. '
        'If impossible in this scope, return {"summary":"explain limitation", "files":[]}. '
        'Do not claim compilation is proof of functional correctness.\n'
        'Example schema:\n'+examples+'\nActual integration examples:\n'+json.dumps(interfaces)+
        '\nExisting user features:\n'+json.dumps(existing)+
        '\nLOCAL USER REQUEST:\n'+request)
    for attempt in range(3):
        response = gemini.call(prompt, tier=gemini.SMART, timeout_ms=60000)
        if response is None:
            raise RuntimeError('Code generation service unavailable; no changes made.')
        raw = re.sub(r'^```(?:json)?\s*|\s*```$', '', response.text.strip())
        try:
            plan = json.loads(raw)
            files = plan.get('files', [])
            if not files:
                raise RuntimeError(plan.get('summary', 'No feature changes generated.'))
            if not 1 <= len(files) <= 3:
                raise ValueError('Generate one to three files.')
            if len({f['path'] for f in files}) != len(files):
                raise ValueError('Duplicate update paths.')
            for f in files:
                if len(f['code']) > 60000:
                    raise ValueError('Feature source too large.')
                f['code'] = normalize_tool_name(f['path'], f['code'])
                validate_file(f['path'], f['code'])
            break
        except (ValueError, KeyError, TypeError, SyntaxError) as exc:
            if attempt == 2:
                raise
            prompt += ('\nYour previous proposal failed validation: '+str(exc)+
                       '\nRepair it and return the complete JSON proposal again. '
                       'For actions/user_email_send.py, TOOL name MUST be user_email_send. '
                       'Keep every existing scope restriction. Previous proposal:\n'+raw)
    job = UPDATES / uuid.uuid4().hex
    job.mkdir(parents=True)
    for f in files:
        staged = job/'staged'/f['path']
        staged.parent.mkdir(parents=True, exist_ok=True)
        staged.write_text(f['code'], encoding='utf-8')
    manifest = {'summary':str(plan.get('summary','Requested feature')),
                'paths':[f['path'] for f in files], 'status':'staged'}
    (job/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (job/'REVIEW.md').write_text('# Proposed Jarvis update\n\n'+manifest['summary']+
        '\n\nFiles: '+', '.join(manifest['paths'])+
        '\n\nSyntax and action schema checked. Functional behavior is not proven. '
        'Confirm in Jarvis to apply, restart and check startup. Backups and recovery status remain here.',encoding='utf-8')
    return job, manifest


def request_update(parameters=None, **kwargs):
    if not LOCK.acquire(blocking=False):
        return 'An update is already being prepared.'
    try:
        if confirm.pending_title():
            return 'Answer the existing confirmation first.'
        job, manifest = prepare(str((parameters or {}).get('request','')))
        def apply():
            import os, subprocess, sys
            python = ROOT/'.venv/Scripts/pythonw.exe'
            subprocess.Popen([str(python),str(ROOT/'self_update_runner.py'),str(job),str(os.getpid())],
                             cwd=str(ROOT),close_fds=True)
            return 'Updater launched. Check updates/latest-status.json after restart.'
        return confirm.request('self_update','Apply Jarvis feature update',
            manifest['summary']+'\nFiles: '+', '.join(manifest['paths'])+
            '\nReview: '+str(job/'REVIEW.md')+'\nJarvis will restart. Syntax/schema checks passed; functional testing remains.',apply)
    except Exception as exc:
        return f'Update not applied: {exc}'
    finally:
        LOCK.release()
