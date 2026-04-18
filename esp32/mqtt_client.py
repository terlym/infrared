import json

from umqtt.simple import MQTTClient


class DeviceMqttClient:
    def __init__(self, config, on_command):
        self.config = config
        self.on_command = on_command
        self.client = MQTTClient(
            client_id=config.MQTT_CLIENT_ID,
            server=config.MQTT_HOST,
            port=config.MQTT_PORT,
            user=config.MQTT_USERNAME or None,
            password=config.MQTT_PASSWORD or None,
            keepalive=config.MQTT_KEEPALIVE,
        )
        self.client.set_callback(self._handle_message)

    def connect(self):
        self.client.connect()
        self.client.subscribe(self._cmd_topic())

    def check(self):
        self.client.check_msg()

    def publish_status(self, payload):
        self.client.publish(self._status_topic(), json.dumps(payload))

    def publish_event(self, payload):
        self.client.publish(self._event_topic(), json.dumps(payload))

    def _cmd_topic(self):
        return "{}/{}/cmd".format(self.config.MQTT_TOPIC_PREFIX, self.config.DEVICE_ID)

    def _status_topic(self):
        return "{}/{}/status".format(self.config.MQTT_TOPIC_PREFIX, self.config.DEVICE_ID)

    def _event_topic(self):
        return "{}/{}/event".format(self.config.MQTT_TOPIC_PREFIX, self.config.DEVICE_ID)

    def _handle_message(self, topic, message):
        try:
            self.on_command(json.loads(message.decode()))
        except Exception:
            pass
