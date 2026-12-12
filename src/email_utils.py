import json
import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import config

def get_gmail_service():
    """Authenticates and returns the Gmail Service object."""
    if not config.GMAIL_TOKEN_JSON:
        raise ValueError("Environment variable GMAIL_TOKEN_JSON is missing.")

    token_data = json.loads(config.GMAIL_TOKEN_JSON)
    creds = Credentials.from_authorized_user_info(token_data)
    return build('gmail', 'v1', credentials=creds)

def send_mail(service, to, subject, body_html, body_text=""):
    """Encodes and sends the HTML email (with a plain-text alternative)."""
    message = MIMEMultipart('alternative')
    message['to'] = to
    message['subject'] = subject
    message.attach(MIMEText(body_text, 'plain', 'utf-8'))
    message.attach(MIMEText(body_html, 'html', 'utf-8'))

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    service.users().messages().send(userId='me', body={'raw': raw}).execute()
