from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException

from app.core.di import ServiceContainer
from app.database.repositories import NoteRepository
from app.services.system_service import SystemService


def create_api(container: ServiceContainer) -> FastAPI:
    """Create the local FastAPI backend for automation and integrations."""

    api = FastAPI(title="FTHP AI Desktop API", version="0.1.0")

    def system_service() -> SystemService:
        return container.resolve(SystemService)

    def note_repository() -> NoteRepository:
        return container.resolve(NoteRepository)

    @api.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @api.get("/system/snapshot")
    async def snapshot(service: SystemService = Depends(system_service)) -> dict[str, object]:
        return service.snapshot().model_dump()

    @api.get("/system/processes")
    async def processes(service: SystemService = Depends(system_service)) -> list[dict[str, object]]:
        return [process.model_dump() for process in service.processes(limit=300)]

    @api.post("/system/processes/{pid}/kill")
    async def kill_process(pid: int, service: SystemService = Depends(system_service)) -> dict[str, object]:
        if not service.kill_process(pid):
            raise HTTPException(status_code=404, detail="Process not found or access denied")
        return {"killed": True, "pid": pid}

    @api.get("/notes")
    async def notes(repo: NoteRepository = Depends(note_repository)) -> list[dict[str, object]]:
        return [note.to_dict() for note in repo.list_notes()]

    return api
