import json
import base64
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

def get_filtered_history(service, subject_prefix):
    """Fetches snippet of last 3 emails with the same subject prefix."""
    # Search for emails sent by me with the specific subject tag
    query = f'from:me subject:"{subject_prefix}"'
    
    results = service.users().messages().list(userId='me', q=query, maxResults=3).execute()
    
    history_text = ""
    for msg in results.get('messages', []):
        m = service.users().messages().get(userId='me', id=msg['id']).execute()
        history_text += f"- {m['snippet']}\n"
        
    return history_text if history_text else "No previous emails of this type found."

def send_mail(service, to, subject, body):
    """Encodes and sends the HTML email."""
    from email.mime.text import MIMEText
    message = MIMEText(body, 'html')
    message['to'] = to
    message['subject'] = subject
    
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    service.users().messages().send(userId='me', body={'raw': raw}).execute()