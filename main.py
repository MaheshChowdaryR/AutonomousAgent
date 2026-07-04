import os
import logging
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import ValidationError

from models import AgentRequest, AgentResponse
from planner import generate_plan, extract_document_type
from executor import execute_plan
from reflector import reflect_on_draft, apply_patches
from docx_builder import build_docx

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agent")

app = FastAPI(
    title="Autonomous Document Agent",
    description="Plans, executes, reflects, and produces a polished Word document from a natural language request.",
    version="1.0.0",
)


@app.get("/")
def root():
    return {"status": "ok", "message": "Autonomous Document Agent is running. POST to /agent."}


@app.post("/agent", response_model=AgentResponse)
def run_agent(payload: AgentRequest):
    user_request = payload.request

    # Step 1: Planning
    try:
        logger.info("Generating plan for request: %s", user_request)
        plan = generate_plan(user_request)
        doc_type = extract_document_type(plan)
    except Exception as e:
        logger.error("Planning failed: %s", e)
        raise HTTPException(status_code=502, detail=f"Planning step failed: {e}")

    # Step 2: Execution
    try:
        logger.info("Executing %d planned tasks", len(plan))
        sections = execute_plan(user_request, doc_type, plan)
        if not sections:
            raise ValueError("Executor produced no sections")
    except Exception as e:
        logger.error("Execution failed: %s", e)
        raise HTTPException(status_code=502, detail=f"Execution step failed: {e}")

    # Step 3: Reflection / self-check
    reflection_notes = []
    try:
        logger.info("Running reflection pass")
        issues = reflect_on_draft(user_request, doc_type, sections)
        if issues:
            logger.info("Reflection found %d issue(s); applying patches", len(issues))
            sections = apply_patches(user_request, sections, issues)
            reflection_notes = issues
        else:
            logger.info("Reflection found no issues")
    except Exception as e:
        # Reflection is an enhancement, not a hard requirement to produce a
        # document. If it fails, log it and continue with the unpatched draft
        # rather than failing the whole request.
        logger.warning("Reflection step failed, continuing without patches: %s", e)

    # Step 4: Document generation
    try:
        docx_relative_path = build_docx(doc_type, sections, user_request)
    except Exception as e:
        logger.error("Document generation failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Document generation failed: {e}")

    summary = (
        f"Generated a {doc_type} with {len(sections)} sections based on your request. "
        f"{'Reflection identified and fixed ' + str(len(reflection_notes)) + ' issue(s) before finalizing.' if reflection_notes else 'No issues found during self-check.'}"
    )

    return AgentResponse(
        document_type=doc_type,
        plan=plan,
        reflection_notes=reflection_notes,
        docx_path=docx_relative_path,
        summary=summary,
    )


@app.get("/agent/download/{filename}")
def download_file(filename: str):
    filepath = os.path.join(os.path.dirname(__file__), "outputs", filename)
    if not os.path.isfile(filepath):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        filepath,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename,
    )
