"""Email-safe HTML template (table layout, inline styles) for the release watch."""
import html
import re
from datetime import datetime, timezone

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
MONO = "SFMono-Regular,Consolas,'Liberation Mono',Menlo,monospace"

PRODUCTS = {
    "mxcli": {"name": "Mx CLI", "accent": "#7C3AED", "tint": "#F4EFFE", "icon": "&gt;_",
              "download": "View on GitHub", "notes": "Full changelog"},
    "studiopro": {"name": "Studio Pro", "accent": "#146FF4", "tint": "#EDF4FF", "icon": "&#9670;",
                  "download": "Download from Marketplace", "notes": "Full release notes"},
}

INK, MUTED, LINE, PAGE = "#0F172A", "#64748B", "#E2E8F0", "#EEF2F7"


def _inline(text, accent):
    """Escape text and render the small markdown subset the AI is allowed to use."""
    t = html.escape(text or "", quote=False)
    t = re.sub(r"`([^`]+)`",
               rf'<code style="font-family:{MONO};font-size:12.5px;background:#F1F5F9;'
               rf'border:1px solid {LINE};border-radius:4px;padding:1px 5px;color:{INK};">\1</code>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r'<strong style="color:#0B1220;">\1</strong>', t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
               rf'<a href="\2" style="color:{accent};text-decoration:none;font-weight:600;">\1</a>', t)
    return t


def _list(items, accent, marker="&#8226;", color=None):
    rows = "".join(
        f'<tr><td valign="top" style="width:18px;padding:3px 0;color:{color or accent};'
        f'font-size:14px;line-height:22px;">{marker}</td>'
        f'<td style="padding:3px 0;font-size:14px;line-height:22px;color:#334155;">'
        f'{_inline(item, accent)}</td></tr>'
        for item in items)
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{rows}</table>'


def _button(href, label, accent, filled):
    style = (f"background:{accent};color:#ffffff;border:1px solid {accent};" if filled
             else f"background:#ffffff;color:{accent};border:1px solid {accent};")
    return (f'<a href="{html.escape(href)}" style="{style}display:inline-block;font-size:13px;'
            f'font-weight:600;text-decoration:none;padding:9px 16px;border-radius:8px;'
            f'margin:0 8px 8px 0;">{label}</a>')


def _release_card(release, summary):
    p = PRODUCTS[release["product"]]
    a = p["accent"]
    version = release["version"]
    if release["product"] == "mxcli":
        version = f"v{version}"

    parts = []
    if summary.get("tldr"):
        parts.append(
            f'<div style="background:{p["tint"]};border-radius:10px;padding:14px 16px;margin:0 0 20px;'
            f'font-size:15px;line-height:23px;color:{INK};">'
            f'<span style="font-size:11px;font-weight:700;letter-spacing:1px;color:{a};">TL;DR&nbsp;&nbsp;</span>'
            f'{_inline(summary["tldr"], a)}</div>')

    if summary.get("highlights"):
        parts.append(_heading("Highlights", a) + _list(summary["highlights"], a, "&#10022;"))

    if summary.get("action_required"):
        parts.append(
            f'<div style="background:#FFF8EB;border:1px solid #FDE3B0;border-left:4px solid #F59E0B;'
            f'border-radius:10px;padding:12px 16px;margin:20px 0 4px;">'
            f'<div style="font-size:12px;font-weight:700;letter-spacing:.6px;color:#B45309;'
            f'margin-bottom:6px;">&#9888;&nbsp; ACTION REQUIRED</div>'
            f'{_list(summary["action_required"], "#B45309", "&#8250;", "#D97706")}</div>')

    for section in summary.get("sections", []):
        if section.get("items"):
            parts.append(_heading(section["title"], MUTED) + _list(section["items"], a))

    buttons = (_button(release["download_url"], p["download"], a, True) +
               (_button(release["url"], p["notes"], a, False)
                if release["url"] != release["download_url"] else ""))

    return f"""
<tr><td style="padding:0 0 22px;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"
         style="background:#ffffff;border:1px solid {LINE};border-radius:16px;border-collapse:separate;">
    <tr><td style="height:5px;line-height:5px;font-size:0;background:{a};border-radius:16px 16px 0 0;">&nbsp;</td></tr>
    <tr><td style="padding:24px 28px 8px;">
      <span style="display:inline-block;background:{p["tint"]};color:{a};font-size:11px;font-weight:700;
                   letter-spacing:1px;text-transform:uppercase;padding:5px 10px;border-radius:999px;">
        {p["icon"]}&nbsp; {p["name"]}</span>
      <div style="font-size:30px;line-height:36px;font-weight:800;color:{INK};margin:12px 0 2px;
                  letter-spacing:-.5px;">{html.escape(version)}</div>
      <div style="font-size:13px;color:{MUTED};margin-bottom:20px;">
        Released {html.escape(release["date"] or "recently")}</div>
      {"".join(parts)}
      <div style="padding:18px 0 14px;">{buttons}</div>
    </td></tr>
  </table>
</td></tr>"""


def _heading(title, color):
    return (f'<div style="font-size:11px;font-weight:700;letter-spacing:1.2px;text-transform:uppercase;'
            f'color:{color};margin:22px 0 8px;">{html.escape(title)}</div>')


def _version_chip(release):
    p = PRODUCTS[release["product"]]
    v = ("v" if release["product"] == "mxcli" else "") + release["version"]
    return (f'<span style="display:inline-block;background:rgba(255,255,255,.10);'
            f'border:1px solid rgba(255,255,255,.22);color:#ffffff;font-size:13px;font-weight:600;'
            f'padding:6px 12px;border-radius:999px;margin:0 6px 8px 0;">'
            f'<span style="color:{p["accent"] if p["accent"] != "#146FF4" else "#7FB2FF"};">&#9679;</span>'
            f'&nbsp;{p["name"]} {html.escape(v)}</span>')


def render_email(releases, digest, model, first_run=False):
    """Returns (html, plain_text) for the given releases and AI digest."""
    by_id = {s["id"]: s for s in digest.get("releases", [])}
    cards = "".join(_release_card(r, by_id.get(r["id"], {})) for r in releases)
    chips = "".join(_version_chip(r) for r in releases)
    today = datetime.now(timezone.utc).strftime("%A, %d %B %Y")
    eyebrow = "RELEASE WATCH IS LIVE" if first_run else "RELEASE WATCH"
    intro = digest.get("intro", "")
    if first_run:
        intro = ("You're all set - from now on you'll get an email whenever a new Mx CLI or "
                 "Mendix Studio Pro version is published. Here's where things stand today. ") + intro
    credit = f"Summarised by {html.escape(model)} on Vertex AI" if model else "AI summary unavailable"

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>{html.escape(digest.get("headline", ""))}</title></head>
<body style="margin:0;padding:0;background:{PAGE};font-family:{FONT};-webkit-font-smoothing:antialiased;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{html.escape(digest.get("intro", ""))}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{PAGE};">
<tr><td align="center" style="padding:28px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:640px;">

  <tr><td style="padding:0 0 22px;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" bgcolor="#0B1530"
           style="background:#0B1530;background-image:linear-gradient(135deg,#0B1530 0%,#1B2F6E 55%,#4C2A9E 100%);
                  border-radius:18px;border-collapse:separate;">
      <tr><td style="padding:32px 32px 26px;">
        <div style="font-size:11px;font-weight:700;letter-spacing:2px;color:#9DB6FF;">{eyebrow} &middot; {today.upper()}</div>
        <div style="font-size:28px;line-height:34px;font-weight:800;color:#ffffff;margin:12px 0 10px;
                    letter-spacing:-.4px;">{_inline(digest.get("headline", ""), "#ffffff")}</div>
        <div style="font-size:15px;line-height:23px;color:#C8D3F0;margin-bottom:20px;">{_inline(intro, "#ffffff")}</div>
        {chips}
      </td></tr>
    </table>
  </td></tr>

  {cards}

  <tr><td align="center" style="padding:6px 20px 10px;font-size:12px;line-height:19px;color:#94A3B8;">
    Checked daily from
    <a href="https://github.com/mendixlabs/mxcli/releases" style="color:#64748B;">mendixlabs/mxcli</a> and
    <a href="https://docs.mendix.com/releasenotes/studio-pro/" style="color:#64748B;">Mendix Studio Pro release notes</a><br>
    {credit} &middot; Cloud Function <span style="font-family:{MONO};">release-watch</span>
  </td></tr>

</table>
</td></tr></table>
</body></html>"""
    return page, _plain_text(releases, digest)


def _plain_text(releases, digest):
    by_id = {s["id"]: s for s in digest.get("releases", [])}
    lines = [digest.get("headline", ""), digest.get("intro", ""), ""]
    for r in releases:
        s = by_id.get(r["id"], {})
        lines += [f"== {PRODUCTS[r['product']]['name']} {r['version']} ({r['date']}) ==", s.get("tldr", "")]
        lines += [f"! {x}" for x in s.get("action_required", [])]
        lines += [f"* {x}" for x in s.get("highlights", [])]
        lines += [f"Release notes: {r['url']}", ""]
    return "\n".join(lines)
