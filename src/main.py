import functions_framework
import ai_utils
import config
import email_template
import email_utils
import sources
import state


def find_new_releases(previous):
    """
    Returns (new_releases, current_state, first_run).
    On the first run nothing is "new", so the latest release of each track is sent as a baseline.
    """
    mxcli = sources.fetch_mxcli_releases()
    studio_pro = sources.fetch_studio_pro_releases()
    current = {"mxcli": [r["id"] for r in mxcli], "studiopro": [r["id"] for r in studio_pro]}

    if previous is None:
        return mxcli[:1] + sources.latest_per_major(studio_pro)[:2], current, True

    seen = set(previous.get("mxcli", [])) | set(previous.get("studiopro", []))
    new = [r for r in mxcli + studio_pro if r["id"] not in seen]
    return new, current, False


def run(dry_run=False):
    previous = state.load_state(config.GCS_BUCKET, config.STATE_BLOB)
    new, current, first_run = find_new_releases(previous)

    if not new:
        return "No new releases."

    releases = new[:config.MAX_RELEASES_PER_EMAIL]
    digest, model = ai_utils.summarize_releases(releases)
    body_html, body_text = email_template.render_email(releases, digest, model, first_run)

    versions = ", ".join(
        f"{email_template.PRODUCTS[r['product']]['name']} {r['version']}" for r in releases)
    subject = f"[Release Watch] {versions}"

    if dry_run:
        return subject, body_html

    email_utils.send_mail(email_utils.get_gmail_service(), config.USER_EMAIL,
                          subject, body_html, body_text)
    # Save only after the email went out, so a failed send is retried tomorrow
    state.save_state(config.GCS_BUCKET, config.STATE_BLOB, current)
    return f"Sent: {subject}"


@functions_framework.http
def release_watch(request):
    """Cloud Function entry point, triggered daily by Cloud Scheduler."""
    try:
        result = run()
        print(result)
        return result, 200
    except Exception as e:
        print(f"Runtime Error: {e}")
        return f"Internal Error: {e}", 500
