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

"""Job management routes."""

from __future__ import annotations

import os
import tempfile

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..api_client import get_job_client
from ..models import BatchDeleteRequest

jobs_router = APIRouter(tags=["Jobs"])


@jobs_router.get("/jobs")
def list_jobs():
    client = get_job_client()
    result = client.list_jobs()
    return result


@jobs_router.get("/jobs/{job_id}")
def get_job(job_id: str):
    return {"status": "ok", "job_id": job_id, "message": "Job details not available via CLI"}


@jobs_router.get("/jobs/{job_id}/log")
def get_job_log(job_id: str):
    client = get_job_client()
    result = client.get_job_log(job_id)
    return result


@jobs_router.get("/jobs/{job_id}/result")
def get_job_result(job_id: str):
    client = get_job_client()
    result = client.get_job_result(job_id)
    if result.get("status") == "ok" and result.get("file_path"):
        path = result["file_path"]
        return FileResponse(path, media_type="application/zip", filename=f"job_{job_id}_result.zip")
    raise HTTPException(status_code=404, detail=result.get("message", "Job result not found"))


@jobs_router.post("/jobs", status_code=201)
def submit_job(job: UploadFile = File(...)):
    if not job.filename or not job.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Job file must be .zip")

    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, job.filename)
    try:
        with open(temp_path, "wb") as f:
            f.write(job.file.read())
        client = get_job_client()
        result = client.submit_job(temp_path)
        if result.get("status") != "ok":
            raise HTTPException(status_code=400, detail=result.get("message", "Job submission failed"))
        return result
    finally:
        try:
            os.unlink(temp_path)
            os.rmdir(temp_dir)
        except Exception:
            pass


@jobs_router.post("/jobs/{job_id}/abort")
def abort_job(job_id: str):
    client = get_job_client()
    result = client.abort_job(job_id)
    return result


@jobs_router.delete("/jobs/{job_id}")
def delete_job(job_id: str):
    client = get_job_client()
    result = client.delete_job(job_id)
    return result


@jobs_router.post("/jobs/batch-delete")
def batch_delete_jobs(body: BatchDeleteRequest):
    client = get_job_client()
    results = [client.delete_job(jid) for jid in body.job_ids]
    return {"status": "ok", "results": results}
