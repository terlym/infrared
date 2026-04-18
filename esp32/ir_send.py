import machine
import time


class IRSend:
    def __init__(self, pin_no, carrier_khz=38, duty=341, active_level=1):
        self.pin = machine.Pin(pin_no, machine.Pin.OUT)
        self.pwm = machine.PWM(self.pin)
        self.active_level = active_level
        self.default_carrier_khz = carrier_khz
        self.default_duty = duty
        self._disable_carrier()

    def send(self, protocol="raw", raw_pulses=None, address=None, command=None, carrier_khz=None, repeat=1):
        if protocol == "nec" and address is not None and command is not None:
            pulses = self._encode_nec(int(address), int(command))
            return self._send_raw(pulses, carrier_khz or self.default_carrier_khz, repeat)
        if raw_pulses:
            return self._send_raw(raw_pulses, carrier_khz or self.default_carrier_khz, repeat)
        return False

    def _send_raw(self, pulses, carrier_khz, repeat):
        if not pulses:
            return False
        self.pwm.freq(int(carrier_khz * 1000))
        for _ in range(max(1, int(repeat))):
            mark = True
            for duration in pulses:
                if mark:
                    self._enable_carrier()
                else:
                    self._disable_carrier()
                time.sleep_us(int(duration))
                mark = not mark
            self._disable_carrier()
            time.sleep_ms(30)
        return True

    def _encode_nec(self, address, command):
        pulses = [9000, 4500]
        frame = [address & 0xFF, (~address) & 0xFF, command & 0xFF, (~command) & 0xFF]
        for byte in frame:
            for _ in range(8):
                pulses.append(560)
                pulses.append(1690 if byte & 0x01 else 560)
                byte >>= 1
        pulses.append(560)
        return pulses

    def _enable_carrier(self):
        self.pwm.duty(self.default_duty if self.active_level else 0)

    def _disable_carrier(self):
        self.pwm.duty(0 if self.active_level else self.default_duty)
