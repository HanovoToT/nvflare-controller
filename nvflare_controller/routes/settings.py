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

"""Settings management routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..config import get_config
from ..models import SettingsModel, SettingsResponse

settings_router = APIRouter(tags=["Settings"])


@settings_router.get("/settings", response_model=SettingsResponse)
def get_settings():
    config = get_config()
    return {"status": "ok", "settings": config.validate().model_dump()}


@settings_router.post("/settings")
def save_settings(body: SettingsModel):
    config = get_config()
    config.update(body.model_dump())
    return {"status": "ok", "message": "Settings saved. Restart Dashboard to apply new credential."}
