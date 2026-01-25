import os
import json
import base64
from google import genai
from google.genai import types
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# CONFIG
PROJECT_ID = "weekly-cool-stuff"
LOCATION = "europe-west1" # Best for Portugal
USER_EMAIL = "tomasmendes94@gmail.com"

def weekly_digest(request):
    # 1. Setup Gemini Client with Vertex AI
    client = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)
    
    # 2. Get your Gmail Token (from your Env Var)
    token_data = json.loads(os.environ.get('GMAIL_TOKEN_JSON'))
    creds = Credentials.from_authorized_user_info(token_data)
    gmail_service = build('gmail', 'v1', credentials=creds)

    # 3. Fetch Context (Last 3 Sent Emails)
    history = ""
    results = gmail_service.users().messages().list(userId='me', labelIds=['SENT'], maxResults=3).execute()
    for msg in results.get('messages', []):
        m = gmail_service.users().messages().get(userId='me', id=msg['id']).execute()
        history += f"- {m['snippet']}\n"

    # 4. Search & Generate with Grounding
    prompt = f"""
    Find 5 cool things happening this week in Odivelas and Lisbon. 
    Focus on local markets, concerts, or unique food spots.
    
    CRITICAL: 
    - Use Metric units and Celsius.
    - Currency is Euro (€).
    - Avoid these topics already discussed: {history}
    - Format as a beautiful HTML email.
    """

    # This is where the 'Grounding' happens
    response = client.models.generate_content(
        model="gemini-2.0-flash", # Use Flash for speed or Pro for deep research
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())]
        )
    )

    # 5. Send the email
    send_mail(gmail_service, USER_EMAIL, "Your Weekly Lisbon Digest", response.text)
    
    return "Digest Sent!", 200

def send_mail(service, to, subject, body):
    from email.mime.text import MIMEText
    message = MIMEText(body, 'html')
    message['to'] = to
    message['subject'] = subject
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    service.users().messages().send(userId='me', body={'raw': raw}).execute()