from __future__ import annotations

import json
import logging
from dataclasses import dataclass

import paho.mqtt.client as mqtt

from .config import Settings
from .schemas import EventEnvelope
from .services import IRControlService


logger = logging.getLogger(__name__)


@dataclass(slots=True)
class MqttBridge:
    settings: Settings
    service: IRControlService

    def __post_init__(self) -> None:
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=self.settings.mqtt_client_id)
        if self.settings.mqtt_username:
            self.client.username_pw_set(self.settings.mqtt_username, self.settings.mqtt_password)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        self.connected = False

    def start(self) -> None:
        try:
            self.client.connect(self.settings.mqtt_host, self.settings.mqtt_port, self.settings.mqtt_keepalive)
            self.client.loop_start()
        except Exception as exc:
            logger.warning("MQTT connect failed: %s", exc)

    def stop(self) -> None:
        try:
            self.client.loop_stop()
            self.client.disconnect()
        except Exception:
            logger.exception("MQTT stop failed")

    def on_connect(self, client: mqtt.Client, userdata, flags, reason_code, properties) -> None:
        self.connected = True
        prefix = self.settings.mqtt_topic_prefix
        client.subscribe(f"{prefix}/+/event")
        client.subscribe(f"{prefix}/+/status")

    def on_disconnect(self, client: mqtt.Client, userdata, flags, reason_code, properties) -> None:
        self.connected = False
        logger.warning("MQTT disconnected: %s", reason_code)

    def on_message(self, client: mqtt.Client, userdata, msg: mqtt.MQTTMessage) -> None:
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
        except json.JSONDecodeError:
            logger.warning("Invalid MQTT payload on %s", msg.topic)
            return

        parts = msg.topic.split("/")
        if len(parts) < 4:
            return
        device_id = parts[-2]
        channel = parts[-1]

        if channel == "status":
            self.service.upsert_device(
                device_id,
                status=payload.get("status", "online"),
                firmware_version=payload.get("firmware_version", ""),
                ip_address=payload.get("ip_address", ""),
                rssi=payload.get("rssi"),
            )
            return

        event = EventEnvelope(**payload)
        self.service.upsert_device(
            device_id,
            status="online",
            firmware_version=event.firmware_version or "",
            ip_address=event.ip_address or "",
            rssi=event.rssi,
        )
        if event.event == "learned":
            self.service.save_learned_signal(event)
        elif event.event == "send_done":
            self.service.log(
                device_id=device_id,
                command_id=event.command_id,
                action="send",
                status=event.status or "success",
                source="esp",
                details="send_done",
            )
        elif event.event == "error":
            if event.session_id:
                target_status = "timeout" if event.reason == "timeout" else "invalid_signal"
                self.service.update_learn_status(event.session_id, target_status, event.reason or "")
            self.service.log(
                device_id=device_id,
                command_id=event.command_id,
                action="error",
                status="failed",
                source="esp",
                details=event.reason or "unknown_error",
            )
        elif event.event == "heartbeat":
            self.service.log(device_id=device_id, command_id=None, action="heartbeat", status="ok", source="esp", details="heartbeat")

    def publish_learn_start(self, device_id: str, session_id: str, timeout_ms: int) -> None:
        self._publish_command(device_id, {"action": "learn_start", "session_id": session_id, "timeout_ms": timeout_ms})
        self.service.update_learn_status(session_id, "waiting_device")

    def publish_send(self, device_id: str, payload: dict) -> None:
        self._publish_command(device_id, payload)

    def _publish_command(self, device_id: str, payload: dict) -> None:
        topic = f"{self.settings.mqtt_topic_prefix}/{device_id}/cmd"
        self.client.publish(topic, json.dumps(payload, separators=(",", ":")), qos=1)
