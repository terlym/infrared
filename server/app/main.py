from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .auth import verify_request
from .config import settings
from .database import connect, init_db
from .mqtt_bridge import MqttBridge
from .schemas import ExecuteCommandRequest, LearnStartRequest, SaveCommandRequest
from .services import IRControlService


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = connect(settings.db_path)
    init_db(conn)
    service = IRControlService(conn)
    service.seed_whitelist(settings.allowed_ips, settings.access_token)
    bridge = MqttBridge(settings, service)
    bridge.start()
    app.state.service = service
    app.state.bridge = bridge
    app.state.db = conn
    try:
        yield
    finally:
        bridge.stop()
        conn.close()


app = FastAPI(title="ESP32 IR Control", version="0.1.0", lifespan=lifespan)
static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


def get_service(request: Request) -> IRControlService:
    service: IRControlService = request.app.state.service
    verify_request(request, service)
    return service


def get_bridge(request: Request) -> MqttBridge:
    return request.app.state.bridge


@app.get("/")
async def index(request: Request):
    verify_request(request, request.app.state.service)
    return FileResponse(static_dir / "index.html")


@app.get("/api/devices")
async def list_devices(service: IRControlService = Depends(get_service)):
    return service.list_devices()


@app.post("/api/learn/start")
async def start_learning(
    payload: LearnStartRequest,
    service: IRControlService = Depends(get_service),
    bridge: MqttBridge = Depends(get_bridge),
):
    try:
        session = service.create_learn_session(payload.device_id, payload.timeout_ms)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    bridge.publish_learn_start(payload.device_id, session.session_id, payload.timeout_ms)
    return {"session_id": session.session_id}


@app.get("/api/learn/{session_id}")
async def get_learning_session(session_id: str, service: IRControlService = Depends(get_service)):
    try:
        return service.get_learn_session(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/commands")
async def save_command(payload: SaveCommandRequest, service: IRControlService = Depends(get_service)):
    try:
        return service.save_command(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=409, detail="command_conflict") from exc


@app.get("/api/commands")
async def list_commands(device_type: str | None = Query(default=None), service: IRControlService = Depends(get_service)):
    return service.list_commands(device_type)


@app.post("/api/commands/{command_id}/execute")
async def execute_command(
    command_id: int,
    payload: ExecuteCommandRequest,
    service: IRControlService = Depends(get_service),
    bridge: MqttBridge = Depends(get_bridge),
):
    try:
        target_device_id, mqtt_payload = service.build_send_payload(command_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if payload.device_id != target_device_id:
        raise HTTPException(status_code=400, detail="device_id_mismatch")

    bridge.publish_send(target_device_id, mqtt_payload)
    service.log(
        device_id=target_device_id,
        command_id=command_id,
        action="send",
        status="queued",
        source=payload.source,
        details="queued_by_api",
    )
    return {"status": "queued", "device_id": target_device_id, "command_id": command_id}


@app.get("/api/logs")
async def list_logs(limit: int = Query(default=100, ge=1, le=500), service: IRControlService = Depends(get_service)):
    return service.list_logs(limit)
