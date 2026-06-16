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

"""POC/Server/Client management routes."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, HTTPException

from ..events import get_sse_manager
from ..models import AddClientRequest, PreparePOCRequest, ProcessResult, StartClientsByCountRequest
from ..process_manager import get_process_manager

poc_router = APIRouter(tags=["POC"])


def _emit_poc_status():
    pm = get_process_manager()
    status = pm.get_poc_status()
    sse = get_sse_manager()
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(sse.publish("poc_status", status))
    except RuntimeError:
        pass


# ── POC ──────────────────────────────────────────────────────────

@poc_router.post("/poc/prepare", response_model=ProcessResult)
def prepare_poc(body: PreparePOCRequest):
    pm = get_process_manager()
    result = pm.prepare_poc(body.num_clients)
    if result.get("status") == "ok":
        pm.start_poc()
    _emit_poc_status()
    return result


@poc_router.post("/poc/start", response_model=ProcessResult)
def start_poc():
    pm = get_process_manager()
    result = pm.start_poc()
    _emit_poc_status()
    return result


@poc_router.post("/poc/stop", response_model=ProcessResult)
def stop_poc():
    pm = get_process_manager()
    result = pm.stop_poc()
    _emit_poc_status()
    return result


@poc_router.get("/poc/status")
def get_poc_status():
    pm = get_process_manager()
    status = pm.get_poc_status()
    return {"status": "ok", "poc_status": status}


# ── Server ───────────────────────────────────────────────────────

@poc_router.post("/poc/server/start", response_model=ProcessResult)
def start_server():
    pm = get_process_manager()
    result = pm.start_server()
    _emit_poc_status()
    return result


@poc_router.post("/poc/server/stop", response_model=ProcessResult)
def stop_server():
    pm = get_process_manager()
    result = pm.stop_server()
    _emit_poc_status()
    return result


# ── Clients ──────────────────────────────────────────────────────

@poc_router.post("/poc/clients", response_model=ProcessResult)
def add_client(body: AddClientRequest):
    pm = get_process_manager()
    result = pm.add_client(body.name, body.org)
    return result


@poc_router.post("/poc/clients/{name}/start", response_model=ProcessResult)
def start_client(name: str):
    pm = get_process_manager()
    result = pm.start_client(name)
    _emit_poc_status()
    return result


@poc_router.post("/poc/clients/{name}/stop", response_model=ProcessResult)
def stop_client(name: str):
    pm = get_process_manager()
    result = pm.stop_client(name)
    _emit_poc_status()
    return result


@poc_router.post("/poc/clients/start-n", response_model=ProcessResult)
def start_clients_by_count(body: StartClientsByCountRequest):
    pm = get_process_manager()
    result = pm.start_clients_by_count(body.count)
    _emit_poc_status()
    return result


@poc_router.post("/poc/clients/stop-all", response_model=ProcessResult)
def stop_all_clients():
    pm = get_process_manager()
    result = pm.stop_all_clients()
    _emit_poc_status()
    return result
