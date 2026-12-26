import json

import pytest

from safephase.hardware import (
    HardwareConfig,
    MockSerialDevice,
    WarningAdapterError,
    WarningSerialAdapter,
)


class Clock:
    value = 10.0

    def __call__(self):
        return self.value


def adapter(device=None, clock=None):
    return WarningSerialAdapter(HardwareConfig(device_id="esp32-warning-01", repeat_cooldown_s=2),
                                device or MockSerialDevice(), clock or Clock())


def risk_event(level="HIGH", event_id="evt-1"):
    return {"schema_version": "1.0", "event_id": event_id, "risk_level": level}


def test_hardware_config_loads_serial_settings(tmp_path):
    path = tmp_path / "hardware.yaml"
    path.write_text("hardware:\n  serial_port: COM9\n  baud_rate: 9600\n  ack_timeout_seconds: 2\n", encoding="utf-8")
    config = HardwareConfig.from_yaml(str(path))
    assert (config.port, config.baud_rate, config.ack_timeout_s) == ("COM9", 9600, 2.0)


@pytest.mark.parametrize("state", ["LOW", "MEDIUM", "HIGH", "CLEAR"])
def test_structured_command_and_matching_acknowledgement(state):
    device = MockSerialDevice()
    serial_adapter = adapter(device)
    result = serial_adapter.send_state(state, "evt-1", 0 if state == "CLEAR" else 3000)
    assert result["acknowledged"] is True
    assert device.writes[0]["state"] == state
    assert device.writes[0]["schema_version"] == "1.0"
    assert result["ack"]["message_id"] == device.writes[0]["message_id"]


def test_command_validation_rejects_invalid_state_duration_and_risk_event():
    with pytest.raises(ValueError, match="state"):
        WarningSerialAdapter.command("CRITICAL", "evt-1", 1000)
    with pytest.raises(ValueError, match="duration"):
        WarningSerialAdapter.command("HIGH", "evt-1", 0)
    with pytest.raises(ValueError, match="duration"):
        adapter().send_state("HIGH", "evt-1", 0)
    with pytest.raises(ValueError, match="duration_ms=0"):
        WarningSerialAdapter.command("CLEAR", "evt-1", 1)
    with pytest.raises(ValueError, match="risk_level"):
        adapter().send_event(risk_event("UNKNOWN"))


def test_mock_device_rejects_malformed_message_without_activating_output():
    device = MockSerialDevice()
    device.write(b"{not-json}\n")
    ack = json.loads(device.readline())
    assert ack["status"] == "REJECTED"
    assert ack["fault"] == "INVALID_COMMAND"
    assert device.last_state == "CLEAR"


def test_ack_timeout_marks_adapter_offline_and_explicit_reconnect_recovers():
    device = MockSerialDevice()
    device.drop_ack = True
    serial_adapter = adapter(device)
    with pytest.raises(WarningAdapterError, match="timeout"):
        serial_adapter.send_state("HIGH", "evt-1")
    assert not serial_adapter.connected
    with pytest.raises(WarningAdapterError, match="disconnected"):
        serial_adapter.send_state("HIGH", "evt-2")
    reopened = MockSerialDevice()
    serial_adapter.reconnect(reopened)
    assert serial_adapter.send_state("MEDIUM", "evt-3")["acknowledged"]


def test_disconnected_serial_and_mismatched_ack_are_not_reported_as_success():
    device = MockSerialDevice()
    device.close()
    serial_adapter = adapter(device)
    with pytest.raises(WarningAdapterError, match="disconnected"):
        serial_adapter.send_state("LOW", "evt-1")
    mismatch = MockSerialDevice()
    mismatch.corrupt_ack = True
    with pytest.raises(WarningAdapterError, match="did not match"):
        adapter(mismatch).send_state("HIGH", "evt-2")


def test_risk_mapping_chooses_highest_level_and_clear_is_explicit():
    device = MockSerialDevice()
    serial_adapter = adapter(device)
    result = serial_adapter.consume({"events": [risk_event("LOW", "evt-low"), risk_event("HIGH", "evt-high")]})
    assert result["state"] == "HIGH"
    assert device.writes[-1]["event_id"] == "evt-high"
    assert serial_adapter.consume({"events": []}) is None
    assert serial_adapter.last_state == "HIGH"  # no events do not imply clear
    assert serial_adapter.clear("evt-clear")["status"] == "CLEARED"
    assert device.last_state == "CLEAR"


def test_warning_repeat_cooldown_suppresses_same_state_but_allows_escalation():
    device, clock = MockSerialDevice(), Clock()
    serial_adapter = adapter(device, clock)
    serial_adapter.send_state("LOW", "evt-1")
    repeated = serial_adapter.send_state("LOW", "evt-2")
    assert repeated["status"] == "SUPPRESSED_COOLDOWN"
    escalated = serial_adapter.send_state("HIGH", "evt-3")
    assert escalated["acknowledged"]
    assert len(device.writes) == 2


def test_device_rejection_is_not_acknowledged_as_active():
    device = MockSerialDevice()
    device.reject_next = True
    with pytest.raises(WarningAdapterError, match="did not match"):
        adapter(device).send_state("MEDIUM", "evt-1")
