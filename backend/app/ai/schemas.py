"""Response contract for on-demand discussion summaries."""

from typing import Literal

from pydantic import BaseModel, Field


class SummaryRead(BaseModel):
    post_id: int
    summary: str = Field(min_length=1, max_length=4000)
    ai_generated: Literal[True] = True
