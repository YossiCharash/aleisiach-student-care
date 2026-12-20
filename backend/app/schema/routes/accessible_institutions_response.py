import uuid

from pydantic import BaseModel

from backend.app.schema.routes.institution_option import InstitutionOption


class AccessibleInstitutionsResponse(BaseModel):
    active_institution_id: uuid.UUID | None
    institutions: list[InstitutionOption]
