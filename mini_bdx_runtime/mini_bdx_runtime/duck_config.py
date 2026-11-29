import json
from typing import Optional
import os
import shutil
import threading
import time

HOME_DIR = os.path.expanduser("~")

# Every save in the process goes through this lock: the walk saves from its control
# thread and from background threads, and two read-modify-write cycles at once would
# lose one of the edits or leave a half-written file.
_SAVE_LOCK = threading.Lock()


def save_config_fields(updates, config_json_path=f"{HOME_DIR}/duck_config.json",
                       backup=True):
    """Merge `updates` (a dict of top-level keys) into the config file, preserving
    every OTHER field, and write it back. Backs the file up first (timestamped) so a
    bad write is always recoverable. Returns the backup path (or None if there was no
    existing file). Used by the offset/IMU-trim tools to persist a single field
    without disturbing the rest of ~/duck_config.json."""
    with _SAVE_LOCK:
        return _save_config_fields_locked(updates, config_json_path, backup)


def _save_config_fields_locked(updates, config_json_path, backup):
    try:
        cfg = json.load(open(config_json_path, "r"))
    except FileNotFoundError:
        cfg = {}
    backup_path = None
    if backup and os.path.exists(config_json_path):
        backup_path = f"{config_json_path}.{time.strftime('%Y%m%d-%H%M%S')}.bak"
        shutil.copy2(config_json_path, backup_path)
    cfg.update(updates)
    # Write-then-rename: this file holds the duck's mechanical zero, and a duck can lose
    # power at any moment. A reader only ever sees the old file or the complete new one.
    tmp_path = f"{config_json_path}.tmp{os.getpid()}-{threading.get_ident()}"
    try:
        with open(tmp_path, "w") as f:
            json.dump(cfg, f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        if os.path.exists(config_json_path):
            shutil.copymode(config_json_path, tmp_path)
        os.replace(tmp_path, config_json_path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
    return backup_path


class DuckConfig:

    def __init__(
        self,
        config_json_path: Optional[str] = f"{HOME_DIR}/duck_config.json",
        ignore_default: bool = False,
    ):
        """
        Looks for duck_config.json in the home directory by default.
        If not found, uses default values.
        """
        self.default = False
        try:
            self.json_config = (
                json.load(open(config_json_path, "r")) if config_json_path else {}
            )
        except FileNotFoundError:
            print(
                f"Warning : didn't find the config json file at {config_json_path}, using default values"
            )
            self.json_config = {}
            self.default = True

        if config_json_path is None:
            print("Warning : didn't provide a config json path, using default values")
            self.default = True

        if self.default and not ignore_default:
            print("")
            print("")
            print("")
            print("")
            print("======")
            print(
                "WARNING : Running with default values probably won't work well. Please make a duck_config.json file and set the parameters."
            )
            res = input("Do you still want to run ? (y/N)")
            if res.lower() != "y":
                print("Exiting...")
                exit(1)

        self.start_paused = self.json_config.get("start_paused", False)
        self.imu_upside_down = self.json_config.get("imu_upside_down", False)
        # Residual IMU mounting-tilt trim (radians), applied to accel+gyro on top of
        # the axis_remap. Default 0 = no change. Measure it with imu_health_check.py.
        self.imu_trim = self.json_config.get("imu_trim", {"pitch": 0.0, "roll": 0.0})

        # --- walk stability levers (all default to today's behaviour) ---
        # Policy residual scale. None -> the walk keeps its own default / CLI value.
        self.action_scale = self.json_config.get("action_scale", None)
        # Per-tick motor-target slew clamp (a safety net). Off by default.
        self.velocity_clip = bool(self.json_config.get("velocity_clip", False))
        self.max_motor_velocity_rad_s = float(
            self.json_config.get("max_motor_velocity_rad_s", 5.24)
        )
        # Tilt-based stability governor (eases drive commands when tipping). The dict
        # is passed to stability_governor.governor_from_config; {} -> disabled.
        self.stability_governor = self.json_config.get("stability_governor", {})
        self.phase_frequency_factor_offset = self.json_config.get(
            "phase_frequency_factor_offset", 0.0
        )

        # Constant turn command added while driving the STOCK walk, to cancel a walk
        # that curves by itself (-0.5..0.5). Other policies keep theirs in "policies".
        self.steer_trim = self.json_config.get("steer_trim", 0.0)

        # --- stability suite (each dict is validated by the module that owns it) ---
        # Which policy to run and what the user tuned per policy (policy_slots.py).
        self.policies = self.json_config.get("policies", {})
        # Early fall detection + soft landing (fall_reflex.py). Missing -> "observe":
        # it detects and logs but changes nothing about the motion.
        self.fall_reflex = self.json_config.get("fall_reflex", {})
        # Get-up policy runtime (getup.py). Missing -> disabled.
        self.getup = self.json_config.get("getup", {})
        # Head life: look around / head bob while walking (head_life.py). Missing -> off.
        self.head_life = self.json_config.get("head_life", {})
        # Master volume 0..1 for everything the speaker plays (sounds.py).
        self.sound_volume = self.json_config.get("sound_volume", 1.0)
        # The walking sound: a short clip with every footstep. Some love it, some
        # cannot stand it: switch in TUNE -> Animation.
        self.walk_sound = bool(self.json_config.get("walk_sound", True))
        # Black-box recorder (flight_recorder.py). Missing -> on.
        self.flight_recorder = self.json_config.get("flight_recorder", {})
        # Drive-command ramp (command_shaper.py). Missing -> off.
        self.command_slew = self.json_config.get("command_slew", {})

        # Phone Web UI (on by default; set "web_ui": false to disable). Served on
        # web_port; battery mapping is per-pack (2S LiPo defaults).
        self.web_ui = self.json_config.get("web_ui", True)
        self.web_port = int(self.json_config.get("web_port", 8080))
        self.battery = self.json_config.get("battery", {})
        # Read pack voltage from the servos via a brief bus handoff (the Pi has no
        # voltage sensor). Only happens when it's safe (paused walk / idle head).
        # Set false to disable if it ever disturbs your setup.
        self.battery_servo_read = bool(self.json_config.get("battery_servo_read", True))

        # Ear-antenna "free animation": a scripted idle wiggle (see antenna_anim.py).
        # On by default so the ears feel alive once the pigpio jitter fix removes the
        # accidental twitch; toggle it live from the Web UI (persists here on Save).
        self.antenna_free_anim = bool(self.json_config.get("antenna_free_anim", True))
        # Free-anim sync: True = both ears move in unison; False = each ear wanders
        # independently (the livelier "mind of its own" look). Toggle live in the UI.
        self.antenna_sync = bool(self.json_config.get("antenna_sync", False))
        # Persisted libcamera controls for the head-puppet live camera view (exposure,
        # gain, brightness, ...). {} -> the camera's auto defaults. Tuned from the Web UI.
        self.camera_controls = self.json_config.get("camera_controls", {})

        expression_features = self.json_config.get("expression_features", {})

        self.eyes = expression_features.get("eyes", False)
        self.projector = expression_features.get("projector", False)
        self.antennas = expression_features.get("antennas", False)
        self.speaker = expression_features.get("speaker", False)
        self.microphone = expression_features.get("microphone", False)
        self.camera = expression_features.get("camera", False)

        # default joints offsets are 0.0
        self.joints_offset = self.json_config.get(
            "joints_offsets",
            {
                "left_hip_yaw": 0.0,
                "left_hip_roll": 0.0,
                "left_hip_pitch": 0.0,
                "left_knee": 0.0,
                "left_ankle": 0.0,
                "neck_pitch": 0.0,
                "head_pitch": 0.0,
                "head_yaw": 0.0,
                "head_roll": 0.00,
                "right_hip_yaw": 0.0,
                "right_hip_roll": 0.0,
                "right_hip_pitch": 0.0,
                "right_knee": 0.0,
                "right_ankle": 0.0,
            },
        )
