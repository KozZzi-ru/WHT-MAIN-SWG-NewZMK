"""Minimal build-time fix for the pinned ZMK HID wheel implementation."""
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1])
expected = "603bc3c75759ae59ead26d7e772f91157833a2e8"
actual = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
if actual != expected:
    raise SystemExit(f"Unexpected ZMK revision: {actual}; expected {expected}")

def patch(path, replacements):
    file = root / path
    content = file.read_text()
    for old, new in replacements:
        if content.count(old) != 1:
            raise SystemExit(f"Unexpected upstream code in {path}: {old}")
        content = content.replace(old, new, 1)
    file.write_text(content)

# The HID descriptor maps logical 0..15 to physical 1..16.
# Input units are sixteenths of a detent. Convert to the host's negotiated
# resolution with signed fractional remainder; upstream erroneously sent val.
patch("app/src/pointing/input_listener.c", [
    ("uint8_t div;", "uint8_t multiplier;"),
    ("div = (16 - zmk_pointing_resolution_multipliers_get_current_profile().wheel);",
     "multiplier = 1 + zmk_pointing_resolution_multipliers_get_current_profile().wheel;"),
    ("div = (16 - zmk_pointing_resolution_multipliers_get_current_profile().hor_wheel);",
     "multiplier = 1 + zmk_pointing_resolution_multipliers_get_current_profile().hor_wheel;"),
    ("int16_t val = evt->value + *remainder;\n    int16_t scaled = val / (int16_t)div;\n    *remainder = val - (scaled * (int16_t)div);\n    evt->value = val;",
     "int32_t val = evt->value * (int32_t)multiplier + *remainder;\n    int32_t scaled = val / 16;\n    *remainder = val % 16;\n    evt->value = scaled;"),
])
# Start at ordinary one-detent resolution; a capable host can request 16x.
patch("app/src/pointing/resolution_multipliers.c", [
    (".wheel = 15,", ".wheel = 0,"),
    (".hor_wheel = 15,", ".hor_wheel = 0,"),
])
print("Pinned ZMK smooth-scrolling patch applied")
