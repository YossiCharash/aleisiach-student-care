import uuid

from pydantic import BaseModel


class InstitutionOption(BaseModel):
    id: uuid.UUID
    name: str
    is_home: bool
