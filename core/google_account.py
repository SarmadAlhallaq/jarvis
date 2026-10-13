"""Shared read-only Google authorization for the standalone assistant."""
from pathlib import Path
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parents[1]
CLIENT = ROOT / 'config' / 'google-client.json'
TOKEN = ROOT / 'config' / 'google-token.json'
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
          'https://www.googleapis.com/auth/calendar.events']


def credentials(interactive=False):
    creds = Credentials.from_authorized_user_file(str(TOKEN)) if TOKEN.exists() else None
    if creds and not creds.has_scopes(SCOPES):
        creds = None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN.write_text(creds.to_json(), encoding='utf-8')
    if creds and creds.valid:
        return creds
    if not interactive:
        raise RuntimeError('Google is not connected. Run Connect Google.cmd in the Jarvis-PC folder.')
    if not CLIENT.exists():
        raise RuntimeError('Missing config/google-client.json. Create a Google Desktop OAuth client and save its downloaded JSON there. See GOOGLE-SETUP.md.')
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
    creds = flow.run_local_server(host='localhost', port=0, timeout_seconds=180)
    TOKEN.write_text(creds.to_json(), encoding='utf-8')
    return creds


def service(api, version):
    return build(api, version, credentials=credentials(), cache_discovery=False)
