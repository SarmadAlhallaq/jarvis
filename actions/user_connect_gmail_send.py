from pathlib import Path
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


def get_paths():
    root = Path(__file__).resolve().parents[1]
    return {
        'client': root / 'config' / 'google-client.json',
        'token_send': root / 'config' / 'google-token-send.json'
    }

SCOPES_SEND = ['https://www.googleapis.com/auth/gmail.send']


def connect_gmail_send_action(parameters: dict = None, player=None, **kwargs) -> str:
    paths = get_paths()
    
    if not paths['client'].exists():
        return 'Missing config/google-client.json. Cannot initialize OAuth flow.'

    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(paths['client']), SCOPES_SEND)
        # Local server flow prompts user in current browser to authorize
        creds = flow.run_local_server(host='localhost', port=0, timeout_seconds=180)
        paths['token_send'].write_text(creds.to_json(), encoding='utf-8')
        
        # Optional: verify with a dry-run service build
        build('gmail', 'v1', credentials=creds, cache_discovery=False)
        
        return 'Authorized Gmail send scope. Authorization token saved.'
    except Exception as e:
        return f'Failed to authorize Gmail send: {e}'


TOOL = {
    'name': 'user_connect_gmail_send',
    'description': 'Starts an OAuth flow locally to authorize sending emails via Gmail. Writes token to config/google-token-send.json.',
    'parameters': {'type': 'OBJECT', 'properties': {}},
    'handler': connect_gmail_send_action,
}
