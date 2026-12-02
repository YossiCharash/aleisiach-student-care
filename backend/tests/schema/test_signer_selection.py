import uuid

import pytest
from pydantic import ValidationError

from backend.app.schema.routes.signer_selection import SignerSelection


def test_signers_default_to_none_selected() -> None:
    assert SignerSelection().signer_ids == []


def test_duplicate_signers_are_dropped_keeping_order() -> None:
    first, second = uuid.uuid4(), uuid.uuid4()

    selection = SignerSelection(signer_ids=[first, second, first])

    assert selection.signer_ids == [first, second]


def test_too_many_signers_are_rejected() -> None:
    with pytest.raises(ValidationError):
        SignerSelection(signer_ids=[uuid.uuid4() for _ in range(21)])
