from pydantic import BaseModel, Field, field_validator


class AgentRequest(BaseModel):
    request: str = Field(..., min_length=1, max_length=2000)

    @field_validator("request")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("request must not be empty or whitespace-only")
        return v.strip()


class TaskStep(BaseModel):
    step: int
    task: str
    purpose: str


class ReflectionIssue(BaseModel):
    issue: str
    section: str
    fix_instruction: str


class AgentResponse(BaseModel):
    document_type: str
    plan: list[TaskStep]
    reflection_notes: list[ReflectionIssue]
    docx_path: str
    summary: str
