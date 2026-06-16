# Copyright (c) 2026, NVIDIA CORPORATION.  All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Dashboard management routes."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter

from ..events import get_sse_manager
from ..models import DashboardInfo, ProcessResult
from ..process_manager import get_process_manager

dashboard_router = APIRouter(tags=["Dashboard"])


def _emit_dashboard_status():
    """Schedule SSE publish from a sync context."""
    pm = get_process_manager()
    status = pm.get_dashboard_status()
    sse = get_sse_manager()
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(sse.publish("dashboard_status", status))
    except RuntimeError:
        pass


@dashboard_router.post("/dashboard/start", response_model=ProcessResult)
def start_dashboard():
    pm = get_process_manager()
    result = pm.start_dashboard()
    _emit_dashboard_status()
    return result


@dashboard_router.post("/dashboard/stop", response_model=ProcessResult)
def stop_dashboard():
    pm = get_process_manager()
    result = pm.stop_dashboard()
    _emit_dashboard_status()
    return result


@dashboard_router.get("/dashboard/status")
def get_dashboard_status():
    pm = get_process_manager()
    status = pm.get_dashboard_status()
    return {"status": "ok", "dashboard": DashboardInfo(**status).model_dump()}
