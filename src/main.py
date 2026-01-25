import functions_framework
from templates import DIGEST_TEMPLATES
import email_utils
import ai_utils
import config

@functions_framework.http
def router_digest(request):
    """
    Cloud Function Entry Point.
    Expected JSON: {"id": "social"}
    """
    request_json = request.get_json(silent=True)
    
    # 1. Validate Request
    if not request_json or 'id' not in request_json:
        return "Error: Missing 'id' in JSON payload", 400

    digest_id = request_json['id']
    
    if digest_id not in DIGEST_TEMPLATES:
        return f"Error: Unknown digest ID '{digest_id}'", 400

    # 2. Load Configuration
    template = DIGEST_TEMPLATES[digest_id]
    
    try:
        # 3. Initialize Gmail
        gmail_service = email_utils.get_gmail_service()

        # 4. Get History (Context)
        history = email_utils.get_filtered_history(gmail_service, template['subject_prefix'])

        # 5. Generate Content (Gemini)
        content = ai_utils.generate_digest_content(template, history)

        # 6. Send Email
        email_utils.send_mail(
            gmail_service, 
            config.USER_EMAIL, 
            content['subject'], 
            content['body_html']
        )

        return f"Success: Sent digest '{content['subject']}'", 200

    except Exception as e:
        print(f"Runtime Error: {e}")
        return f"Internal Error: {str(e)}", 500