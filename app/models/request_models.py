from pydantic import BaseModel

class TextPipelineRequest(BaseModel):
    resume_text: str
    jd_text: str
