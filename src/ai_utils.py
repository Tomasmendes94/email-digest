import json
import re
from pydantic import BaseModel
from google import genai
from google.genai import types
import config

MAX_NOTES_CHARS = 40000


class NoteSection(BaseModel):
    title: str
    items: list[str]


class ReleaseSummary(BaseModel):
    id: str
    tldr: str
    highlights: list[str]
    action_required: list[str]
    sections: list[NoteSection]


class Digest(BaseModel):
    headline: str
    intro: str
    releases: list[ReleaseSummary]


PRODUCT_NAMES = {"mxcli": "Mx CLI (mendixlabs/mxcli)", "studiopro": "Mendix Studio Pro"}

PROMPT = """
You are writing a release-watch email for an experienced Mendix developer.
Below are newly published releases. For EACH release, turn its raw release notes into:

- tldr: 1-2 sentences on what this release is about and why it matters.
- highlights: the 3-5 most impactful changes, each one short sentence.
- action_required: anything the developer must act on - breaking changes, required module
  upgrades, deprecations, removed features, notable known issues. Empty list if none.
- sections: the release notes condensed and grouped (e.g. "New Features", "Improvements",
  "Fixes", "Deprecations", "Known Issues"). Keep every user-facing change but rewrite each
  as one concise line. Skip pure internal chores (CI, refactors, dependency bumps) unless relevant.
  If there are many small fixes, keep the notable ones and end with "...and N more fixes."
  Keep it compact: at most {max_items} section items per release in total.

Also write:
- headline: one punchy line (max ~10 words) summarising the whole email.
- intro: 1-2 friendly sentences framing what landed today.

Rules:
- Use ONLY information from the notes. Never invent features, versions or dates.
- Inline formatting allowed: **bold**, `code`, [text](https://absolute-url). No other markdown, no HTML.
- Copy each release "id" exactly as given.

RELEASES:
{releases}
"""


def summarize_releases(releases):
    """Returns (Digest dict, model name). Falls back to a non-AI digest if every model fails."""
    payload = "\n\n".join(
        f"=== id: {r['id']} | {PRODUCT_NAMES[r['product']]} {r['version']} | released {r['date']} ===\n"
        f"{r['notes'][:MAX_NOTES_CHARS] or '(no release notes published)'}"
        for r in releases
    )
    # Shrink per-release detail as the batch grows, so the email stays under Gmail's ~100 KB clip limit
    max_items = max(8, 60 // len(releases))
    client = genai.Client(vertexai=True, project=config.PROJECT_ID, location=config.AI_LOCATION)

    for model in config.AI_MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=PROMPT.format(releases=payload, max_items=max_items),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=Digest,
                ),
            )
            digest = response.parsed or Digest.model_validate(json.loads(response.text))
            return digest.model_dump(), model
        except Exception as e:
            print(f"AI model {model} failed: {e}")

    return fallback_digest(releases), None


def fallback_digest(releases):
    """Plain digest built straight from the markdown, used when no AI model is reachable."""
    out = []
    for r in releases:
        sections, current = [], None
        for line in r["notes"].splitlines():
            heading = re.match(r"^#{2,4}\s+(.*)", line)
            bullet = re.match(r"^\s*[*-]\s+(.*)", line)
            if heading:
                current = {"title": heading.group(1).strip(), "items": []}
                sections.append(current)
            elif bullet:
                if current is None:
                    current = {"title": "Changes", "items": []}
                    sections.append(current)
                current["items"].append(bullet.group(1).strip())
        # Keep it short: Gmail clips emails over ~100 KB, and the full notes are one click away
        sections = [dict(s, items=[i[:280] for i in s["items"][:8]])
                    for s in sections if s["items"]][:6]
        out.append({"id": r["id"], "tldr": "", "highlights": [], "action_required": [],
                    "sections": sections})
    n = len(releases)
    return {"headline": f"{n} new release{'s' if n != 1 else ''}",
            "intro": "AI summary unavailable today - here are the raw release notes.",
            "releases": out}
