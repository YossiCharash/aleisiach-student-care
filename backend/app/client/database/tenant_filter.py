from sqlalchemy import and_, event, or_, select
from sqlalchemy.orm import ORMExecuteState, Session, with_loader_criteria

from backend.app.client.database.tenant_binding import TenantBinding
from backend.app.models.client.audit_log import AuditLog
from backend.app.models.client.network_access_grant import NetworkAccessGrant
from backend.app.models.client.tenant_scoped import TenantScoped
from backend.app.models.client.user import User
from backend.app.models.client.user_role import UserRole

_SCOPED_BASES = (TenantScoped, AuditLog)


class TenantFilter:
    @staticmethod
    def register() -> None:
        if TenantFilter.is_registered():
            return
        event.listen(Session, "do_orm_execute", TenantFilter._restrict_reads)
        event.listen(Session, "before_flush", TenantFilter._stamp_writes)

    @staticmethod
    def is_registered() -> bool:
        return event.contains(Session, "do_orm_execute", TenantFilter._restrict_reads)

    @staticmethod
    def _restrict_reads(state: ORMExecuteState) -> None:
        if not state.is_select or state.is_column_load or state.is_relationship_load:
            return
        institution_id = TenantBinding.filter_value(state.session)
        if institution_id is None:
            return
        for base in _SCOPED_BASES:
            state.statement = state.statement.options(
                with_loader_criteria(
                    base,
                    lambda cls: cls.institution_id == institution_id,
                    include_aliases=True,
                )
            )
        state.statement = state.statement.options(
            with_loader_criteria(
                User,
                lambda cls: or_(
                    cls.institution_id == institution_id,
                    and_(
                        cls.role == UserRole.MANAGER,
                        cls.id.in_(
                            select(NetworkAccessGrant.user_id).where(
                                NetworkAccessGrant.institution_id == institution_id
                            )
                        ),
                    ),
                ),
                include_aliases=True,
            )
        )

    @staticmethod
    def _stamp_writes(session: Session, flush_context: object, instances: object) -> None:
        institution_id = TenantBinding.current(session)
        if institution_id is None:
            return
        for instance in session.new:
            if isinstance(instance, TenantScoped) and instance.institution_id is None:
                instance.institution_id = institution_id
