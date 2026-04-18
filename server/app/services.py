from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from sqlite3 import Connection

from .schemas import CommandView, DeviceView, EventEnvelope, ExecutionLogView, LearnSessionView, SaveCommandRequest


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class IRControlService:
    def __init__(self, conn: Connection) -> None:
        self.conn = conn

    def seed_whitelist(self, allowed_ips: set[str], access_token: str) -> None:
        row = self.conn.execute("SELECT COUNT(1) AS count FROM client_whitelist").fetchone()
        if row["count"]:
            return
        now = utc_now()
        for ip in sorted(allowed_ips):
            self.conn.execute(
                "INSERT INTO client_whitelist(label, ip_address, token, created_at) VALUES (?, ?, '', ?)",
                (f"seed-{ip}", ip, now),
            )
        if access_token:
            self.conn.execute(
                "INSERT INTO client_whitelist(label, ip_address, token, created_at) VALUES (?, '', ?, ?)",
                ("seed-token", access_token, now),
            )
        self.conn.commit()

    def upsert_device(
        self,
        device_id: str,
        *,
        name: str | None = None,
        status: str = "online",
        firmware_version: str = "",
        ip_address: str = "",
        rssi: int | None = None,
    ) -> None:
        now = utc_now()
        existing = self.conn.execute("SELECT name FROM esp_devices WHERE device_id = ?", (device_id,)).fetchone()
        label = name or (existing["name"] if existing else f"ESP-{device_id}")
        self.conn.execute(
            """
            INSERT INTO esp_devices(device_id, name, firmware_version, ip_address, status, last_seen, last_rssi)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(device_id) DO UPDATE SET
                name = excluded.name,
                firmware_version = CASE WHEN excluded.firmware_version = '' THEN esp_devices.firmware_version ELSE excluded.firmware_version END,
                ip_address = CASE WHEN excluded.ip_address = '' THEN esp_devices.ip_address ELSE excluded.ip_address END,
                status = excluded.status,
                last_seen = excluded.last_seen,
                last_rssi = COALESCE(excluded.last_rssi, esp_devices.last_rssi)
            """,
            (device_id, label, firmware_version, ip_address, status, now, rssi),
        )
        self.conn.commit()

    def list_devices(self) -> list[DeviceView]:
        rows = self.conn.execute(
            """
            SELECT device_id, name, status, firmware_version, ip_address, last_seen, last_rssi
            FROM esp_devices
            ORDER BY name
            """
        ).fetchall()
        return [DeviceView(**dict(row)) for row in rows]

    def create_learn_session(self, device_id: str, timeout_ms: int) -> LearnSessionView:
        device = self.conn.execute("SELECT device_id, status FROM esp_devices WHERE device_id = ?", (device_id,)).fetchone()
        if not device:
            raise ValueError("device_not_found")
        if device["status"] != "online":
            raise ValueError("device_offline")

        session_id = str(uuid.uuid4())
        now = utc_now()
        self.conn.execute(
            """
            INSERT INTO ir_captures(
                session_id, device_id, status, protocol, carrier_khz, nec_address, nec_command, pulses_json, sample_count,
                summary, failure_reason, created_at, updated_at
            ) VALUES (?, ?, 'created', 'raw', 38, NULL, NULL, NULL, 0, '', '', ?, ?)
            """,
            (session_id, device_id, now, now),
        )
        self.log(device_id=device_id, command_id=None, action="learn_start", status="queued", source="web", details=f"timeout_ms={timeout_ms}")
        self.conn.commit()
        return self.get_learn_session(session_id)

    def update_learn_status(self, session_id: str, status: str, failure_reason: str = "") -> None:
        self.conn.execute(
            "UPDATE ir_captures SET status = ?, failure_reason = ?, updated_at = ? WHERE session_id = ?",
            (status, failure_reason, utc_now(), session_id),
        )
        self.conn.commit()

    def save_learned_signal(self, envelope: EventEnvelope) -> None:
        if not envelope.session_id:
            return
        pulses = envelope.pulses or []
        summary = self._build_summary(
            protocol=envelope.protocol,
            pulses=pulses,
            carrier_khz=envelope.carrier_khz,
            nec_address=envelope.nec_address,
            nec_command=envelope.nec_command,
        )
        self.conn.execute(
            """
            UPDATE ir_captures
            SET status = 'captured',
                protocol = ?,
                carrier_khz = ?,
                nec_address = ?,
                nec_command = ?,
                pulses_json = ?,
                sample_count = ?,
                summary = ?,
                failure_reason = '',
                updated_at = ?
            WHERE session_id = ?
            """,
            (
                envelope.protocol,
                envelope.carrier_khz,
                envelope.nec_address,
                envelope.nec_command,
                json.dumps(pulses, separators=(",", ":")) if pulses else None,
                len(pulses),
                summary,
                utc_now(),
                envelope.session_id,
            ),
        )
        row = self.conn.execute("SELECT device_id FROM ir_captures WHERE session_id = ?", (envelope.session_id,)).fetchone()
        if row:
            self.log(device_id=row["device_id"], command_id=None, action="learned", status="success", source="esp", details=summary)
        self.conn.commit()

    def get_learn_session(self, session_id: str) -> LearnSessionView:
        row = self.conn.execute(
            """
            SELECT session_id, device_id, status, carrier_khz, sample_count, summary,
                   protocol, nec_address, nec_command, failure_reason, pulses_json, created_at, updated_at
            FROM ir_captures
            WHERE session_id = ?
            """,
            (session_id,),
        ).fetchone()
        if not row:
            raise ValueError("session_not_found")
        data = dict(row)
        data["pulses"] = json.loads(data.pop("pulses_json")) if data["pulses_json"] else None
        return LearnSessionView(**data)

    def save_command(self, payload: SaveCommandRequest) -> CommandView:
        session = self.get_learn_session(payload.session_id)
        if session.status != "captured":
            raise ValueError("session_not_captured")
        capture = self.conn.execute(
            "SELECT id, device_id FROM ir_captures WHERE session_id = ?",
            (payload.session_id,),
        ).fetchone()
        cur = self.conn.execute(
            """
            INSERT INTO commands(capture_id, device_type, name, slot_key, protocol, nec_address, nec_command, repeat_count, created_at)
            SELECT id, ?, ?, ?, protocol, nec_address, nec_command, ?, ?
            FROM ir_captures
            WHERE session_id = ?
            """,
            (payload.device_type, payload.name, payload.slot_key, payload.repeat_count, utc_now(), payload.session_id),
        )
        command_id = cur.lastrowid
        self.conn.execute(
            "UPDATE ir_captures SET status = 'named', updated_at = ? WHERE session_id = ?",
            (utc_now(), payload.session_id),
        )
        self.log(
            device_id=capture["device_id"],
            command_id=command_id,
            action="command_saved",
            status="success",
            source="web",
            details=f"{payload.device_type}:{payload.name}",
        )
        self.conn.commit()
        return self.get_command(command_id)

    def get_command(self, command_id: int) -> CommandView:
        row = self.conn.execute(
            """
            SELECT c.id, c.device_type, c.name, c.slot_key, c.protocol, c.nec_address, c.nec_command,
                   c.repeat_count, c.capture_id, c.created_at, ic.sample_count, ic.summary
            FROM commands c
            JOIN ir_captures ic ON ic.id = c.capture_id
            WHERE c.id = ?
            """,
            (command_id,),
        ).fetchone()
        if not row:
            raise ValueError("command_not_found")
        return CommandView(**dict(row))

    def list_commands(self, device_type: str | None = None) -> list[CommandView]:
        query = """
            SELECT c.id, c.device_type, c.name, c.slot_key, c.protocol, c.nec_address, c.nec_command,
                   c.repeat_count, c.capture_id, c.created_at, ic.sample_count, ic.summary
            FROM commands c
            JOIN ir_captures ic ON ic.id = c.capture_id
        """
        params: tuple[str, ...] = ()
        if device_type:
            query += " WHERE c.device_type = ?"
            params = (device_type,)
        query += " ORDER BY c.device_type, c.name"
        rows = self.conn.execute(query, params).fetchall()
        return [CommandView(**dict(row)) for row in rows]

    def build_send_payload(self, command_id: int) -> tuple[str, dict]:
        row = self.conn.execute(
            """
            SELECT c.id, c.protocol, c.nec_address, c.nec_command, c.repeat_count,
                   ic.device_id, ic.carrier_khz, ic.pulses_json
            FROM commands c
            JOIN ir_captures ic ON ic.id = c.capture_id
            WHERE c.id = ?
            """,
            (command_id,),
        ).fetchone()
        if not row:
            raise ValueError("command_not_found")
        payload = {
            "action": "send",
            "command_id": row["id"],
            "protocol": row["protocol"],
            "carrier_khz": row["carrier_khz"],
            "repeat": row["repeat_count"],
            "address": row["nec_address"],
            "command": row["nec_command"],
            "raw_pulses": json.loads(row["pulses_json"] or "[]"),
        }
        return row["device_id"], payload

    def list_logs(self, limit: int = 100) -> list[ExecutionLogView]:
        rows = self.conn.execute(
            """
            SELECT id, device_id, command_id, action, status, source, details, created_at
            FROM execution_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [ExecutionLogView(**dict(row)) for row in rows]

    def log(self, *, device_id: str, command_id: int | None, action: str, status: str, source: str, details: str) -> None:
        self.conn.execute(
            """
            INSERT INTO execution_logs(device_id, command_id, action, status, source, details, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (device_id, command_id, action, status, source, details, utc_now()),
        )
        self.conn.commit()

    def check_whitelist(self, ip_address: str, token: str | None) -> bool:
        if token:
            token_match = self.conn.execute("SELECT 1 FROM client_whitelist WHERE token = ? LIMIT 1", (token,)).fetchone()
            if token_match:
                return True
        ip_match = self.conn.execute("SELECT 1 FROM client_whitelist WHERE ip_address = ? LIMIT 1", (ip_address,)).fetchone()
        return ip_match is not None

    @staticmethod
    def _build_summary(
        protocol: str,
        pulses: list[int],
        carrier_khz: int,
        nec_address: int | None,
        nec_command: int | None,
    ) -> str:
        if protocol == "nec" and nec_address is not None and nec_command is not None:
            return f"NEC addr=0x{nec_address:02X} cmd=0x{nec_command:02X} / {carrier_khz}kHz"
        preview = ",".join(str(v) for v in pulses[:8])
        suffix = "..." if len(pulses) > 8 else ""
        return f"{carrier_khz}kHz / {len(pulses)} samples / [{preview}{suffix}]"
