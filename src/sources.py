"""Fetch Mx CLI and Mendix Studio Pro releases from GitHub."""
import re
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import requests
import config

TIMEOUT = 20


def _github_api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "release-watch"}
    if config.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"
    resp = requests.get(f"https://api.github.com/{path}", headers=headers, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def _version_key(version):
    return tuple(int(p) for p in re.findall(r"\d+", version))


def _format_date(iso):
    """'2026-10-23T14:37:11Z' -> 'October 23, 2026' (same style as the Studio Pro notes)."""
    if not iso:
        return ""
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d:%B} {d.day}, {d.year}"


# ---------------------------------------------------------------- Mx CLI

def fetch_mxcli_releases():
    """Stable Mx CLI releases (drafts and the rolling 'nightly' prerelease excluded), newest first."""
    releases = _github_api(f"repos/{config.MXCLI_REPO}/releases?per_page=30")
    out = []
    for r in releases:
        if r.get("draft") or r.get("prerelease"):
            continue
        out.append({
            "id": f"mxcli:{r['tag_name']}",
            "product": "mxcli",
            "version": r["tag_name"].lstrip("v"),
            "title": r.get("name") or r["tag_name"],
            "date": _format_date(r.get("published_at")),
            "notes": r.get("body") or "",
            "url": r["html_url"],
            "download_url": r["html_url"],
        })
    return sorted(out, key=lambda r: _version_key(r["version"]), reverse=True)


# ---------------------------------------------------------------- Studio Pro

# "## 11.16.0 {#11160}"
_HEADING = re.compile(r"^## (\d+\.\d+\.\d+)\s*(?:\{#([\w-]+)\})?\s*$", re.M)
_RELEASE_DATE = re.compile(r"\*\*Release date:\s*([^*]+)\*\*")
_BUTTON_HREF = re.compile(r'\{\{%\s*button[^%]*href="([^"]+)"[^%]*%\}\}')
_SHORTCODE = re.compile(r"\{\{[%<].*?[%>]\}\}", re.S)
_RELATIVE_LINK = re.compile(r"\]\((/[^)]*)\)")


def _clean_hugo(md):
    """Strip Hugo shortcodes and make relative doc links absolute."""
    md = _SHORTCODE.sub("", md)
    md = _RELATIVE_LINK.sub(lambda m: f"]({config.DOCS_SITE}{m.group(1)})", md)
    return re.sub(r"\n{3,}", "\n\n", md).strip()


def parse_studio_pro_notes(markdown, page_url):
    """Split one minor-version notes page (e.g. 11.16.md) into one entry per patch version."""
    body = markdown.split("\n---", 1)[-1] if markdown.startswith("---") else markdown
    matches = list(_HEADING.finditer(body))
    out = {}
    for i, m in enumerate(matches):
        version, anchor = m.group(1), m.group(2)
        section = body[m.end():matches[i + 1].start() if i + 1 < len(matches) else len(body)]
        date = _RELEASE_DATE.search(section)
        button = _BUTTON_HREF.search(section)
        if version in out:
            # The docs occasionally repeat a heading (e.g. 11.15.0); merge into the first one
            out[version]["notes"] = (out[version]["notes"] + "\n\n" + _clean_hugo(section)).strip()
            continue
        out[version] = {
            "id": f"studiopro:{version}",
            "product": "studiopro",
            "version": version,
            "title": f"Studio Pro {version}",
            "date": date.group(1).strip() if date else "",
            "notes": _clean_hugo(_RELEASE_DATE.sub("", section)),
            "url": f"{page_url}#{anchor}" if anchor else page_url,
            "download_url": button.group(1) if button else
                f"https://marketplace.mendix.com/link/studiopro/{version}",
        }
    return list(out.values())


def _fetch_notes_page(major, filename):
    raw = (f"https://raw.githubusercontent.com/{config.DOCS_REPO}/{config.DOCS_BRANCH}/"
           f"{config.STUDIO_PRO_NOTES_PATH}/{major}/{filename}")
    resp = requests.get(raw, timeout=TIMEOUT)
    resp.raise_for_status()
    minor = filename[:-3]
    return parse_studio_pro_notes(resp.text, f"{config.DOCS_SITE}/releasenotes/studio-pro/{minor}/")


def fetch_studio_pro_releases():
    """All Studio Pro patch versions documented in mendix/docs, newest first."""
    base = f"repos/{config.DOCS_REPO}/contents/{config.STUDIO_PRO_NOTES_PATH}?ref={config.DOCS_BRANCH}"
    majors = [e["name"] for e in _github_api(base) if e["type"] == "dir" and e["name"].isdigit()]

    pages = []
    for major in majors:
        listing = _github_api(base.replace("?ref=", f"/{major}?ref="))
        pages += [(major, e["name"]) for e in listing if re.fullmatch(r"\d+\.\d+\.md", e["name"])]

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda p: _fetch_notes_page(*p), pages))

    releases = [r for page in results for r in page]
    return sorted(releases, key=lambda r: _version_key(r["version"]), reverse=True)


def latest_per_major(releases):
    """First (newest) release of each major version, e.g. latest 11.x, 10.x, 9.x."""
    seen, out = set(), []
    for r in releases:
        major = r["version"].split(".")[0]
        if major not in seen:
            seen.add(major)
            out.append(r)
    return out
