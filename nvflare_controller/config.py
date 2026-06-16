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

"""
Configuration management for NVFlare Controller.
Thread-safe, file-backed JSON configuration.
"""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Any

from .models import SettingsModel

logger = logging.getLogger(__name__)

DEFAULT_CONFIG = {
    "dashboard_port": 8443,
    "credential": "admin@example.com:123456:org",
    "nvflare_path": "",
    "python_exe": "/usr/bin/python3",
    "poc_workspace": "/tmp/nvflare/poc",
    "job_storage_dir": "/tmp/nvflare/jobs-storage",
}


class Config:
    """Thread-safe configuration backed by a JSON file."""

    def __init__(self):
        self._lock = threading.Lock()
        self._config_path = Path.home() / ".nvflare-controller" / "config.json"
        self.config: dict[str, Any] = DEFAULT_CONFIG.copy()
        self._load()

    # ── file I/O ──────────────────────────────────────────────────

    def _load(self):
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        if self._config_path.exists():
            try:
                with open(self._config_path, "r") as f:
                    loaded = json.load(f)
                    self.config.update(loaded)
            except Exception:
                logger.exception("Failed to load config, using defaults")

    def _save(self):
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self._config_path.with_suffix(".tmp")
        try:
            with open(tmp_path, "w") as f:
                json.dump(self.config, f, indent=2)
            tmp_path.replace(self._config_path)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

    # ── public API ────────────────────────────────────────────────

    def get(self, key: str, default=None) -> Any:
        return self.config.get(key, default)

    def set(self, key: str, value: Any):
        with self._lock:
            self.config[key] = value
            self._save()

    def get_all(self) -> dict[str, Any]:
        with self._lock:
            return self.config.copy()

    def update(self, config_dict: dict[str, Any]):
        with self._lock:
            self.config.update(config_dict)
            self._save()

    def validate(self) -> SettingsModel:
        with self._lock:
            data = self.config.copy()
        return SettingsModel(**data)


# Module-level singleton (backward-compatible)
_config: Config | None = None
_config_lock = threading.Lock()


def get_config() -> Config:
    global _config
    if _config is None:
        with _config_lock:
            if _config is None:
                _config = Config()
    return _config
