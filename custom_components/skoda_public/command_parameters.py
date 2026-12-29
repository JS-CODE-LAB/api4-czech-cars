"""Vehicle-dependent auxiliary heating request fields."""
from __future__ import annotations

from math import isfinite
from typing import Any


def auxiliary_start_body(
    vehicle: dict[str, Any], spin: str, duration: int
) -> dict[str, Any]:
    """Send optional fields only when explicitly advertised for this operation."""
    body: dict[str, Any] = {"spin": spin, "durationInSeconds": duration}
    operations = vehicle.get("operations")
    if not isinstance(operations, list):
        return body

    supported: set[str] = set()
    for operation in operations:
        if not isinstance(operation, dict) or operation.get("name") != "startAuxiliaryHeating":
            continue
        parameters = operation.get("vehicleDependentParameters")
        if isinstance(parameters, list):
            supported.update(p for p in parameters if isinstance(p, str))

    if "startMode" in supported:
        body["startMode"] = "HEATING"

    # Retain the vehicle's current target if it is reported in a valid format.
    # Otherwise omit it so the vehicle uses its own default.
    if "targetTemperature" in supported:
        heating = vehicle.get("auxiliaryHeating")
        target = heating.get("targetTemperature") if isinstance(heating, dict) else None
        if isinstance(target, dict):
            value, unit = target.get("value"), target.get("unit")
            if (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and isfinite(value)
                and unit in ("CELSIUS", "FAHRENHEIT")
            ):
                body["targetTemperature"] = {"value": value, "unit": unit}
    return body
