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
Process management for NVFlare Controller.
Manages Dashboard, Server, and Client subprocesses.
"""

from __future__ import annotations

import logging
import os
import signal
import subprocess
import threading
import time
from datetime import datetime
from typing import Any, Callable

from .config import get_config

logger = logging.getLogger(__name__)


class ProcessManager:
    """Thread-safe subprocess manager for NVFlare components."""

    def __init__(self):
        self._lock = threading.Lock()
        self.dashboard_process: subprocess.Popen | None = None
        self.server_process: subprocess.Popen | None = None
        self.client_processes: dict[str, subprocess.Popen] = {}
        self.poc_process: subprocess.Popen | None = None
        self._event_callbacks: list[Callable[[str, dict[str, Any]], None]] = []

    # ── event callbacks ───────────────────────────────────────────

    def on_state_change(self, callback: Callable[[str, dict[str, Any]], None]):
        """Register a callback invoked on every state change: callback(event_type, data)."""
        self._event_callbacks.append(callback)

    def _emit(self, event_type: str, data: dict[str, Any]):
        for cb in self._event_callbacks:
            try:
                cb(event_type, data)
            except Exception:
                logger.exception("Event callback failed for %s", event_type)

    # ── helpers ───────────────────────────────────────────────────

    def get_dashboard_url(self) -> str:
        port = get_config().get("dashboard_port", 8443)
        return f"http://localhost:{port}"

    def get_poc_workspace(self) -> str:
        return get_config().get("poc_workspace", "/tmp/nvflare/poc")

    def get_python_exe(self) -> str:
        return get_config().get("python_exe", "/usr/bin/python3")

    def get_nvflare_path(self) -> str:
        return get_config().get("nvflare_path", "")

    @staticmethod
    def is_process_alive(pid: int | None) -> bool:
        if pid is None:
            return False
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def _prepare_env(self) -> dict[str, str]:
        env = os.environ.copy()
        nvflare_path = self.get_nvflare_path()
        if nvflare_path:
            env["PYTHONPATH"] = nvflare_path
        return env

    # ── Dashboard ─────────────────────────────────────────────────

    def start_dashboard(self) -> dict[str, Any]:
        with self._lock:
            if self.dashboard_process and self.is_process_alive(self.dashboard_process.pid):
                return {"status": "ok", "message": "Dashboard already running"}

        config = get_config()
        port = config.get("dashboard_port", 8443)
        credential = config.get("credential", "admin@example.com:123456:org")
        python_exe = self.get_python_exe()

        # Reset DB if credential changed
        db_dir = "/var/tmp/nvflare/dashboard"
        db_sqlite = os.path.join(db_dir, "db.sqlite")
        db_init_done = os.path.join(db_dir, ".db_init_done")
        cred_file = os.path.join(db_dir, ".last_credential")

        last_credential = None
        if os.path.exists(cred_file):
            with open(cred_file, "r") as f:
                last_credential = f.read().strip()

        if last_credential and last_credential != credential:
            for p in [db_sqlite, db_init_done]:
                if os.path.exists(p):
                    os.remove(p)

        os.makedirs(db_dir, exist_ok=True)
        with open(cred_file, "w") as f:
            f.write(credential)

        cmd = [
            python_exe, "-c",
            f"from nvflare.dashboard.application import init_app; app = init_app(); app.run(host='0.0.0.0', port={port}, debug=False)",
        ]
        env = self._prepare_env()
        env["PORT"] = str(port)
        env["NVFL_CREDENTIAL"] = credential

        try:
            process = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            with self._lock:
                self.dashboard_process = process
            result = {"status": "ok", "message": f"Dashboard starting on port {port}", "pid": process.pid}
        except Exception as e:
            logger.exception("Failed to start Dashboard")
            result = {"status": "error", "message": str(e)}

        self._emit("dashboard_status", self.get_dashboard_status())
        return result

    def stop_dashboard(self) -> dict[str, Any]:
        with self._lock:
            if not self.dashboard_process:
                return {"status": "ok", "message": "Dashboard not running"}
            try:
                self.dashboard_process.terminate()
                self.dashboard_process.wait(timeout=10)
                self.dashboard_process = None
                result = {"status": "ok", "message": "Dashboard stopped"}
            except Exception as e:
                logger.exception("Failed to stop Dashboard")
                result = {"status": "error", "message": str(e)}

        self._emit("dashboard_status", self.get_dashboard_status())
        return result

    def get_dashboard_status(self) -> dict[str, Any]:
        with self._lock:
            if self.dashboard_process and self.is_process_alive(self.dashboard_process.pid):
                return {"running": True, "pid": self.dashboard_process.pid}
            return {"running": False, "pid": None}

    # ── POC ───────────────────────────────────────────────────────

    def prepare_poc(self, num_clients: int = 2) -> dict[str, Any]:
        python_exe = self.get_python_exe()
        workspace = self.get_poc_workspace()

        try:
            env = self._prepare_env()
            config_cmd = [python_exe, "-m", "nvflare.cli", "poc", "config", "-pw", workspace]
            subprocess.run(config_cmd, capture_output=True, text=True, env=env)

            cmd = [python_exe, "-m", "nvflare.cli", "poc", "prepare", "-n", str(num_clients), "--force"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120, env=env)

            if result.returncode != 0:
                return {"status": "error", "message": result.stderr}

            return {"status": "ok", "message": f"POC prepared with {num_clients} clients"}
        except subprocess.TimeoutExpired:
            return {"status": "error", "message": "POC prepare timeout"}
        except Exception as e:
            logger.exception("Failed to prepare POC")
            return {"status": "error", "message": str(e)}

    def start_poc(self) -> dict[str, Any]:
        python_exe = self.get_python_exe()
        workspace = self.get_poc_workspace()

        try:
            env = self._prepare_env()
            subprocess.run(["pkill", "-f", "fed_server.json"], capture_output=True, text=True)
            subprocess.run(["pkill", "-f", "fed_client.json"], capture_output=True, text=True)
            subprocess.run(["pkill", "-f", "server_train"], capture_output=True, text=True)
            subprocess.run(["pkill", "-f", "client_train"], capture_output=True, text=True)
            time.sleep(1)

            config_cmd = [python_exe, "-m", "nvflare.cli", "poc", "config", "-pw", workspace]
            subprocess.run(config_cmd, capture_output=True, text=True, env=env)

            cmd = [python_exe, "-m", "nvflare.cli", "poc", "start", "--no-wait"]
            self.poc_process = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

            result = {"status": "ok", "message": "POC starting"}
        except Exception as e:
            logger.exception("Failed to start POC")
            result = {"status": "error", "message": str(e)}

        self._emit("poc_status", self.get_poc_status())
        return result

    def stop_poc(self) -> dict[str, Any]:
        try:
            subprocess.run(["pkill", "-f", "fed_server.json"], capture_output=True, text=True)
            subprocess.run(["pkill", "-f", "fed_client.json"], capture_output=True, text=True)
            subprocess.run(["pkill", "-f", "server_train"], capture_output=True, text=True)
            subprocess.run(["pkill", "-f", "client_train"], capture_output=True, text=True)
            time.sleep(1)
            result = {"status": "ok", "message": "POC stopping"}
        except Exception as e:
            result = {"status": "error", "message": str(e)}

        self._emit("poc_status", self.get_poc_status())
        return result

    def get_poc_status(self) -> dict[str, Any]:
        workspace = self.get_poc_workspace()
        prod_dir = os.path.join(workspace, "example_project", "prod_00")

        server_info: dict[str, Any] = {"running": False, "pid": None}
        clients: list[dict[str, Any]] = []

        if not os.path.exists(prod_dir):
            return {"server": server_info, "clients": clients}

        server_dir = os.path.join(prod_dir, "server")
        if os.path.exists(server_dir):
            pid_file = os.path.join(server_dir, "pid.fl")
            if os.path.exists(pid_file):
                try:
                    with open(pid_file, "r") as f:
                        pid = int(f.read().strip())
                    if self.is_process_alive(pid):
                        server_info = {"running": True, "pid": pid}
                except Exception:
                    pass

        for item in os.listdir(prod_dir):
            item_path = os.path.join(prod_dir, item)
            if not os.path.isdir(item_path) or item == "server":
                continue
            if not os.path.exists(os.path.join(item_path, "startup", "fed_client.json")):
                continue

            mtime = os.path.getmtime(item_path)
            pid_file = os.path.join(item_path, "pid.fl")
            running = False
            pid = None
            if os.path.exists(pid_file):
                try:
                    with open(pid_file, "r") as f:
                        pid = int(f.read().strip())
                    if pid and self.is_process_alive(pid):
                        running = True
                except Exception:
                    pass

            clients.append({
                "name": item,
                "running": running,
                "pid": pid,
                "created": datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })

        clients.sort(key=lambda x: x.get("created", ""), reverse=True)
        return {"server": server_info, "clients": clients}

    # ── Server ────────────────────────────────────────────────────

    def start_server(self) -> dict[str, Any]:
        workspace = self.get_poc_workspace()
        startup_sh = os.path.join(workspace, "example_project", "prod_00", "server", "startup", "start.sh")

        if not os.path.exists(startup_sh):
            return {"status": "error", "message": "Server startup script not found"}

        try:
            env = self._prepare_env()
            process = subprocess.Popen(
                [startup_sh], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                cwd=os.path.dirname(startup_sh),
            )
            with self._lock:
                self.server_process = process
            result = {"status": "ok", "message": "Server starting", "pid": process.pid}
        except Exception as e:
            logger.exception("Failed to start Server")
            result = {"status": "error", "message": str(e)}

        self._emit("poc_status", self.get_poc_status())
        return result

    def stop_server(self) -> dict[str, Any]:
        workspace = self.get_poc_workspace()
        server_dir = os.path.join(workspace, "example_project", "prod_00", "server")

        if not os.path.exists(server_dir):
            return {"status": "error", "message": "Server directory not found"}

        pid_file = os.path.join(server_dir, "pid.fl")
        if os.path.exists(pid_file):
            try:
                with open(pid_file, "r") as f:
                    pid = int(f.read().strip())
                if pid and self.is_process_alive(pid):
                    os.kill(pid, signal.SIGTERM)
                    result = {"status": "ok", "message": "Server stopping"}
                else:
                    result = {"status": "ok", "message": "Server not running"}
            except Exception as e:
                result = {"status": "error", "message": str(e)}
        else:
            result = {"status": "ok", "message": "Server not running"}

        self._emit("poc_status", self.get_poc_status())
        return result

    # ── Clients ───────────────────────────────────────────────────

    def add_client(self, name: str, org: str = "nvidia") -> dict[str, Any]:
        python_exe = self.get_python_exe()
        workspace = self.get_poc_workspace()

        try:
            env = self._prepare_env()
            config_cmd = [python_exe, "-m", "nvflare.cli", "poc", "config", "-pw", workspace]
            subprocess.run(config_cmd, capture_output=True, text=True, env=env)

            cmd = [python_exe, "-m", "nvflare.cli", "poc", "add-site", name, "--org", org]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60, env=env)

            if result.returncode != 0:
                return {"status": "error", "message": result.stderr}

            return {"status": "ok", "message": f"Client {name} added"}
        except Exception as e:
            logger.exception("Failed to add client %s", name)
            return {"status": "error", "message": str(e)}

    def start_client(self, name: str) -> dict[str, Any]:
        workspace = self.get_poc_workspace()
        startup_sh = os.path.join(workspace, "example_project", "prod_00", name, "startup", "start.sh")

        if not os.path.exists(startup_sh):
            return {"status": "error", "message": f"Client {name} startup script not found"}

        try:
            env = self._prepare_env()
            process = subprocess.Popen(
                [startup_sh], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                cwd=os.path.dirname(startup_sh),
            )
            with self._lock:
                self.client_processes[name] = process
            result = {"status": "ok", "message": f"Client {name} starting", "pid": process.pid}
        except Exception as e:
            logger.exception("Failed to start client %s", name)
            result = {"status": "error", "message": str(e)}

        self._emit("poc_status", self.get_poc_status())
        return result

    def stop_client(self, name: str) -> dict[str, Any]:
        try:
            subprocess.run(["pkill", "-f", name], capture_output=True, text=True)
            with self._lock:
                self.client_processes.pop(name, None)
            result = {"status": "ok", "message": f"Client {name} stopping"}
        except Exception as e:
            result = {"status": "error", "message": str(e)}

        self._emit("poc_status", self.get_poc_status())
        return result

    def start_clients_by_count(self, count: int) -> dict[str, Any]:
        workspace = self.get_poc_workspace()
        prod_dir = os.path.join(workspace, "example_project", "prod_00")

        if not os.path.exists(prod_dir):
            return {"status": "error", "message": "POC not prepared"}

        client_items: list[tuple[float, str, str]] = []
        for item in os.listdir(prod_dir):
            item_path = os.path.join(prod_dir, item)
            if not os.path.isdir(item_path) or item == "server":
                continue
            if not os.path.exists(os.path.join(item_path, "startup", "fed_client.json")):
                continue
            client_items.append((os.path.getmtime(item_path), item, item_path))

        client_items.sort(key=lambda x: x[0], reverse=True)

        started: list[str] = []
        for _mtime, item, item_path in client_items:
            if len(started) >= count:
                break
            startup_sh = os.path.join(item_path, "startup", "start.sh")
            if os.path.exists(startup_sh):
                try:
                    env = self._prepare_env()
                    subprocess.Popen(
                        [startup_sh], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        text=True, cwd=os.path.dirname(startup_sh),
                    )
                    started.append(item)
                except Exception:
                    pass

        result = {"status": "ok", "message": f"Started {len(started)} clients", "started": started}
        self._emit("poc_status", self.get_poc_status())
        return result

    def stop_all_clients(self) -> dict[str, Any]:
        try:
            subprocess.run(["pkill", "-f", "fed_client.json"], capture_output=True, text=True)
            with self._lock:
                self.client_processes.clear()
            result = {"status": "ok", "message": "All clients stopping"}
        except Exception as e:
            result = {"status": "error", "message": str(e)}

        self._emit("poc_status", self.get_poc_status())
        return result

    # ── stop all ──────────────────────────────────────────────────

    def stop_all(self) -> dict[str, Any]:
        self.stop_dashboard()
        self.stop_all_clients()
        self.stop_server()
        self.stop_poc()
        return {"status": "ok", "message": "All processes stopped"}


# Module-level singleton (backward-compatible)
_pm: ProcessManager | None = None
_pm_lock = threading.Lock()


def get_process_manager() -> ProcessManager:
    global _pm
    if _pm is None:
        with _pm_lock:
            if _pm is None:
                _pm = ProcessManager()
    return _pm
