"""NVFlare Controller routes."""

from .dashboard import dashboard_router
from .jobs import jobs_router
from .poc import poc_router
from .settings import settings_router

__all__ = ["dashboard_router", "jobs_router", "poc_router", "settings_router"]
