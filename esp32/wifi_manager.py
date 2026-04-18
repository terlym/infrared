import network
import time


class WiFiManager:
    def __init__(self, ssid, password):
        self.ssid = ssid
        self.password = password
        self.wlan = network.WLAN(network.STA_IF)
        self.wlan.active(True)

    def connect(self, timeout_ms=15000):
        if self.wlan.isconnected():
            return True
        self.wlan.connect(self.ssid, self.password)
        started = time.ticks_ms()
        while not self.wlan.isconnected():
            if time.ticks_diff(time.ticks_ms(), started) > timeout_ms:
                return False
            time.sleep_ms(250)
        return True

    def ensure(self):
        return self.wlan.isconnected() or self.connect()

    def ip_address(self):
        return self.wlan.ifconfig()[0] if self.wlan.isconnected() else ""

    def rssi(self):
        try:
            return self.wlan.status("rssi")
        except Exception:
            return None
