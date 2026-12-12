"""
One-time Gmail authorization. Run locally from anywhere:  python src/authorize.py
Opens a browser, then writes the token to token.json and into src/.env.yaml (GMAIL_TOKEN_JSON).
"""
import json
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

# The only permission we need: send emails
SCOPES = ['https://www.googleapis.com/auth/gmail.send']

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent


def update_env_yaml(token_json):
    env_file = SRC / '.env.yaml'
    lines = env_file.read_text().splitlines() if env_file.exists() else ['# .env.yaml']
    lines = [l for l in lines if not l.startswith('GMAIL_TOKEN_JSON:')]
    # A JSON string is also a valid YAML string
    lines.append(f'GMAIL_TOKEN_JSON: {json.dumps(token_json)}')
    env_file.write_text('\n'.join(lines) + '\n')


def main():
    flow = InstalledAppFlow.from_client_secrets_file(str(ROOT / 'credentials.json'), SCOPES)
    creds = flow.run_local_server(port=0, prompt='consent', access_type='offline')

    token_json = creds.to_json()
    (ROOT / 'token.json').write_text(token_json)
    update_env_yaml(token_json)
    print("Success! Token saved to token.json and src/.env.yaml - now run ./deploy.sh")


if __name__ == '__main__':
    main()
