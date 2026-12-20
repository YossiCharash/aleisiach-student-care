import uuid

from pydantic import BaseModel


class SessionIdentity(BaseModel):
    user_id: uuid.UUID
    active_institution_id: uuid.UUID | None = None
