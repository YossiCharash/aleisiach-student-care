import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from backend.app.client.audit.audit_log_repository import AuditLogRepository
from backend.app.client.database.provider import SessionDep
from backend.app.client.institutions.institution_repository import InstitutionRepository
from backend.app.client.users.network_access_repository import NetworkAccessRepository
from backend.app.client.users.user_repository import UserRepository
from backend.app.routes.security import SuperAdmin, require_super_admin
from backend.app.schema.routes.network_manager_response import NetworkManagerResponse
from backend.app.schema.routes.network_manager_update_request import NetworkManagerUpdateRequest
from backend.app.service.audit.audit_logger import AuditLogger
from backend.app.service.institutions.network_manager_service import NetworkManagerService


def get_network_manager_service(session: SessionDep) -> NetworkManagerService:
    return NetworkManagerService(
        InstitutionRepository(session),
        NetworkAccessRepository(session),
        UserRepository(session),
        AuditLogger(AuditLogRepository(session)),
    )


ServiceDep = Annotated[NetworkManagerService, Depends(get_network_manager_service)]

router = APIRouter(
    prefix="/network-managers",
    tags=["network-managers"],
    dependencies=[Depends(require_super_admin)],
)


@router.get("", response_model=list[NetworkManagerResponse])
def list_network_managers(service: ServiceDep) -> list[NetworkManagerResponse]:
    return service.list_managers()


@router.put("/{user_id}", response_model=NetworkManagerResponse)
def set_network_manager_institutions(
    user_id: uuid.UUID,
    request: NetworkManagerUpdateRequest,
    service: ServiceDep,
    admin: SuperAdmin,
) -> NetworkManagerResponse:
    return service.set_institutions(user_id, request.institution_ids, admin.id)
