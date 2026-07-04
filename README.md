# Autonomous Document-Generation Agent

A FastAPI service that takes a natural language request, autonomously plans the
steps needed, executes them via Gemini, **self-reflects on its own draft to catch
gaps, patches it, and returns a polished Word (.docx) document.**

This is not a single-prompt wrapper — it implements a real **plan → execute →
reflect → patch** loop, which is the mandatory engineering improvement for this
assignment (see "Engineering Improvement" section below).

## Setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Add your Gemini API key**
   Copy `.env.example` to `.env` and fill in your key:
   ```
   GEMINI_API_KEY=your_key_here
   GEMINI_MODEL=gemini-2.0-flash
   ```

3. **Run the server**
   ```bash
   uvicorn main:app --reload
   ```
   Server runs at `http://localhost:8000`. Interactive docs at
   `http://localhost:8000/docs`.

4. **Test it**
   Either use the Swagger UI at `/docs`, or run the included test script
   (server must already be running in another terminal):
   ```bash
   python test_requests.py
   ```

## API

### `POST /agent`
Request body:
```json
{"request": "Create a project plan for launching a mobile app in Q3."}
```

Response:
```json
{
  "document_type": "Project Plan",
  "plan": [
    {"step": 1, "task": "Identify Document Type", "purpose": "Document type: Project Plan"},
    {"step": 2, "task": "Executive Summary", "purpose": "..."},
    ...
  ],
  "reflection_notes": [
    {"issue": "...", "section": "...", "fix_instruction": "..."}
  ],
  "docx_path": "outputs/project-plan-20260704153000.docx",
  "summary": "Generated a Project Plan with 6 sections based on your request. ..."
}
```

### `GET /agent/download/{filename}`
Downloads the generated `.docx` file directly.

## Architecture

```
main.py
 ├── planner.py    → Gemini call: breaks request into an ordered task list (JSON),
 │                    infers document type, surfaces assumptions if request is ambiguous
 ├── executor.py   → Gemini call per task: generates actual section content,
 │                    invents plausible mock data where the user didn't provide specifics
 ├── reflector.py  → Gemini call: critiques the full draft against the original
 │                    request, returns structured issues, then re-generates and
 │                    patches only the flagged sections
 ├── docx_builder.py → Renders final sections into a styled Word document
 │                      (headings, bullet lists, simple tables)
 └── gemini_client.py → Shared Gemini wrapper with retry logic and defensive
                         JSON parsing (strips markdown fences, isolates JSON
                         from surrounding commentary)
```

## Engineering Improvement: Reflection / Self-Check

**What I implemented:** After the executor generates the full draft, the draft is
sent back to Gemini along with the original user request, asking it to critique
the draft — checking for missing sections, unresolved ambiguities, generic/weak
content, or tone mismatches. It returns a structured list of issues. For each
issue, the affected section is regenerated with a targeted fix instruction and
patched into the final document before the `.docx` is rendered.

**Why I chose this over the alternatives:** Conversation memory and RAG don't
fit a single-shot document generation task with no external knowledge base.
Multi-step planning and request validation are useful but are table-stakes —
almost every submission will have some version of them by default. Reflection
is the one feature that makes the agent *self-correcting* rather than just
*multi-step*: it verifies its own output against intent before returning,
which is genuinely agentic behavior.

**How it improves the agent:** It turns a one-shot generator into a
self-correcting system. This is most visible on the ambiguous test case — a
first-pass draft is likely to miss the diplomatic tone needed when a client is
upset about delays/budget, or skip addressing the budget concern directly.
The reflection pass catches this and patches it before the document is
finalized, which you can show directly in the `reflection_notes` field of the
API response and in the before/after content.

## Additional resilience: Retry & fallback logic

Every Gemini call goes through `gemini_client.call_gemini`, which retries once
with backoff on failure, and `call_gemini_json`, which retries with a stricter
"return ONLY valid JSON" instruction if the first response can't be parsed
(Gemini sometimes wraps JSON in markdown fences or adds commentary). If
reflection itself fails after retries, the agent logs a warning and returns
the unpatched draft rather than failing the whole request — the reflection
step enhances output but is never a hard dependency for producing a document.

## Test Cases

**1. Standard request:**
```
Create a project plan for launching a mobile app in Q3.
```

**2. Complex / ambiguous request:**
```
We need some kind of report for the client meeting, not sure what exactly,
they're upset about delays and budget, make it look good.
```
This forces the planner to infer the document type, explicitly state its
assumptions in the plan, and produce a diplomatically-toned document that
addresses the delay/budget concerns — visible directly in the `plan` and
`reflection_notes` fields.

## Tradeoff Discussion Note

**Autonomous Planning vs. Deterministic Workflows:** This system uses a
semi-autonomous loop (LLM-generated plan and content) gated by a deterministic
reflection/patch step, rather than either a fully rigid template pipeline or
fully freeform agent looping indefinitely. This keeps output quality
predictable within a time-boxed build while still demonstrating genuine
autonomous planning and self-correction.

