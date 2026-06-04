import functions_framework
from templates import DIGEST_TEMPLATES
import email_utils
import ai_utils
import hermes_utils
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
        gmail_service = email_utils.get_gmail_service()

        if template.get('type') == 'tracker':
            products = hermes_utils.fetch_products(template['url'])
            previous = hermes_utils.load_snapshot(config.GCS_BUCKET, config.HERMES_SNAPSHOT_BLOB)
            added, removed = hermes_utils.diff_products(products, previous)
            hermes_utils.save_snapshot(config.GCS_BUCKET, config.HERMES_SNAPSHOT_BLOB, products)

            if not added and not removed:
                return f"No changes. Total on page: {len(products)}", 200

            subject = f"{template['subject_prefix']} {len(added)} new, {len(removed)} removed"
            body = hermes_utils.build_email_html(added, removed)
            email_utils.send_mail(gmail_service, config.HERMES_RECIPIENTS, subject, body)
            return f"Success: {len(added)} added, {len(removed)} removed", 200

        else:
            # Digest flow: history context + AI generation
            history = email_utils.get_filtered_history(gmail_service, template['subject_prefix'])
            content = ai_utils.generate_digest_content(template, history)
            email_utils.send_mail(gmail_service, config.USER_EMAIL, content['subject'], content['body_html'])
            return f"Success: Sent digest '{content['subject']}'", 200

    except Exception as e:
        print(f"Runtime Error: {e}")
        return f"Internal Error: {str(e)}", 500