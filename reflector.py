from gemini_client import call_gemini, call_gemini_json

REFLECTION_PROMPT_TEMPLATE = """You are a critical reviewer agent. Your job is to
check a draft business document against the original user request and find real
problems - not to nitpick style.

Original user request:
---
{request}
---

Document type: {doc_type}

Full draft (section by section):
---
{draft}
---

Carefully check for:
- Missing information the user explicitly asked for
- Unresolved ambiguity that should have been addressed with a reasonable assumption
- Tone mismatches (e.g. if the user mentioned an upset client, is the tone
  appropriately diplomatic and solution-oriented rather than generic?)
- Generic, filler, or weak content that doesn't actually address the request
- Missing sections a document of this type would be expected to have

Return ONLY a valid JSON array of issues found, no markdown fences, no commentary.
If there are NO real issues, return an empty array: []

Format:
[
  {{
    "issue": "short description of what's wrong",
    "section": "exact section title from the draft this applies to",
    "fix_instruction": "specific instruction for how to rewrite that section to fix it"
  }}
]

Limit to the most important 0-5 issues. Do not invent issues just to have something
to report.
"""

PATCH_PROMPT_TEMPLATE = """You are revising one section of a business document based
on reviewer feedback.

Original user request:
---
{request}
---

Section being revised: "{section}"

Current content:
---
{current_content}
---

Reviewer feedback to address:
{fix_instruction}

Rewrite this section's content to fully address the feedback. Keep it professional,
concise, and business-appropriate. Do not include the section title in your output,
just the revised body content. Do not mention that this is a revision.
"""


def reflect_on_draft(user_request: str, doc_type: str, sections: dict) -> list[dict]:
    """
    Sends the full draft back to Gemini for critique.
    Returns a list of issue dicts (may be empty if no issues found).
    """
    draft_text = "\n\n".join(f"## {title}\n{content}" for title, content in sections.items())

    prompt = REFLECTION_PROMPT_TEMPLATE.format(
        request=user_request,
        doc_type=doc_type,
        draft=draft_text,
    )

    issues = call_gemini_json(prompt)

    if not isinstance(issues, list):
        return []

    # Only keep issues that reference a section that actually exists,
    # to avoid patching a section title that doesn't exist in the draft.
    valid_issues = [
        issue for issue in issues
        if isinstance(issue, dict) and issue.get("section") in sections
    ]
    return valid_issues


def apply_patches(user_request: str, sections: dict, issues: list[dict]) -> dict:
    """
    For each valid issue, regenerates that section's content using the
    fix_instruction, and overwrites it in the sections dict.
    Returns the patched sections dict (mutated copy).
    """
    patched = dict(sections)

    for issue in issues:
        section = issue["section"]
        fix_instruction = issue.get("fix_instruction", "")
        current_content = patched.get(section, "")

        prompt = PATCH_PROMPT_TEMPLATE.format(
            request=user_request,
            section=section,
            current_content=current_content,
            fix_instruction=fix_instruction,
        )

        try:
            new_content = call_gemini(prompt).strip()
            patched[section] = new_content
        except RuntimeError:
            # If the patch call fails even after retries, keep the original
            # content rather than losing the section entirely.
            continue

    return patched
