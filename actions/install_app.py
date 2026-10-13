"""Install explicitly supported packages through Windows Package Manager."""
import shutil
import subprocess
import re

PACKAGES = {'steam': 'Valve.Steam', 'chrome': 'Google.Chrome',
    'google chrome': 'Google.Chrome', 'discord': 'Discord.Discord',
    'vlc': 'VideoLAN.VLC', 'spotify': 'Spotify.Spotify',
    '7-zip': '7zip.7zip', 'firefox': 'Mozilla.Firefox',
    'vscode': 'Microsoft.VisualStudioCode',
    'visual studio code': 'Microsoft.VisualStudioCode',
    'telegram': 'Telegram.TelegramDesktop', 'obs': 'OBSProject.OBSStudio',
    'notepad++': 'Notepad++.Notepad++'}


def run_winget(args, timeout=30):
    return subprocess.run(args, capture_output=True, text=True,
                          errors='replace', timeout=timeout)


def resolve_package(winget, name, requested_id=''):
    package = requested_id or PACKAGES.get(name.lower())
    if package and not re.fullmatch(r'[A-Za-z0-9_+.-]+\.[A-Za-z0-9_+.-]+', package):
        return None, 'Invalid package identifier. Nothing installed.'
    args = [winget,'show','--id' if package else '--name',package or name,
            '--exact','--source','winget','--disable-interactivity']
    detail = run_winget(args)
    ids = re.findall(r'\[([A-Za-z0-9_+.-]+\.[A-Za-z0-9_+.-]+)\]', detail.stdout)
    if detail.returncode == 0 and len(set(ids)) == 1:
        resolved = ids[0]
        if not package or resolved.lower() == package.lower():
            return resolved, detail.stdout
    matches = run_winget([winget,'search','--query',name,'--source','winget',
                          '--disable-interactivity'])
    return None, ('No unique exact package resolved. Ask the user which exact app/package '
                  'they want before installing. Search results:\n' + matches.stdout[-4000:])


def install_app(parameters=None, player=None, **kwargs):
    params = parameters or {}
    name = str(params.get('app_name', '')).strip()
    if not name or name.startswith('-') or len(name)>150 or any(c in name for c in '\r\n\x00'):
        return 'Provide an application name. No installation started.'
    winget = shutil.which('winget')
    if not winget:
        return 'Windows Package Manager (winget) is unavailable. No installation started.'
    try:
        package, detail = resolve_package(winget, name, str(params.get('package_id','')).strip())
    except Exception as exc:
        return f'Package lookup failed: {exc}. No installation started.'
    if not package:
        return detail
    if player:
        player.write_log(f'SYS: Installing {name}. Complete any installer or Windows administrator prompts yourself.')
    try:
        result = subprocess.run([winget, 'install', '--id', package, '--exact',
            '--source', 'winget', '--interactive', '--disable-interactivity'],
            capture_output=True, text=True, errors='replace', timeout=600)
        if result.returncode != 0:
            return ('Installation did not complete. No success is claimed. Installer output: '
                    + (result.stdout + result.stderr)[-1800:])
        check = subprocess.run([winget,'list','--id',package,'--exact',
            '--source','winget','--disable-interactivity'],capture_output=True,
            text=True,errors='replace',timeout=30)
        if check.returncode == 0 and package in check.stdout:
            return f'{name} installation verified by Windows Package Manager.'
        return 'Installer finished, but installation could not be verified.'
    except subprocess.TimeoutExpired:
        return 'Installation timed out. Check the installer window; completion is not confirmed.'
    except Exception as exc:
        return f'Installation failed: {exc}'


TOOL = {'name':'install_app',
    'description':'Install Windows applications using the winget catalog after an explicit local user request. Supports Steam, Chrome, Discord, VLC, Spotify, 7-Zip, Firefox, VS Code, Telegram, OBS, Notepad++ and other uniquely resolved catalog apps. Ambiguous searches return choices: ask the user, never pick a random result. User handles installer terms and administrator prompts. Report only verified success.',
    'behavior':'NON_BLOCKING','scheduling':'WHEN_IDLE',
    'parameters':{'type':'OBJECT','properties':{'app_name':{'type':'STRING'},
        'package_id':{'type':'STRING','description':'Optional exact ID from catalog results selected by the user; never invent an ID'}},'required':['app_name']},
    'handler':install_app}
