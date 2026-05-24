from typing import List, Optional
from pydantic import BaseModel, Field


class SMSRequest(BaseModel):
    sender: str = Field(..., examples=["JK-SmplPL"])
    text: str = Field(..., examples=["Rs.95.15 on Zomato charged via Simpl."])


class BatchSMSRequest(BaseModel):
    messages: List[SMSRequest]


class FeedbackRequest(BaseModel):
    text: str
    predicted_category: str
    corrected_category: str
    sender: Optional[str] = None
    notes: Optional[str] = None
