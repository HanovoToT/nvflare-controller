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
NVFlare Controller - FastAPI application entry point.
"""

from __future__ import annotations

import asyncio
import logging
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.responses import JSONResponse, Response

from .config import get_config
from .events import get_sse_manager
from .middleware import ErrorHandlingMiddleware, RequestLoggingMiddleware
from .process_manager import get_process_manager
from .routes import dashboard_router, jobs_router, poc_router, settings_router

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app() -> FastAPI:
    app = FastAPI(
        title="NVFlare Controller",
        version="2.0.0",
        description="Independent control panel for NVFlare Dashboard, POC, Server, and Client management",
    )

    # Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(ErrorHandlingMiddleware)
    app.add_middleware(RequestLoggingMiddleware)

    # API routers (prefix /api/v1)
    api_prefix = "/api/v1"
    app.include_router(dashboard_router, prefix=api_prefix)
    app.include_router(poc_router, prefix=api_prefix)
    app.include_router(jobs_router, prefix=api_prefix)
    app.include_router(settings_router, prefix=api_prefix)

    # Status endpoint
    @app.get(api_prefix + "/status")
    def status():
        pm = get_process_manager()
        config = get_config()
        return {
            "status": "ok",
            "controller": {"port": os.environ.get("NVFLARE_CONTROLLER_PORT", "8080")},
            "dashboard": pm.get_dashboard_status(),
            "poc": pm.get_poc_status(),
            "config": {
                "dashboard_port": config.get("dashboard_port"),
                "poc_workspace": config.get("poc_workspace"),
            },
        }

    # SSE endpoint
    @app.get(api_prefix + "/events")
    async def sse_events(request: Request):
        client_id = str(uuid.uuid4())
        sse = get_sse_manager()
        queue = await sse.subscribe(client_id)

        async def event_generator():
            try:
                # Send initial state
                pm = get_process_manager()
                yield _format_sse("dashboard_status", pm.get_dashboard_status())
                yield _format_sse("poc_status", pm.get_poc_status())
                yield _format_sse("heartbeat", {"client_id": client_id})

                # Heartbeat every 15s
                heartbeat_task = asyncio.create_task(_heartbeat_loop(queue, client_id))

                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        msg = await asyncio.wait_for(queue.get(), timeout=30)
                        yield _format_sse(msg["event"], msg["data"])
                    except asyncio.TimeoutError:
                        yield _format_sse("heartbeat", {"client_id": client_id})
            except asyncio.CancelledError:
                pass
            finally:
                heartbeat_task.cancel()
                try:
                    await heartbeat_task
                except asyncio.CancelledError:
                    pass
                await sse.unsubscribe(client_id)

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # Register SSE publish on process state changes
    pm = get_process_manager()

    def on_state_change(event_type: str, data: dict):
        sse = get_sse_manager()
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.create_task(sse.publish(event_type, data))
        except RuntimeError:
            pass

    pm.on_state_change(on_state_change)

    # Static files (SPA fallback)
    if STATIC_DIR.exists() and any(STATIC_DIR.iterdir()):
        @app.get("/")
        async def serve_spa():
            index = STATIC_DIR / "index.html"
            if index.exists():
                return Response(content=index.read_bytes(), media_type="text/html")
            return JSONResponse({"status": "ok", "message": "NVFlare Controller API"}, status_code=200)

        # Mount static assets but NOT the root (handled above)
        for sub in ["assets", "favicon.ico"]:
            sub_path = STATIC_DIR / sub
            if sub_path.exists():
                app.mount("/assets", StaticFiles(directory=str(STATIC_DIR / "assets")), name="assets")
                break

        @app.get("/{filename:path}")
        async def serve_static(filename: str):
            file_path = STATIC_DIR / filename
            if file_path.is_file():
                return Response(content=file_path.read_bytes(), media_type=_media_type(filename))
            # SPA fallback
            index = STATIC_DIR / "index.html"
            return Response(content=index.read_bytes(), media_type="text/html")

    return app


def _format_sse(event_type: str, data) -> str:
    import json
    payload = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    return f"event: {event_type}\ndata: {payload}\n\n"


async def _heartbeat_loop(queue: asyncio.Queue, client_id: str):
    import json
    while True:
        await asyncio.sleep(15)
        try:
            queue.put_nowait({"event": "heartbeat", "data": json.dumps({"client_id": client_id})})
        except asyncio.QueueFull:
            break


def _media_type(filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return {
        "html": "text/html",
        "css": "text/css",
        "js": "application/javascript",
        "json": "application/json",
        "png": "image/png",
        "svg": "image/svg+xml",
        "ico": "image/x-icon",
        "woff2": "font/woff2",
    }.get(ext, "application/octet-stream")


def main():
    """Entry point."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    port = int(os.environ.get("NVFLARE_CONTROLLER_PORT", "8080"))
    config = get_config()
    dashboard_port = config.get("dashboard_port", 8443)

    import uvicorn
    logger.info("NVFlare Controller starting on port %d", port)
    logger.info("Dashboard URL: http://localhost:%d", dashboard_port)
    logger.info("API docs: http://localhost:%d/docs", port)

    uvicorn.run(
        "nvflare_controller.app:create_app",
        host="0.0.0.0",
        port=port,
        factory=True,
        log_level="info",
        log_config=None,
    )


if __name__ == "__main__":
    main()
