import uuid

from pydantic import BaseModel, field_validator


class NetworkManagerUpdateRequest(BaseModel):
    institution_ids: list[uuid.UUID]

    @field_validator("institution_ids")
    @classmethod
    def _unique(cls, values: list[uuid.UUID]) -> list[uuid.UUID]:
        return list(dict.fromkeys(values))
