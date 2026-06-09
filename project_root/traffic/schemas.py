# project_root/traffic/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, Any

class RateLimitedTask(BaseModel):
    task_id: str
    payload_text: str
    estimated_tokens: int = 0
    priority_level: int = Field(default=1, ge=1, le=5)

class ThrottlingReport(BaseModel):
    task_id: str
    was_delayed: bool
    delay_duration_sec: float
    current_bucket_level: int
    execution_status: str
