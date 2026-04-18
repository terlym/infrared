import time

import config
from ir_capture import IRCapture
from ir_send import IRSend
from mqtt_client import DeviceMqttClient
from wifi_manager import WiFiManager


wifi = WiFiManager(config.WIFI_SSID, config.WIFI_PASSWORD)
capture = IRCapture(
    config.IR_RECEIVER_PIN,
    tolerance=getattr(config, "NEC_TOLERANCE", 0.3),
    idle_us=getattr(config, "IR_CAPTURE_IDLE_US", 25000),
    max_samples=getattr(config, "IR_CAPTURE_MAX_SAMPLES", 200),
)
sender = IRSend(
    config.IR_SENDER_PIN,
    carrier_khz=getattr(config, "DEFAULT_CARRIER_KHZ", 38),
    duty=getattr(config, "IR_PWM_DUTY", 341),
    active_level=getattr(config, "IR_SENDER_ACTIVE_LEVEL", 1),
)
mqtt_client = None
last_status_sent = 0


def publish_status():
    mqtt_client.publish_status(
        {
            "status": "online",
            "firmware_version": config.FIRMWARE_VERSION,
            "ip_address": wifi.ip_address(),
            "rssi": wifi.rssi(),
        }
    )


def handle_command(payload):
    action = payload.get("action")
    if action == "learn_start":
        session_id = payload.get("session_id")
        learned = capture.capture(timeout_ms=int(payload.get("timeout_ms", 12000)))
        if learned:
            mqtt_client.publish_event(
                {
                    "event": "learned",
                    "session_id": session_id,
                    "protocol": learned.get("protocol", getattr(config, "DEFAULT_PROTOCOL", "nec")),
                    "carrier_khz": learned.get("carrier_khz", getattr(config, "DEFAULT_CARRIER_KHZ", 38)),
                    "nec_address": learned.get("nec_address"),
                    "nec_command": learned.get("nec_command"),
                    "pulses": learned.get("pulses") if getattr(config, "IR_SUPPORT_RAW_FALLBACK", True) else None,
                    "rssi": wifi.rssi(),
                    "firmware_version": config.FIRMWARE_VERSION,
                    "ip_address": wifi.ip_address(),
                }
            )
        else:
            mqtt_client.publish_event(
                {
                    "event": "error",
                    "session_id": session_id,
                    "reason": "timeout",
                    "rssi": wifi.rssi(),
                    "firmware_version": config.FIRMWARE_VERSION,
                    "ip_address": wifi.ip_address(),
                }
            )
    elif action == "send":
        ok = sender.send(
            protocol=payload.get("protocol", getattr(config, "DEFAULT_PROTOCOL", "nec")),
            raw_pulses=payload.get("raw_pulses", []),
            address=payload.get("address"),
            command=payload.get("command"),
            carrier_khz=int(payload.get("carrier_khz", getattr(config, "DEFAULT_CARRIER_KHZ", 38))),
            repeat=int(payload.get("repeat", 1)),
        )
        mqtt_client.publish_event(
            {
                "event": "send_done",
                "command_id": payload.get("command_id"),
                "status": "success" if ok else "failed",
                "rssi": wifi.rssi(),
                "firmware_version": config.FIRMWARE_VERSION,
                "ip_address": wifi.ip_address(),
            }
        )


def setup():
    global mqtt_client, last_status_sent
    if not wifi.connect():
        raise RuntimeError("Wi-Fi connect failed")
    mqtt_client = DeviceMqttClient(config, handle_command)
    mqtt_client.connect()
    publish_status()
    last_status_sent = time.ticks_ms()


def loop():
    global last_status_sent
    while True:
        if wifi.ensure():
            try:
                mqtt_client.check()
            except Exception:
                time.sleep_ms(1000)
            if time.ticks_diff(time.ticks_ms(), last_status_sent) > config.STATUS_INTERVAL_MS:
                publish_status()
                last_status_sent = time.ticks_ms()
        else:
            time.sleep_ms(1000)


setup()
loop()
