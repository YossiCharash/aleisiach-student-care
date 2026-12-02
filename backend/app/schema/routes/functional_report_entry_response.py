import uuid
from datetime import date, datetime

from pydantic import Field

from backend.app.schema.routes.functional_report_sections import FunctionalReportSections
from backend.app.schema.routes.staff_member_response import StaffMemberResponse


class FunctionalReportEntryResponse(FunctionalReportSections):
    id: uuid.UUID
    student_id: uuid.UUID
    report_date: date
    author_id: uuid.UUID
    author_name: str | None = None
    signers: list[StaffMemberResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
