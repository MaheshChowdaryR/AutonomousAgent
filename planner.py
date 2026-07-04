from gemini_client import call_gemini_json

PLANNER_PROMPT_TEMPLATE = """You are an autonomous planning agent for a document-generation system.

A user has made the following request:
---
{request}
---

Your job:
1. Identify the target business document type (e.g. Proposal, Meeting Minutes,
   Project Plan, Business Report, Technical Design, SOP, Product Specification,
   Status/Incident Report, etc). If the user did not explicitly state the type,
   infer the most reasonable one from context.
2. Break down the work into an ordered task list needed to produce this document.
3. If the request is ambiguous, incomplete, or has conflicting requirements, include
   an explicit task with "task": "Document Assumptions" that states, in "purpose",
   exactly what you are assuming and why, so the rest of the plan can proceed.
4. Keep the plan to 4-8 steps. Each step should correspond to a section or concrete
   piece of work in the final document (e.g. "Executive Summary", "Budget Table",
   "Timeline", "Risks", "Next Steps").

Return ONLY a valid JSON array, no markdown fences, no commentary, in this exact shape:

[
  {{"step": 1, "task": "short task name", "purpose": "what this accomplishes and why"}},
  ...
]

Also, as the very first element include a step with "task": "Identify Document Type"
whose "purpose" states the inferred/stated document type explicitly (e.g.
"purpose": "Document type: Project Plan").
"""


def generate_plan(user_request: str) -> list[dict]:
    prompt = PLANNER_PROMPT_TEMPLATE.format(request=user_request)
    plan = call_gemini_json(prompt)

    if not isinstance(plan, list) or len(plan) == 0:
        raise ValueError("Planner did not return a valid task list")

    return plan


def extract_document_type(plan: list[dict]) -> str:
    """
    Pulls the document type out of the first plan step's purpose field.
    Falls back to a generic label if not found.
    """
    first = plan[0] if plan else {}
    purpose = first.get("purpose", "")
    if "Document type:" in purpose:
        return purpose.split("Document type:")[-1].strip()
    return "Business Document"
