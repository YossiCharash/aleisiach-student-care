import uuid

from pydantic import BaseModel, Field, field_validator

_MAX_SIGNERS = 20


class SignerSelection(BaseModel):
    signer_ids: list[uuid.UUID] = Field(default_factory=list, max_length=_MAX_SIGNERS)

    @field_validator("signer_ids")
    @classmethod
    def _unique_signers(cls, values: list[uuid.UUID]) -> list[uuid.UUID]:
        return list(dict.fromkeys(values))
