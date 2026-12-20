from pydantic import BaseModel


class InvitationMessage(BaseModel):
    email: str
    link: str
    valid_hours: int
