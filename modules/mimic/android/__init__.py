"""Backend ADB do Mímico no Android/Termux."""

from modules.mimic.android.commands import (
    ADB_TIMEOUT,
    adb_available,
    adb_bin,
    adb_command,
    adb_devices,
    adb_serial,
    run_adb,
)
from modules.mimic.android.input_parser import (
    TouchDevice,
    find_touch_device,
    map_coordinate,
    parse_getevent_line,
    screen_size,
)
from modules.mimic.android.player import AndroidAdbPlayer
from modules.mimic.android.recorder import AndroidAdbRecorder

__all__ = [
    "ADB_TIMEOUT",
    "AndroidAdbPlayer",
    "AndroidAdbRecorder",
    "TouchDevice",
    "adb_available",
    "adb_bin",
    "adb_command",
    "adb_devices",
    "adb_serial",
    "find_touch_device",
    "map_coordinate",
    "parse_getevent_line",
    "run_adb",
    "screen_size",
]
