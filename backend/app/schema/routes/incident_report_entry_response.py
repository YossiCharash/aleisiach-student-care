import uuid
from datetime import datetime

from pydantic import Field

from backend.app.schema.routes.incident_report_fields import IncidentReportFields
from backend.app.schema.routes.staff_member_response import StaffMemberResponse


class IncidentReportEntryResponse(IncidentReportFields):
    id: uuid.UUID
    student_id: uuid.UUID
    author_id: uuid.UUID
    author_name: str | None = None
    signers: list[StaffMemberResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
