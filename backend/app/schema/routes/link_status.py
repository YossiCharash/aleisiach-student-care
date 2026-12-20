from enum import StrEnum


class LinkStatus(StrEnum):
    VALID = "valid"
    ALREADY_ACTIVE = "already_active"
    EXPIRED = "expired"
    INVALID = "invalid"
