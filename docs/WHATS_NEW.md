# What's New in Open Duck Supercharged v2.5

Everything this fork adds on top of the original
[apirrone/Open_Duck_Mini_Runtime](https://github.com/apirrone/Open_Duck_Mini_Runtime)
(branch `v2`). The upstream project gives you a walking BDX-style duck driven by an
imitation-RL policy; **Supercharged v2.5** makes it *walk more steadily*, adds a full
**phone control console**, and layers on a stack of quality-of-life features so a
newcomer can bring a duck up, tune it, and enjoy it without living in the terminal.

> Parts of v2.5 were co-developed with **[Claude Code](https://claude.com/claude-code)**
> (Anthropic's agentic coding tool), paired with on-robot testing on real hardware.

- [1. Rock-solid walking — stability](#1-rock-solid-walking--stability)
- [2. The phone control console (Web UI)](#2-the-phone-control-console-web-ui)
- [3. Live tuning from your phone](#3-live-tuning-from-your-phone)
- [4. Battery, camera & sensors](#4-battery-camera--sensors)
- [5. Expression & interaction](#5-expression--interaction)
- [6. Setup, deploy & ops tooling](#6-setup-deploy--ops-tooling)
- [7. Under the hood](#7-under-the-hood)
- [8. `duck_config.json` reference](#8-duck_configjson-reference)

---

## Next release (unreleased)

**Stability suite** (first hardware test done on one duck; results and the test plan
are in [STABILITY_SUITE.md](STABILITY_SUITE.md)):

- **Pick the walk policy on the phone**, without a restart. The duck remembers the choice.
  Ships the stock walk plus the dk5426 walker.
- **Soft landing:** the duck notices a fall on the way down, stops kicking and lets its
  joints go soft before the impact. Starts in Observe, where it only watches and records.
- **Get-up** from face-down with dk5426's policy, then the walk policy balances. Off by
  default and **experimental**: it stands up every time in simulation, but only once in
  about ten attempts on our duck so far. Needs evenly wired legs, a charged battery and
  joints that nothing holds back. GET UP is offered while the duck is paused or has
  fallen, and a failed attempt names the joint that got stuck.
- **The duck comes alive while it walks** (TUNE → Animation → Look around). Not a slow
  scan: it looks the way a bird does, with a quick turn, a moment of looking, another
  quick turn, and it leans its head. 21 animations: glances, a look over the shoulder,
  curious head tilts, double takes, noticing something, nods, a happy wiggle, sniffing
  the ground, listening, ear flicks and more. **Walking** it is busy, something new
  every second or two. **Standing** it looks around calmly and reacts to
  something once or twice a minute, with a sound. The **ears join in** (they perk when it discovers something)
  and so does the **voice**. Sliders for liveliness, speed and size, and a board to
  try every animation by hand. While the duck moves the head never tilts back: on the
  real duck that made it fall; standing still it does look up. (A head bob in step
  with the gait was tried and removed: it upset the walk.)
- **A voice.** The duck has its own droid language now: 55 phrases in 13 moods
  (curious, happy, excited, hello, yes, no, sad, worried, amazed, babble and more),
  made with the droid-voice synthesizer and shipped as files in `assets/voice`. It
  says hello when it starts, sounds worried when it falls, happy when it is back up,
  and talks along with its animations. B on the gamepad says something at random. It
  never talks over itself. Volume slider and a "say something" board in TUNE →
  Animation. The whole sound code was rebuilt around this (`sounds.py`,
  `duck_voice.py`); your own WAVs in `assets/` still work as before.
- **Walk sound:** a short droid sound with every footstep, and a lighter one while
  turning on the spot. It follows the foot switches, so it keeps time at any speed.
  On by default; **TUNE → Animation → Walk sound** switches it off for those it
  drives mad.
- **Recording announces itself in plain words:** a voice says "take recording started"
  and "take recording stopped" (walk and head-puppet mode), instead of a jingle and a
  beep. Playback still starts with a duck beep, so no human voice comes out of the
  duck while you puppeteer.
- **See it on your computer first:** `python3 webui/mock_server.py`, then open
  `http://localhost:8080/preview`: a drawn duck head driven by the real animation
  code, with sound.
- **Look where it goes** (same place): steer into a turn or a sidestep and the head
  looks that way first, then the body follows after a short, adjustable head start.
  It takes the head over from Look around while you steer. On the real duck turning
  got harder with it on; the cause was found in simulation and fixed there (see next
  point), not yet re-tested on a duck. Until then: the feet need good grip.
- **Head motion no longer disturbs the walk (in simulation).** A walk policy that sees
  its own head turned or tilted walks and turns much worse: one of our two policies
  stops walking forward with the head turned 23°. All head animations are now added
  after the policy and hidden from what it observes. In simulation the duck then
  walks, turns and balances exactly as with a straight head, at every speed and size
  setting.
- **Stick dead zone:** a stick resting slightly off-centre no longer counts as driving.
  Before, it made the duck creep or turn and kept the straight rest pose from engaging.
- **Fixed: the gamepad could go dead** when it connected just as a mode started. The
  reader now survives that and re-attaches the pad within about 2 seconds.
- **Black box:** the last 20 seconds of sensor and motor data are saved at every fall, and
  can be downloaded from the phone. `scripts/analyze_falls.py` turns them into numbers.
- **Health tab:** late control steps, failed servo reads, per-servo supply voltage.
  `scripts/voltage_sag_test.py` measures the supply while the legs work.
- **Rest pose:** choose whether the duck stands in the policy's own (often crooked) pose
  or in a straight stance while you are not driving (TUNE → Policy).
- **Steering trim:** cancels a walk that curves by itself, per policy (TUNE → Walk).
- **Fixed: corrupted IMU samples** no longer reach the policy. They occurred every few
  seconds and made the legs kick.
- **Fixed: the stability governor** no longer throttles the stick during normal walking.
  It was cutting drive commands most of the time. **The duck responds to the full stick
  now and feels faster; re-check your walk tuning.**
- **Settings as tabs** (Policy, Walk, Safety, Health, Ears). The IMU trim moved from the
  main screen into Walk → Calibration, so the main screen fits small phones.
- The Mac deploy script verifies every copied file by checksum.

**Mode announcement**: the duck says "walk mode" or "head puppet mode" right after
the foot press, before the slow start-up, so you know which foot you held. Needs the
speaker; silent otherwise.

**Gamepad tab** (TUNE → Gamepad, in walk and in head-puppet mode): see the paired
gamepads, connect, disconnect or forget one, and pair a new one, all from the phone. No
terminal needed when the pad has lost the duck. The reconnect watchdog
(`ops/bluetooth/duck-pad-reconnect.sh`) now follows every paired gamepad instead of one
fixed address, so pads added or forgotten in the app are picked up by themselves, and
it steps aside while the app searches or pairs.

**Joint offsets from your phone** (`/offsets`, or **TUNE** in Walk mode), based on a
contribution by **Gene Turnbow** ([SCIFI.radio](https://scifi.radio/)). Hold the stance,
nudge any joint, check the level readout, try a few steps, save. Edits only apply while
the duck holds its stance and always reach the motor at a limited speed. Unsaved values
stay active until restart; Save writes only `joints_offsets`, backup first. See the
[User Guide](USER_GUIDE.md#-joint-offsets--imu-trim).

Also new, found on the way:

- The attitude horizon no longer freezes while the walk is paused.
- `NaN` and infinite values are refused on every Web UI route. They could previously
  reach the motor targets through the sticks, the IMU trim or the tuning sliders.
- `~/duck_config.json` is now written atomically: a power cut mid-save can no longer leave
  a truncated calibration file behind.

---

## 1. Rock-solid walking — stability

The stock policy walks, but it can be twitchy and tip over on anything but a perfect
floor. v2.5 adds a set of **config-gated** stability levers — all **off by default**
(so behaviour is unchanged until you opt in), all tunable live from the phone, and all
seeded to a known-good baseline by `scripts/apply_stability_defaults.py`.

| Lever | What it does | Lower ↓ / Higher ↑ |
|---|---|---|
| **`action_scale`** | Scales the policy's residual around the standing pose (how far it swings the legs each step). | ↓ calmer, steadier · ↑ livelier, can get twitchy. **Ramped in smoothly** so a live change never jerks a servo. |
| **`velocity_clip`** + **`max_motor_velocity_rad_s`** | Clamps how far any joint may move in one control tick — a safety net against a policy spike snapping a servo. | On = smoother & safer. |
| **`stability_governor`** | A **near-fall safety layer**: when the duck starts tipping, it eases off your drive commands so it can recover in place instead of driving itself over. Fires *earlier* than the fall detector. | Tunable deadbands (tilt angle + tilt rate) and a floor speed. |
| **`phase_frequency_factor_offset`** | Nudges the gait cadence. | ↓ slower steps (steadier) · ↑ faster. Tune until the feet stop scuffing/stamping. |

**IMU mounting trim.** The policy balances on **raw gyro + accelerometer**, so any
mounting tilt reads as a permanent lean and biases the walk. v2.5 adds:

- A real **`imu_trim`** (pitch/roll) applied to accel + gyro on top of the axis remap.
- `scripts/imu_health_check.py` — a read-only tool that measures the residual mounting
  tilt, confirms gravity sits on +Z, checks gyro bias, and offers to save the trim.
- A **no-hang calibration** (`scripts/calibrate_imu.py`) that ignores the magnetometer
  (the motors disturb it and it never converges) and finishes as soon as gyro + accel
  are calibrated, saving to `~/imu_calib_data.pkl` in HOME so it loads from any cwd.
- **Live trim tuning** while walking — from the gamepad (**RB + D-pad**, **RB + Y** to
  save) or the phone's IMU-trim card — so you dial out a lean in real time.

**Fall detection → auto-pause.** `FallDetector` watches both foot switches; when the
duck goes over it **auto-pauses** the walk (and stops any playback), so it stops
flailing. Right the duck and press **A** (or Resume on the phone) to continue.

---

## 2. The phone control console (Web UI)

A **self-contained, dependency-free phone UI** served straight off the robot — no app,
no internet, no pairing. Join the duck's Wi-Fi and a warm amber "flight console" pops
up with a live **attitude horizon**, **battery**, loop rate, temperature, twin virtual
joysticks, and every button.

<p align="center">
  <img src="images/walk-console.png" width="300" alt="Walk console">
  &nbsp;
  <img src="images/head-console.png" width="300" alt="Head-puppet console">
</p>

- **Two control paths at once.** The phone and the Xbox gamepad share one `ControlBus`
  — drive with either, swap mid-session freely. The gamepad hot-plugs in when you turn
  it on.
- **Captive portal.** Joining the duck's Wi-Fi **auto-opens** the console (iOS/Android/
  Windows connectivity probes are answered so the phone stays connected instead of
  dropping the network), and any `http://` URL you type forwards to it.
- **Zero dependencies.** A stdlib `ThreadingHTTPServer` on a daemon thread; the page is
  one self-contained HTML file. CPU cost is negligible next to the ONNX policy.
- **Live telemetry:** attitude that tilts with the IMU, battery %/voltage with a
  charging bolt, loop Hz, servo temperature, record state, governor activity, uptime,
  and a fallen/paused banner.

See [`docs/webui-api.md`](webui-api.md) for the HTTP contract. Preview it with no robot
attached via `mini_bdx_runtime/mini_bdx_runtime/webui/mock_server.py`.

---

## 3. Live tuning from your phone

Tap **TUNE** for a bottom-sheet panel that fits an iPhone and scrolls. **Everything is
live**, and nothing persists until you press **Save** — so you can experiment freely.

<p align="center">
  <img src="images/walk-tuning.png" width="300" alt="Walk tuning panel with an inline help hint expanded">
</p>

- **Walk tuning** — `action_scale`, gait offset, `velocity_clip`, max motor velocity,
  and the full stability governor, all as sliders/toggles.
- **Camera fine-tuning** (head-puppet) — exposure, gain, brightness, contrast,
  saturation, sharpness, AWB.
- **Ear antennas** — free-animation on/off and ear-sync on/off.
- **IMU trim** — nudge pitch/roll ± and Save, right on the main console.

Two touches that make it newcomer-friendly:

- **ⓘ Tap-to-explain hints.** Every control has a tappable **ⓘ** that reveals a short
  explanation of what it does and what lower-vs-higher values change — so you can tune
  without hunting docs.
- **↺ Reset to known-good defaults.** Walk tuning, IMU trim, camera, and antennas each
  have a reset button. The walk/IMU defaults are the reference duck's "steady as hell"
  values, defined once in `mini_bdx_runtime/walk_defaults.py` (the same values
  `apply_stability_defaults.py` seeds) — one tap recovers from any botched tweak.

---

## 4. Battery, camera & sensors

**Battery from the servos.** The Pi has no voltage sensor — but the Feetech STS3215
servos report their bus voltage and temperature. The control loop's `rustypot`
connection can't read those registers *and* opens the serial port exclusively, so v2.5
does a **safe bus handoff**: it momentarily releases `rustypot`, reads voltage + temp
through `pypot`, then **always** re-acquires `rustypot` (the servos simply hold their
last goal for ~0.2 s). It only fires when it's safe — **while the walk is paused** or
the **head-puppet is idle** — so it never disturbs a stride. Result: a real battery %
and servo temperature on the console. (Disable with `battery_servo_read: false`.)

**Live camera view + settings** (head-puppet). Tap **TUNE** to see a **live camera
feed** — confirm the camera actually works — and tune it for the room with exposure,
gain, brightness, contrast, saturation, sharpness and white-balance controls, saved to
`camera_controls`. The one on-board camera serves both face-tracking and the live view,
so there's never a second camera open.

<p align="center">
  <img src="images/head-camera.png" width="300" alt="Head-puppet live camera view with tunable settings">
</p>

---

## 5. Expression & interaction

- **Face tracking** (head-puppet, **D-pad ↑**). The head tracks the nearest face
  (picamera2 + OpenCV Haar, exposure-robust via `equalizeHist` so a backlit/dark face
  is still detected). Hold a face 1.5 s and the duck **greets** it (ear wiggle + happy
  sound, then a scanner "scan"); it chatters with random sounds + ear wiggles while
  tracking, and waves goodbye when you leave. With no face it replays your recorded
  idle.
- **Antenna jitter fix + free animation.** The ear servos jittered constantly under
  software PWM. v2.5 drives them from **pigpio hardware PWM** (see
  [`ops/pigpio/`](../ops/pigpio/)) — dead still unless commanded — configured
  `-t 0` so it stays off the **I2S speaker's clock** (a wrong timer can *damage* the
  speaker). With the jitter gone, a **scripted "free animation"** puts the life back on
  purpose: an organic random-wander idle wiggle you can switch off for precise hand
  control, plus an **ear-sync** toggle (unison vs. independent). *(Credit: antenna fix
  by Brad3D; I2S coexistence by Elpidiovaldez5.)*
- **Walk & head record / playback.** Hold **D-pad ←** 3 s to record everything you do
  (motion, antennas, sounds, projector), tap to stop; **D-pad →** loops it back. The
  walk records the whole **command stream** and plays it back *through the live policy*.
- **Scanner sound + droid voice.** A lamp-scanner sound loop coupled to the projector
  LED, and an off-robot **BD-1/BDX-style droid-voice generator** for making new sounds.

---

## 6. Setup, deploy & ops tooling

- **`scripts/first_time_setup.py`** — a one-command **guided bring-up wizard**
  (skippable, resumable): dependency check + `pip install -e .`, config creation, motor
  IDs, baseline PID, soft offsets, IMU calibrate + trim, walk-tuning seeding, expression
  features, Xbox reconnect, captive portal, and a final verification.
- **One-file deploy** — copy every runtime file + ops kit to a duck (backing each up
  once on-device) and print an ordered bring-up checklist. Ideal for a second duck.
  **`mac_transfer.command`** (macOS/Linux, double-click) and **`windows_transfer.ps1`**
  (Windows, "Run with PowerShell") — both ship the same file set.
- **Ops kits** (one-time system setup on the Pi):
  - [`ops/pigpio/`](../ops/pigpio/) — antenna jitter fix (pigpio, I2S-safe `-t 0`).
  - [`ops/captive-portal/`](../ops/captive-portal/) — join-Wi-Fi-→-console portal.
  - [`ops/bluetooth/`](../ops/bluetooth/) — Xbox controller **auto-reconnect** kit
    (fixes the pad dropping after a few minutes and needing a reboot).
- **Docs.** A full **[User Guide](USER_GUIDE.md)** with every mode + gamepad map + the
  phone Web UI, plus the [Web UI API](webui-api.md) contract.

---

## 7. Under the hood

- **Pure-logic split + tests.** All the new decision logic (governor, fall detector,
  walk recorder, control bus, telemetry, IMU trim, antenna animation, face-tracker
  geometry, camera-control mapping, web routing…) is separated from hardware and covered
  by **19 standalone test files** that run off-robot with no Pi — `python3 test_*.py`.
- **Resilient input.** The Xbox reader survives an unplugged/re-plugged pad and merges
  the phone's inputs on the same code path.
- **Safety everywhere.** Played-back and authored motion is clamped **and** slew-rate
  limited; the live action_scale change is ramped; the battery handoff always
  re-acquires the bus in a `finally`.

---

## 8. `duck_config.json` reference

Per-robot settings live in `~/duck_config.json` (start from `example_config.json`).
Keys added by this fork, on top of the upstream `joints_offsets` /
`expression_features` / `imu_upside_down`:

| Key | Default | Meaning |
|---|---|---|
| `start_paused` | `false` | Boot the walk paused (unpause with **A**). |
| `imu_trim` | `{pitch:0, roll:0}` | IMU mounting-tilt correction (radians). |
| `action_scale` | *(policy default 0.25)* | Policy residual scale. |
| `velocity_clip` | `false` | Per-tick joint-move clamp. |
| `max_motor_velocity_rad_s` | `5.24` | Clamp limit when `velocity_clip` is on. |
| `stability_governor` | `{}` (off) | Tilt governor: `enabled`, `tilt_lo_deg`, `tilt_hi_deg`, `rate_lo`, `rate_hi`, `floor`, `smooth`. |
| `phase_frequency_factor_offset` | `0.0` | Gait cadence nudge. |
| `web_ui` / `web_port` | `true` / `8080` | Phone console on/off + port. |
| `battery` | `{}` | Pack mapping: `v_min`, `v_max`, `v_full` (2S-LiPo defaults). |
| `battery_servo_read` | `true` | Read pack voltage from the servos via the bus handoff. |
| `antenna_free_anim` | `true` | Scripted idle ear wiggle. |
| `antenna_sync` | `false` | Ears in unison vs. independent. |
| `camera_controls` | `{}` | Persisted libcamera controls (exposure, gain, …). |
| `policies` | `{}` (stock) | `active`: the walk policy to start with; `tuning`: action scale and gait offset per policy. Written by the phone. |
| `fall_reflex` | `{}` (observe) | Soft landing: `mode` (`off` / `observe` / `active`) and its thresholds. |
| `getup` | `{}` (off) | Get-up: `enabled`, `auto`, `policy`, timing values, and `imu_standing_acc` (captured per duck). |
| `flight_recorder` | `{}` (on) | Black box: `enabled`, `pre_s`, `post_s`, `max_files`, `max_take_s`. |
| `command_slew` | `{}` (off) | Stick ramp: `enabled`, `lin_accel`, `ang_accel`, `stop_factor`. |

> **Never copy one duck's `duck_config.json` onto another** — `joints_offsets` and
> `imu_trim` are that robot's mechanical zero. Seed the transferable walk tuning with
> `scripts/apply_stability_defaults.py`, then calibrate + trim each duck.
