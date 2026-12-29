"""Standalone regression tests for vehicle-dependent commands and binary states."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "skoda_public"


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


commands = load("command_parameters")
groups = load("groups")


class AuxiliaryHeatingTests(unittest.TestCase):
    def body(self, vehicle):
        return commands.auxiliary_start_body(vehicle, "test-pin", 600)

    def vehicle(self, parameters, target=None):
        return {
            "operations": [
                {"name": "startAuxiliaryHeating", "vehicleDependentParameters": parameters},
            ],
            "auxiliaryHeating": {"targetTemperature": target},
        }

    def test_octavia_report(self):
        self.assertEqual(
            self.body(self.vehicle(["targetTemperature"])),
            {"spin": "test-pin", "durationInSeconds": 600},
        )

    def test_start_mode_supported(self):
        self.assertEqual(self.body(self.vehicle(["startMode"]))["startMode"], "HEATING")

    def test_temperature_supported(self):
        target = {"value": 21.5, "unit": "CELSIUS"}
        body = self.body(self.vehicle(["targetTemperature"], target))
        self.assertEqual(body["targetTemperature"], target)
        self.assertNotIn("startMode", body)

    def test_both_supported(self):
        target = {"value": 70, "unit": "FAHRENHEIT"}
        body = self.body(self.vehicle(["startMode", "targetTemperature"], target))
        self.assertEqual(body["startMode"], "HEATING")
        self.assertEqual(body["targetTemperature"], target)

    def test_neither_supported(self):
        self.assertEqual(
            self.body(self.vehicle([], {"value": 21, "unit": "CELSIUS"})),
            {"spin": "test-pin", "durationInSeconds": 600},
        )

    def test_missing_or_malformed_capabilities(self):
        for vehicle in (
            {},
            {"operations": None},
            {"operations": [{"name": "startAuxiliaryHeating"}]},
            self.vehicle("startMode"),
            self.vehicle([None, {}, "unrelatedParameter"]),
            {"operations": [{"name": "other", "vehicleDependentParameters": ["startMode"]}]},
        ):
            with self.subTest(vehicle=vehicle):
                self.assertEqual(self.body(vehicle), {"spin": "test-pin", "durationInSeconds": 600})

    def test_invalid_temperature_omitted(self):
        for target in (
            None, {}, {"value": True, "unit": "CELSIUS"},
            {"value": 20, "unit": "UNKNOWN"},
            {"value": float("nan"), "unit": "CELSIUS"},
        ):
            with self.subTest(target=target):
                self.assertNotIn("targetTemperature", self.body(self.vehicle(["targetTemperature"], target)))


class BinaryStateTests(unittest.TestCase):
    def check(self, path, device_class, invert=False):
        self.assertEqual(groups.binary_device_class(path), device_class)
        self.assertIs(groups.normalize_binary_state(path, True), not invert)
        self.assertIs(groups.normalize_binary_state(path, False), invert)
        self.assertIsNone(groups.normalize_binary_state(path, None))

    def test_lock_polarity(self):
        self.check("status.overall.locked", "lock", True)
        self.check("status.overall.doorsLocked", "lock", True)
        self.check("status.detail.frontLeft.unlocked", "lock")

    def test_open_closed(self):
        self.check("status.doors.frontLeft.open", "door")
        self.check("status.doors.frontLeft.closed", "door", True)
        self.check("status.windows.frontLeft.open", "window")
        self.check("status.windows.frontLeft.closed", "window", True)
        self.check("status.detail.sunroof.closed", "window", True)

    def test_other_binary_fields(self):
        self.check("charging.status.plug.connected", "plug")
        self.check("charging.status.plug.disconnected", "plug", True)
        self.check("status.lights.lowBeam", "light")
        self.check("charging.settings.plug.autoUnlockEnabled", None)
        self.check("airConditioning.settings.windowHeatingEnabled", None)
        self.check("status.overall.lockState", None)
        self.check("charging.status.isVehicleInSavedLocation", None)


if __name__ == "__main__":
    unittest.main()
