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
NVFlare CLI Client for Job management.
Uses subprocess to call NVFlare CLI commands instead of REST API.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import tempfile
import threading
import time
import zipfile
from typing import Any

from .config import get_config

logger = logging.getLogger(__name__)


class NVFlareCLIJobClient:
    """Client for NVFlare Job management using CLI (thread-safe)."""

    def __init__(self):
        self._lock = threading.Lock()
        self._jobs_cache: dict[str, Any] | None = None
        self._jobs_cache_time: float = 0.0

    @property
    def config(self):
        return get_config()

    def get_python_exe(self) -> str:
        return self.config.get("python_exe", "/usr/bin/python3")

    def get_nvflare_path(self) -> str:
        return self.config.get("nvflare_path", "")

    def get_poc_workspace(self) -> str:
        return self.config.get("poc_workspace", "/tmp/nvflare/poc")

    def get_job_storage_dir(self) -> str:
        return self.config.get("job_storage_dir", "/tmp/nvflare/jobs-storage")

    def _prepare_env(self) -> dict[str, str]:
        env = os.environ.copy()
        nvflare_path = self.get_nvflare_path()
        if nvflare_path:
            env["PYTHONPATH"] = nvflare_path
        return env

    def _run_cli(self, args: list[str], timeout: int = 60) -> dict[str, Any]:
        python_exe = self.get_python_exe()
        cmd = [python_exe, "-m", "nvflare.cli"] + args

        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout, env=self._prepare_env(),
            )
            return {"returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
        except subprocess.TimeoutExpired:
            return {"returncode": -1, "stdout": "", "stderr": "Command timeout"}
        except Exception as e:
            return {"returncode": -1, "stdout": "", "stderr": str(e)}

    def submit_job(self, job_zip_path: str) -> dict[str, Any]:
        if not os.path.exists(job_zip_path):
            return {"status": "error", "message": f"Job file not found: {job_zip_path}"}

        workspace = self.get_poc_workspace()
        self._run_cli(["poc", "config", "-pw", workspace])

        job_folder = job_zip_path
        temp_dir = None
        if job_zip_path.endswith(".zip"):
            temp_dir = tempfile.mkdtemp()
            with zipfile.ZipFile(job_zip_path, "r") as zf:
                zf.extractall(temp_dir)
            folder_name = os.path.splitext(os.path.basename(job_zip_path))[0]
            candidate = os.path.join(temp_dir, folder_name)
            job_folder = candidate if os.path.exists(candidate) else temp_dir

        result = self._run_cli(["job", "submit", "-j", job_folder], timeout=120)

        if temp_dir:
            try:
                shutil.rmtree(temp_dir)
            except Exception:
                pass

        if result["returncode"] == 0:
            job_id = None
            for line in result["stdout"].split("\n"):
                if "job" in line.lower() and "submitted" in line.lower():
                    parts = line.split()
                    for i, p in enumerate(parts):
                        if p.lower() == "job" and i + 1 < len(parts):
                            job_id = parts[i + 1]
                            break
                        if "id:" in p.lower() and i + 1 < len(parts):
                            job_id = parts[i + 1]
                            break
            return {"status": "ok", "message": "Job submitted successfully", "job_id": job_id or "unknown"}
        return {"status": "error", "message": result["stderr"] or result["stdout"] or "Job submission failed"}

    def list_jobs(self) -> dict[str, Any]:
        now = time.time()
        with self._lock:
            if self._jobs_cache and self._jobs_cache_time and (now - self._jobs_cache_time) < 2:
                return self._jobs_cache

        jobs_storage = self.get_job_storage_dir()
        jobs: list[dict[str, Any]] = []

        if not os.path.exists(jobs_storage):
            cache = {"status": "ok", "jobs": []}
        else:
            try:
                with os.scandir(jobs_storage) as entries:
                    for entry in entries:
                        if not entry.is_dir():
                            continue
                        meta_file = os.path.join(entry.path, "meta")
                        try:
                            with open(meta_file, "r") as f:
                                meta = json.load(f)
                            jobs.append({
                                "job_id": meta.get("job_id", entry.name),
                                "name": meta.get("name", "Unknown"),
                                "status": meta.get("status", "UNKNOWN"),
                                "submit_time": meta.get("submit_time_iso", ""),
                            })
                        except (FileNotFoundError, json.JSONDecodeError):
                            pass
            except Exception:
                logger.exception("Failed to list jobs")

            jobs.sort(key=lambda x: x.get("submit_time", ""), reverse=True)
            cache = {"status": "ok", "jobs": jobs}

        with self._lock:
            self._jobs_cache = cache
            self._jobs_cache_time = now
        return cache

    def abort_job(self, job_id: str) -> dict[str, Any]:
        workspace = self.get_poc_workspace()
        self._run_cli(["poc", "config", "-pw", workspace])
        result = self._run_cli(["job", "abort", "--force", job_id], timeout=30)
        if result["returncode"] == 0:
            return {"status": "ok", "message": f"Job {job_id} abort signal sent"}
        return {"status": "error", "message": result["stderr"] or "Abort failed"}

    def get_job_log(self, job_id: str) -> dict[str, Any]:
        workspace = self.get_poc_workspace()
        server_log = os.path.join(workspace, "example_project", "prod_00", "server", "log.txt")
        if os.path.exists(server_log):
            try:
                with open(server_log, "r") as f:
                    return {"status": "ok", "log": f.read()}
            except Exception:
                pass

        prod_dir = os.path.join(workspace, "example_project", "prod_00")
        logs: list[str] = []
        for site in ["site-1", "site-2"]:
            site_log = os.path.join(prod_dir, site, "log.txt")
            if os.path.exists(site_log):
                try:
                    with open(site_log, "r") as f:
                        logs.append(f"=== {site.upper()} LOG ===\n{f.read()}")
                except Exception:
                    pass

        if logs:
            return {"status": "ok", "log": "\n\n".join(logs)}
        return {"status": "ok", "log": "No log available"}

    def get_job_result(self, job_id: str) -> dict[str, Any]:
        job_result_dir = os.path.join(self.get_job_storage_dir(), job_id)
        for candidate in ["workspace", "data"]:
            path = os.path.join(job_result_dir, candidate)
            if os.path.exists(path):
                return {"status": "ok", "file_path": path}
        return {"status": "error", "message": "Job result not found"}

    def delete_job(self, job_id: str) -> dict[str, Any]:
        job_dir = os.path.join(self.get_job_storage_dir(), job_id)
        if os.path.exists(job_dir):
            try:
                shutil.rmtree(job_dir)
                return {"status": "ok", "message": f"Job {job_id} deleted"}
            except Exception as e:
                return {"status": "error", "message": str(e)}
        return {"status": "ok", "message": "Job directory not found"}


# Module-level singleton
_job_client: NVFlareCLIJobClient | None = None
_job_client_lock = threading.Lock()


def get_job_client() -> NVFlareCLIJobClient:
    global _job_client
    if _job_client is None:
        with _job_client_lock:
            if _job_client is None:
                _job_client = NVFlareCLIJobClient()
    return _job_client
