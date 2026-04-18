import machine
import time


class IRCapture:
    def __init__(self, pin_no, tolerance=0.3, idle_us=25000, max_samples=200):
        self.pin = machine.Pin(pin_no, machine.Pin.IN)
        self.tolerance = tolerance
        self.idle_us = idle_us
        self.max_samples = max_samples
        self._pulses = []
        self._last_tick = 0
        self._signal_seen = False

    def capture(self, timeout_ms=12000):
        self._pulses = []
        self._signal_seen = False
        self._last_tick = time.ticks_us()
        self.pin.irq(trigger=machine.Pin.IRQ_RISING | machine.Pin.IRQ_FALLING, handler=self._irq_handler)
        start = time.ticks_ms()
        try:
            while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
                if self._signal_seen and time.ticks_diff(time.ticks_us(), self._last_tick) > self.idle_us:
                    break
                time.sleep_ms(5)
        finally:
            self.pin.irq(handler=None)

        pulses = self._cleanup(self._pulses)
        if not pulses:
            return None

        decoded = self.decode_nec(pulses)
        result = {
            "protocol": "raw",
            "carrier_khz": 38,
            "pulses": pulses,
            "nec_address": None,
            "nec_command": None,
        }
        if decoded:
            result["protocol"] = "nec"
            result["nec_address"] = decoded["address"]
            result["nec_command"] = decoded["command"]
        return result

    def _irq_handler(self, pin):
        now = time.ticks_us()
        delta = time.ticks_diff(now, self._last_tick)
        self._last_tick = now
        if 80 <= delta <= 20000:
            if len(self._pulses) < self.max_samples:
                self._pulses.append(int(delta))
                self._signal_seen = True

    def _cleanup(self, pulses):
        cleaned = [int(pulse) for pulse in pulses if 100 <= pulse <= 20000]
        if len(cleaned) < 10:
            return None
        return cleaned[: self.max_samples]

    def decode_nec(self, pulses):
        if len(pulses) < 66:
            return None

        if not self._match(pulses[0] + pulses[1], 13500):
            return None

        value = 0
        pair_index = 2
        for bit in range(32):
            if pair_index + 1 >= len(pulses):
                return None
            mark = pulses[pair_index]
            space = pulses[pair_index + 1]
            if not self._match(mark, 560):
                return None
            period = mark + space
            if self._match(period, 1120):
                bit_value = 0
            elif self._match(period, 2250) or self._match(period, 2810):
                bit_value = 1
            else:
                return None
            value |= bit_value << bit
            pair_index += 2

        addr = value & 0xFF
        addr_inv = (value >> 8) & 0xFF
        cmd = (value >> 16) & 0xFF
        cmd_inv = (value >> 24) & 0xFF
        if ((addr + addr_inv) & 0xFF) != 0xFF:
            return None
        if ((cmd + cmd_inv) & 0xFF) != 0xFF:
            return None
        return {"address": addr, "command": cmd}

    def _match(self, actual, expected):
        low = int(expected * (1 - self.tolerance))
        high = int(expected * (1 + self.tolerance))
        return low <= actual <= high
