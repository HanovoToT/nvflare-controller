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

"""SSE (Server-Sent Events) manager using asyncio queues."""

from __future__ import annotations

import asyncio
import json
import logging

logger = logging.getLogger(__name__)

MAX_QUEUE_SIZE = 64


class SSEManager:
    """Publish/subscribe event bus for SSE clients."""

    def __init__(self):
        self._queues: dict[str, asyncio.Queue] = {}
        self._lock = asyncio.Lock()

    async def subscribe(self, client_id: str) -> asyncio.Queue:
        async with self._lock:
            q: asyncio.Queue = asyncio.Queue(maxsize=MAX_QUEUE_SIZE)
            self._queues[client_id] = q
            logger.debug("SSE client subscribed: %s (total=%d)", client_id, len(self._queues))
            return q

    async def unsubscribe(self, client_id: str):
        async with self._lock:
            self._queues.pop(client_id, None)
            logger.debug("SSE client unsubscribed: %s (total=%d)", client_id, len(self._queues))

    async def publish(self, event_type: str, data: dict):
        """Push event to all subscribed queues (non-blocking)."""
        payload = json.dumps(data)
        async with self._lock:
            queues = list(self._queues.items())

        dead_clients = []
        for client_id, q in queues:
            try:
                q.put_nowait({"event": event_type, "data": payload})
            except asyncio.QueueFull:
                dead_clients.append(client_id)

        if dead_clients:
            async with self._lock:
                for cid in dead_clients:
                    self._queues.pop(cid, None)

    @property
    def client_count(self) -> int:
        return len(self._queues)


# Module-level singleton
_sse_manager: SSEManager | None = None


def get_sse_manager() -> SSEManager:
    global _sse_manager
    if _sse_manager is None:
        _sse_manager = SSEManager()
    return _sse_manager
