from pydantic import BaseModel

from backend.app.schema.routes.link_status import LinkStatus


class LinkStatusResponse(BaseModel):
    status: LinkStatus
