import uuid

from pydantic import BaseModel


class NetworkManagerResponse(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    home_institution_id: uuid.UUID
    home_institution_name: str
    institution_ids: list[uuid.UUID]
