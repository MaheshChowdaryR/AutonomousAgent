from gemini_client import call_gemini

SECTION_PROMPT_TEMPLATE = """You are an autonomous execution agent writing one section
of a business document.

Original user request:
---
{request}
---

Document type: {doc_type}

You are writing the section: "{task}"
Purpose of this section: {purpose}

Instructions:
- Write clear, professional, well-structured content for this section only.
- If specific data (numbers, names, dates, figures) is not provided by the user,
  invent plausible, realistic placeholder/mock data rather than leaving gaps or
  asking questions. Label estimates as such where natural (e.g. "estimated").
- Do not repeat the section title in the body; just write the content.
- Do not include markdown headers (#). Use plain paragraphs and, where genuinely
  useful, simple bullet points (using "- ") or a simple table represented as
  pipe-separated rows if tabular data fits (e.g. budgets, timelines).
- Keep it focused and business-appropriate. Avoid filler and generic fluff.

Write the section content now.
"""


def execute_plan(user_request: str, doc_type: str, plan: list[dict]) -> dict:
    """
    Executes each task in the plan by generating section content via Gemini.
    Skips the "Identify Document Type" and "Document Assumptions" meta-steps
    from becoming full prose sections but still surfaces assumptions as a
    real section so it's visible in the output.
    Returns an ordered dict: {section_title: content}
    """
    sections: dict[str, str] = {}

    for item in plan:
        task = item.get("task", "").strip()
        purpose = item.get("purpose", "").strip()

        if task.lower() == "identify document type":
            # Metadata only, not a document section.
            continue

        prompt = SECTION_PROMPT_TEMPLATE.format(
            request=user_request,
            doc_type=doc_type,
            task=task,
            purpose=purpose,
        )
        content = call_gemini(prompt)
        sections[task] = content.strip()

    return sections
