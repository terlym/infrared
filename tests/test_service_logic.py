import sqlite3

from server.app.database import init_db
from server.app.schemas import SaveCommandRequest
from server.app.services import IRControlService


def build_service():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_db(conn)
    return IRControlService(conn)


def test_capture_to_command_flow():
    service = build_service()
    service.upsert_device("dev-1")
    session = service.create_learn_session("dev-1", 12000)
    envelope = type(
        "Envelope",
        (),
        {
            "session_id": session.session_id,
            "protocol": "nec",
            "pulses": [9000, 4500, 560, 560, 560, 1690],
            "carrier_khz": 38,
            "nec_address": 0x20,
            "nec_command": 0x10,
        },
    )()
    service.save_learned_signal(envelope)
    command = service.save_command(
        SaveCommandRequest(session_id=session.session_id, device_type="tv", name="电源", slot_key="power", repeat_count=1)
    )
    device_id, payload = service.build_send_payload(command.id)
    assert device_id == "dev-1"
    assert payload["command_id"] == command.id
    assert payload["protocol"] == "nec"
    assert payload["address"] == 0x20
    assert payload["command"] == 0x10
