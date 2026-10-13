"""Remove exact installed packages through their registered Windows uninstallers."""
import re
import shutil
from core import confirm
from actions.install_app import run_winget


def installed_package(winget, name, package_id=''):
    query = package_id or name
    result = run_winget([winget, 'list', '--id' if package_id else '--name',
                         query, '--exact', '--disable-interactivity'])
    # Parse only package rows below the table separator; never guess from prose.
    rows = result.stdout.splitlines()
    separator = next((i for i, line in enumerate(rows)
                      if re.fullmatch(r'-{5,}', line.strip())), None)
    ids = set()
    if result.returncode == 0 and separator is not None:
        header = rows[separator - 1] if separator else ''
        id_column = header.find('Id')
        version_column = header.find('Version', id_column + 2)
        for line in rows[separator + 1:]:
            fields = re.split(r'\s{2,}', line.strip())
            candidate = (line[id_column:version_column].strip()
                         if id_column >= 0 and version_column > id_column
                         else fields[1] if len(fields) >= 3 else '')
            if re.fullmatch(r'[A-Za-z0-9_+.-]+\.[A-Za-z0-9_+.-]+', candidate):
                ids.add(candidate)
    if len(ids) != 1:
        return None, 'No unique installed package matched. No app was removed. ' + result.stdout[-1500:]
    package = ids.pop()
    if package_id and package.lower() != package_id.lower():
        return None, 'Installed package ID did not match. Nothing removed.'
    return package, result.stdout


def uninstall_app(parameters=None, **kwargs):
    p = parameters or {}
    name = str(p.get('app_name', '')).strip()
    package_id = str(p.get('package_id', '')).strip()
    if (not name or name.startswith('-') or len(name) > 150
            or any(c in name + package_id for c in '\r\n\x00')
            or (package_id and not re.fullmatch(r'[A-Za-z0-9_+.-]+\.[A-Za-z0-9_+.-]+', package_id))):
        return 'Specify the installed app to uninstall. Nothing removed.'
    winget = shutil.which('winget')
    if not winget:
        return 'Windows Package Manager is unavailable. Nothing removed.'
    try:
        package, detail = installed_package(winget, name, package_id)
        if not package:
            return detail
        if confirm.pending_title():
            return 'Answer the existing confirmation first.'
        def remove():
            result = run_winget([winget, 'uninstall', '--id', package, '--exact',
                                 '--interactive', '--disable-interactivity'], timeout=600)
            if result.returncode != 0:
                return 'Uninstall did not complete: ' + (result.stdout + result.stderr)[-1500:]
            check = run_winget([winget, 'list', '--id', package, '--exact', '--disable-interactivity'])
            if package in check.stdout:
                return 'Uninstaller finished, but Windows still lists the package. Removal is not verified.'
            if check.returncode == 0 or (check.returncode & 0xffffffff) == 0x8a150014:
                return f'Uninstalled {name}; Windows no longer lists {package}.'
            return 'Uninstaller finished, but verification failed. Do not claim removal.'
        return confirm.request('uninstall_app', 'Uninstall application',
                               f'App: {name}\nInstalled package: {package}\n'
                               'Remove this program using its Windows uninstaller. '
                               'Complete any uninstaller or administrator prompts yourself.', remove)
    except Exception as exc:
        return f'Uninstall was not verified: {exc}'


TOOL = {'name': 'uninstall_app',
    'description': 'Uninstall/remove/delete an installed Windows program on explicit local user request. Delete LocalSend means uninstall_app, NEVER install_app. Resolves exact installed package, shows real confirmation, invokes registered uninstaller, and verifies removal. Not for deleting files or stopping tasks.',
    'behavior': 'NON_BLOCKING', 'scheduling': 'WHEN_IDLE',
    'parameters': {'type': 'OBJECT', 'properties': {
        'app_name': {'type': 'STRING'},
        'package_id': {'type': 'STRING', 'description': 'Optional exact installed ID selected by user'}},
        'required': ['app_name']}, 'handler': uninstall_app}
