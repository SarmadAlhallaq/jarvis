from pathlib import Path
import base64
from email.mime.text import MIMEText
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from core import confirm

def get_paths():
    root = Path(__file__).resolve().parents[1]
    return {
        'client': root / 'config' / 'google-client.json',
        'token_send': root / 'config' / 'google-token-send.json'
    }

SCOPES_SEND = ['https://www.googleapis.com/auth/gmail.send']


def get_send_service(interactive=False):
    paths = get_paths()
    creds = Credentials.from_authorized_user_file(str(paths['token_send'])) if paths['token_send'].exists() else None
    if creds and not creds.has_scopes(SCOPES_SEND):
        creds = None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        paths['token_send'].write_text(creds.to_json(), encoding='utf-8')
    if creds and creds.valid:
        return build('gmail', 'v1', credentials=creds, cache_discovery=False)
    
    if not interactive:
        raise RuntimeError('Gmail send is not authorized. Run Connect Gmail Send.cmd.')
    
    if not paths['client'].exists():
        raise RuntimeError('Missing config/google-client.json. Cannot initialize OAuth flow.')
    
    flow = InstalledAppFlow.from_client_secrets_file(str(paths['client']), SCOPES_SEND)
    creds = flow.run_local_server(host='localhost', port=0, timeout_seconds=180)
    paths['token_send'].write_text(creds.to_json(), encoding='utf-8')
    return build('gmail', 'v1', credentials=creds, cache_discovery=False)


def send_email_action(parameters: dict, player=None, **kwargs) -> str:
    subject = parameters.get("subject", "No Subject")
    body = parameters.get("body")
    recipient = parameters.get("to")

    if not body:
        return "Sir, I need content for the email body."
    if not recipient:
        return "Sir, I need a recipient email address."

    # ensure auth exists
    try:
        get_send_service(interactive=False)
    except Exception as e:
        return str(e)

    if confirm.pending_title():
        return 'Answer the existing confirmation on screen first.'

    detail = (f"To: {recipient}\n"
              f"Subject: {subject}\n\n"
              f"{body}")

    def do_send():
        # Build message and send via API
        message = MIMEText(body)
        message['to'] = recipient
        message['subject'] = subject
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        service = get_send_service(interactive=False)
        sent = service.users().messages().send(userId='me', body={'raw': raw}).execute()
        
        if 'id' in sent:
            return f"Email sent to {recipient}. ID: {sent['id']}"
        return "Failed to send email; server returned no ID."

    return confirm.request('gmail_send', 'Send Email Draft', detail, do_send)


TOOL = {
    "name": "user_send_email",
    "description": "Sends an email using Gmail API after local user interaction. Drafts are shown on confirm dialog.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "to": {
                "type": "STRING",
                "description": "Recipient email address"
            },
            "subject": {
                "type": "STRING",
                "description": "The subject of the email."
            },
            "body": {
                "type": "STRING",
                "description": "The plain text body content of the email."
            }
        },
        "required": ["to", "body"]
    },
    "handler": send_email_action,
}
