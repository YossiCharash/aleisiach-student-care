import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base
from backend.app.models.client.institution import Institution


class NetworkAccessGrant(Base):
    __tablename__ = "network_access_grants"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    institution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Institution.id), primary_key=True, index=True
    )
    granted_by: Mapped[uuid.UUID] = mapped_column(nullable=False)
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
