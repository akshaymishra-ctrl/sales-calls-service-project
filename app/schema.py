from __future__ import annotations
from pydantic import BaseModel, Field, AwareDatetime
from typing import Optional, List

class CallBase(BaseModel):
    call_id: str
    agent_id: str
    customer_id: str
    language: str
    start_time: AwareDatetime
    duration_seconds: int
    transcript: str
    agent_words: int
    total_words: int
    agent_talk_ratio: float
    customer_sentiment: float

class CallOut(CallBase):
    id: int

class CallDetail(CallOut):
    meta: Optional[dict] = None

class CallsQuery(BaseModel):
    limit: int = Field(20, ge=1, le=200)
    offset: int = Field(0, ge=0)
    agent_id: Optional[str] = None
    from_date: Optional[AwareDatetime] = None
    to_date: Optional[AwareDatetime] = None
    min_sentiment: Optional[float] = Field(None, ge=-1, le=1)
    max_sentiment: Optional[float] = Field(None, ge=-1, le=1)

class AgentAnalytics(BaseModel):
    agent_id: str
    avg_sentiment: float
    avg_talk_ratio: float
    total_calls: int

class RecommendationOut(BaseModel):
    nearest_call_ids: List[str]
    coaching_nudges: List[str]
