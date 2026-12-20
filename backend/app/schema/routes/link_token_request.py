from pydantic import BaseModel, Field


class LinkTokenRequest(BaseModel):
    token: str = Field(min_length=1)
