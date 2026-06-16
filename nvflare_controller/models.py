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

"""Pydantic models for NVFlare Controller API."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


# ── Generic response ──────────────────────────────────────────────

class ProcessResult(BaseModel):
    status: str  # "ok" | "error"
    message: str
    pid: Optional[int] = None
    started: Optional[list[str]] = None


class StatusResponse(BaseModel):
    status: str = "ok"


# ── Dashboard ─────────────────────────────────────────────────────

class DashboardInfo(BaseModel):
    running: bool
    pid: Optional[int] = None


# ── POC / Server / Client ─────────────────────────────────────────

class ClientInfo(BaseModel):
    name: str
    running: bool
    pid: Optional[int] = None
    created: str = ""


class ServerInfo(BaseModel):
    running: bool
    pid: Optional[int] = None


class POCStatus(BaseModel):
    server: ServerInfo
    clients: list[ClientInfo]


class ControllerStatus(BaseModel):
    status: str  # "ok"
    controller: dict
    dashboard: DashboardInfo
    poc: POCStatus
    config: dict


# ── Request bodies ────────────────────────────────────────────────

class PreparePOCRequest(BaseModel):
    num_clients: int = Field(default=2, ge=1, le=100)


class AddClientRequest(BaseModel):
    name: str = Field(..., min_length=1)
    org: str = Field(default="nvidia")


class StartClientsByCountRequest(BaseModel):
    count: int = Field(default=2, ge=1, le=100)


class BatchDeleteRequest(BaseModel):
    job_ids: list[str]


# ── Jobs ──────────────────────────────────────────────────────────

class JobInfo(BaseModel):
    job_id: str
    name: str = "Unknown"
    status: str = "UNKNOWN"
    submit_time: str = ""


class JobListResponse(BaseModel):
    status: str = "ok"
    jobs: list[JobInfo]


class JobLogResponse(BaseModel):
    status: str = "ok"
    log: str = ""


class JobResultResponse(BaseModel):
    status: str
    file_path: Optional[str] = None
    message: Optional[str] = None


# ── Settings ──────────────────────────────────────────────────────

class SettingsModel(BaseModel):
    dashboard_port: int = Field(default=8443, ge=1, le=65535)
    credential: str = Field(default="admin@example.com:123456:org")
    nvflare_path: str = ""
    python_exe: str = "/usr/bin/python3"
    poc_workspace: str = "/tmp/nvflare/poc"
    job_storage_dir: str = "/tmp/nvflare/jobs-storage"


class SettingsResponse(BaseModel):
    status: str = "ok"
    settings: SettingsModel
