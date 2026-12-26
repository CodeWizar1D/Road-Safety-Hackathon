"""USB-serial advisory warning adapter for the SafePhase ESP32 prototype."""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass
from typing import Any, Protocol

import yaml

VALID_STATES = {"LOW", "MEDIUM", "HIGH", "CLEAR"}
STATE_RANK = {"CLEAR": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3}


class SerialLike(Protocol):
    is_open: bool
    def write(self, data: bytes) -> int: ...
    def readline(self) -> bytes: ...
    def close(self) -> None: ...


class WarningAdapterError(RuntimeError):
    """Command was not acknowledged by the warning device."""


@dataclass(frozen=True)
class HardwareConfig:
    port: str = "COM5"
    baud_rate: int = 115200
    ack_timeout_s: float = 1.0
    warning_duration_ms: int = 3000
    repeat_cooldown_s: float = 2.0
    device_id: str = "esp32-warning-01"

    @classmethod
    def from_yaml(cls, path: str) -> "HardwareConfig":
        with open(path, "r", encoding="utf-8") as handle:
            raw = yaml.safe_load(handle) or {}
        settings = raw.get("hardware", {})
        result = cls(
            port=str(settings.get("serial_port", cls.port)),
            baud_rate=int(settings.get("baud_rate", cls.baud_rate)),
            ack_timeout_s=float(settings.get("ack_timeout_seconds", cls.ack_timeout_s)),
            warning_duration_ms=int(settings.get("warning_duration_ms", cls.warning_duration_ms)),
            repeat_cooldown_s=float(settings.get("repeat_cooldown_seconds", cls.repeat_cooldown_s)),
            device_id=str(settings.get("device_id", cls.device_id)),
        )
        if result.baud_rate <= 0 or result.ack_timeout_s <= 0:
            raise ValueError("baud_rate and ack_timeout_seconds must be positive")
        if not 250 <= result.warning_duration_ms <= 5000 or result.repeat_cooldown_s < 0:
            raise ValueError("warning duration must be 250-5000ms and cooldown cannot be negative")
        return result


class WarningSerialAdapter:
    """Validates, writes and acknowledges newline-delimited warning commands."""

    def __init__(self, config: HardwareConfig, serial_device: SerialLike | None = None,
                 clock=time.monotonic):
        self.config = config
        self._serial = serial_device
        self._clock = clock
        self.connected = serial_device is not None and bool(getattr(serial_device, "is_open", True))
        self.last_state = "CLEAR"
        self.last_command_at: float | None = None
        self.last_ack: dict[str, Any] | None = None

    @classmethod
    def open(cls, config: HardwareConfig) -> "WarningSerialAdapter":
        try:
            import serial
        except ImportError as exc:
            raise WarningAdapterError("pyserial is required; install requirements.txt") from exc
        try:
            device = serial.Serial(config.port, config.baud_rate, timeout=config.ack_timeout_s,
                                   write_timeout=config.ack_timeout_s)
        except Exception as exc:
            raise WarningAdapterError(f"could not open serial device {config.port}: {exc}") from exc
        return cls(config, device)

    def reconnect(self, serial_device: SerialLike) -> None:
        """Attach an explicitly reopened serial port after a disconnect/timeout."""
        if not getattr(serial_device, "is_open", True):
            raise WarningAdapterError("cannot reconnect to a closed serial device")
        self._serial = serial_device
        self.connected = True
        self.last_state = "CLEAR"
        self.last_command_at = None

    @staticmethod
    def command(state: str, event_id: str | None, duration_ms: int,
                message_id: str | None = None) -> dict[str, Any]:
        state = str(state).upper()
        if state not in VALID_STATES:
            raise ValueError("state must be LOW, MEDIUM, HIGH or CLEAR")
        if not isinstance(duration_ms, int) or isinstance(duration_ms, bool):
            raise ValueError("duration_ms must be an integer")
        if state == "CLEAR" and duration_ms != 0:
            raise ValueError("CLEAR commands must have duration_ms=0")
        if state != "CLEAR" and not 250 <= duration_ms <= 5000:
            raise ValueError("warning duration must be between 250 and 5000 ms")
        return {
            "schema_version": "1.0",
            "message_id": message_id or str(uuid.uuid4()),
            "event_id": event_id,
            "state": state,
            "duration_ms": duration_ms,
        }

    def send_state(self, state: str, event_id: str | None = None,
                   duration_ms: int | None = None) -> dict[str, Any]:
        state = state.upper()
        duration_ms = 0 if state == "CLEAR" else (
            self.config.warning_duration_ms if duration_ms is None else duration_ms)
        command = self.command(state, event_id, duration_ms)
        if not self.connected or self._serial is None or not getattr(self._serial, "is_open", True):
            self.connected = False
            raise WarningAdapterError("serial device is disconnected")
        now = self._clock()
        if (state == self.last_state and state != "CLEAR" and self.last_command_at is not None
                and now - self.last_command_at < self.config.repeat_cooldown_s):
            return {"status": "SUPPRESSED_COOLDOWN", "state": state, "acknowledged": False}
        try:
            self._serial.write((json.dumps(command, separators=(",", ":")) + "\n").encode("utf-8"))
            raw_ack = self._serial.readline()
            if not raw_ack:
                raise WarningAdapterError("acknowledgement timeout")
            ack = json.loads(raw_ack.decode("utf-8").strip())
        except WarningAdapterError:
            self.connected = False
            raise
        except Exception as exc:
            self.connected = False
            raise WarningAdapterError(f"serial exchange failed: {exc}") from exc
        expected_status = "CLEARED" if state == "CLEAR" else "DISPLAY_ACTIVE"
        if (ack.get("schema_version") != "1.0" or ack.get("message_id") != command["message_id"]
                or ack.get("device_id") != self.config.device_id or ack.get("status") != expected_status
                or ack.get("state") != state):
            raise WarningAdapterError("acknowledgement did not match command")
        self.last_ack = ack
        self.last_state = state
        self.last_command_at = now
        self.connected = True
        return {"status": ack["status"], "state": state, "acknowledged": True, "ack": ack}

    def send_event(self, event: dict[str, Any]) -> dict[str, Any]:
        """Map one Stage 2 LOW/MEDIUM/HIGH event to the same advisory state."""
        if not isinstance(event, dict) or event.get("schema_version") != "1.0":
            raise ValueError("risk event must be a schema_version 1.0 object")
        level = str(event.get("risk_level", "")).upper()
        if level not in {"LOW", "MEDIUM", "HIGH"}:
            raise ValueError("risk event risk_level must be LOW, MEDIUM or HIGH")
        event_id = event.get("event_id")
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("risk event requires event_id")
        return self.send_state(level, event_id)

    def consume(self, result: dict[str, Any]) -> dict[str, Any] | None:
        """Send only the highest current event from a Stage 2 result; never auto-clear."""
        events = result.get("events", []) if isinstance(result, dict) else []
        valid = [event for event in events if isinstance(event, dict)
                 and event.get("risk_level") in {"LOW", "MEDIUM", "HIGH"}]
        if not valid:
            return None
        event = max(valid, key=lambda item: STATE_RANK[item["risk_level"]])
        return self.send_event(event)

    def clear(self, event_id: str | None = None) -> dict[str, Any]:
        """Explicitly clear the advisory indicator; absence of events never clears it."""
        result = self.send_state("CLEAR", event_id, 0)
        self.last_state = "CLEAR"
        return result

    def close(self) -> None:
        if self._serial is not None:
            try:
                self._serial.close()
            finally:
                self.connected = False


class MockSerialDevice:
    """Deterministic JSONL serial stand-in for local tests and development."""

    def __init__(self, device_id: str = "esp32-warning-01"):
        self.device_id = device_id
        self.is_open = True
        self.drop_ack = False
        self.corrupt_ack = False
        self.reject_next = False
        self.last_state = "CLEAR"
        self.writes: list[dict[str, Any]] = []
        self._response = b""
        self._started = time.monotonic()

    def write(self, data: bytes) -> int:
        if not self.is_open:
            raise OSError("mock serial device disconnected")
        raw = data.decode("utf-8", errors="replace").strip()
        try:
            command = json.loads(raw)
        except json.JSONDecodeError:
            command = {}
        self.writes.append(command)
        state = command.get("state") if isinstance(command, dict) else None
        duration = command.get("duration_ms") if isinstance(command, dict) else None
        valid = (isinstance(command, dict) and command.get("schema_version") == "1.0"
                 and isinstance(command.get("message_id"), str) and bool(command["message_id"])
                 and state in VALID_STATES and isinstance(duration, int) and not isinstance(duration, bool)
                 and ((state == "CLEAR" and duration == 0) or
                      (state != "CLEAR" and 250 <= duration <= 5000)))
        status = ("CLEARED" if state == "CLEAR" else "DISPLAY_ACTIVE") if valid else "REJECTED"
        fault = None if valid else "INVALID_COMMAND"
        if self.reject_next:
            status, fault = "REJECTED", "MOCK_REJECTED"
            self.reject_next = False
        if valid and status != "REJECTED":
            self.last_state = state
        ack_state = state if state in VALID_STATES else self.last_state
        ack = {
            "schema_version": "1.0", "message_id": command.get("message_id", "") if isinstance(command, dict) else "",
            "device_id": self.device_id, "status": status, "state": ack_state,
            "fault": fault, "device_uptime_ms": int((time.monotonic() - self._started) * 1000),
        }
        if self.corrupt_ack:
            ack["message_id"] = "wrong-message-id"
            self.corrupt_ack = False
        self._response = b"" if self.drop_ack else (json.dumps(ack) + "\n").encode("utf-8")
        return len(data)

    def readline(self) -> bytes:
        if not self.is_open:
            raise OSError("mock serial device disconnected")
        response, self._response = self._response, b""
        return response

    def close(self) -> None:
        self.is_open = False
