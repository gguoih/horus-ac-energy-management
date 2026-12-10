from dataclasses import dataclass


@dataclass
class FixedSpeedAC:
    cooling_capacity_w: float
    input_power_w: float
    is_on: bool = False

    def deliver(self, indoor_c: float, setpoint_c: float, deadband_c: float):
        if indoor_c >= setpoint_c + deadband_c / 2:
            self.is_on = True
        elif indoor_c <= setpoint_c - deadband_c / 2:
            self.is_on = False
        return (
            self.cooling_capacity_w if self.is_on else 0.0,
            self.input_power_w if self.is_on else 0.0,
        )


@dataclass
class InverterAC:
    max_cooling_capacity_w: float
    max_input_power_w: float
    min_fraction: float = 0.22

    def deliver(self, indoor_c: float, setpoint_c: float, deadband_c: float):
        error = indoor_c - setpoint_c
        if error <= 0:
            fraction = 0.0
        else:
            # Simplified proportional modulation; not a compressor drive model.
            fraction = min(1.0, max(self.min_fraction, error / 4.0))
        return self.max_cooling_capacity_w * fraction, self.max_input_power_w * (
            fraction**1.08
        )
