import uuid

from pydantic import BaseModel


class ActiveInstitutionRequest(BaseModel):
    institution_id: uuid.UUID
