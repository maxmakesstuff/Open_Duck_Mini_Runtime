# CLAUDE.md — Operational handoff (Open_Duck_Mini_Runtime)

Instructions for any Claude/LLM instance working in this directory. This is the
**operational playbook + live state**. For the *architecture* (the 50 Hz control
loop, the 101-dim obs, the load-bearing joint order, per-file gotchas) read the
parent **`../CLAUDE.md`** — it is authoritative and still current. This file adds
what that one can't: how to work with the real robots safely, and where things stand.

There is also a machine-local memory at `~/.claude/projects/.../memory/` (auto-loaded
each session) with dated notes — treat it as background, verify anything it names
against the current code before acting.

---

## Current state (last updated 2026-11-26, branch `feature/stability-suite`)

Two physical robots ("ducks"), identical hardware. **Both are now fully commissioned and
walking stably.** Duck 2 was brought up end-to-end this session — full `transfer.command`,
walk tuning seeded, Xbox BT auto-reconnect, captive portal, and its own IMU calibrate+trim
— and the user confirmed it's **"as stable as our reference duck."** Each duck keeps its
OWN calibration (`joints_offsets`, `imu_trim`, controller MAC) — **never copy one onto the
other**; the mount tilt alone differs (ref roll≈0/pitch≈−2.6°, duck 2 roll≈+3.5°/pitch≈+0.3°).
Duck 2's `~/duck_config.json` is not in git; see the [[deploy-and-git-workflow]] memory for
its exact state. What is LIVE on the **reference duck**:

- **Walk stability** — `~/duck_config.json`: `action_scale: 0.23`,
  `velocity_clip: true`, `stability_governor` enabled (conservative deadbands),
  `phase_frequency_factor_offset: -0.10`. The code levers ship **off by default**;
  they only act because the config enables them. See [[walk-stability-levers]] memory.
- **IMU mounting trim** — `imu_trim` (pitch/roll) live-tuned on this duck; the BNO055
  is mounted **upside down** (`imu_upside_down: true`). The walk balances on **raw
  gyro+accel only**, so IMU bias = a lean = directional falls. See [[imu-stability-fixes]].
- **Captive portal** — phone joins the duck Wi-Fi, stays connected, any `http://`
  URL forwards to the control UI. Two halves: `web_control.py` answers OS
  connectivity probes with "Success" (so iOS won't disconnect), and the AP's dnsmasq
  wildcard resolves everything to the duck. DNS half needs a **reboot** to activate.

Recent commits (`git log --oneline`): stability levers `0cdc069`, config baseline
`acfb147`, captive portal `2754311`+`bd146d9`, German manual `08e2010`, second-duck
deploy `f8c7635`. The pre-session baseline is `37c7638`.

### 2026-11-26: first hardware session of the stability suite (one duck)

Results, numbers and what is still untested: `docs/STABILITY_SUITE.md`, section "First
test results". What changed in the code that evening, all found from the black-box
recordings:

- `imu_sanity.py`: the BNO055 returns a single full-scale sample every few seconds; the
  IMU reader (`raw_imu.py`) drops and re-reads it. Count: `imu.glitches`.
- The stability governor takes its lean from `self.tilt` (the gyro-fused estimate), no
  longer from the bare accelerometer, which made it throttle the stick 87 % of the time.
- `rest_pose.py` + `policies.rest_straight`: optional straight stance while idle (the
  loop fades `action_scale` to 0; the policy keeps running). Confirmed on the duck.
- `steer_trim` (per policy, third tuning key next to `action_scale` and the gait
  offset): constant turn command while driving. Confirmed on the duck.
- Lesson worth keeping: both walk policies ignore the accelerometer's direction almost
  completely (replayed through the ONNX files). A standing pose or a drift cannot be
  fixed by rotating or trimming the IMU; check with the ONNX file before assuming so.

### 2026-11-27: Gamepad tab (Bluetooth pairing from the phone)

- `gamepad_pairing.py`: `GamepadManager` behind `GET/POST /api/gamepad`. Reads BlueZ
  state with one plain-text `busctl` call (fallback: `bluetoothctl devices` + `info`), acts with
  `bluetoothctl` on a worker thread, one action at a time, and judges success from the
  state read back, not from the tool's output. Created by `WebControlServer` itself, so
  walk and head puppet get it without changes to either script. Idle unless the tab
  polls. MACs are validated before they reach a command line.
- `webui/index.html`: tab `gamepad` in both modes, own slow poll while open.
  `mock_server.py` runs the real manager on a pretend BlueZ.
- `ops/bluetooth/duck-pad-reconnect.sh` watches all paired gamepads; `PAD_MAC` is
  optional. Needs a one-time `sudo install` on ducks that have the old script, and the
  release overlay needs the new file.
- Run on the MAX duck 2026-11-27 (status, search, stop, connect through the manager
  over SSH; new watchdog installed there, old one kept as `.pre-gamepad-tab.bak`).
  **Pair and forget, and the tab in a browser against the real duck, are still to be
  done with the pad in hand.** Found on the hardware, none of it visible in the mock:
  - `busctl --json` exits 1 with no output as soon as one device carries
    `ManufacturerData` (`a{qv}`, integer keys), which is every device that has
    advertised. Hence the plain-text parser (`parse_busctl_reply`).
  - BlueZ answers `InProgress` to a search while a connection attempt is pending, and
    the watchdog is in one almost all the time a paired pad is away. The manager
    touches `/dev/shm/duck-gamepad-hold` (watchdog pauses while it is under 60 s old)
    and cancels pending attempts with `bluetoothctl disconnect` before it searches,
    pairs or connects.
  - BlueZ 5.66 can get stuck answering `InProgress` with nothing running (it did after
    interrupted test scans). Switching the adapter off and on clears it; the manager
    does that as the last of three tries, never while a pad is connected.
  - `bluetoothctl scan on` keeps running when BlueZ refused it. Whether a search runs
    is read from the adapter's `Discovering`, not from the process.
  - A pad that links and drops at once with `hog-lib ... unlikely error` in the
    bluetooth journal has a stale bond (paired with something else since): forget it
    and pair again.
  - A one-shot `bluetoothctl pair <mac>` has no pairing agent when the service runs it
    (journal: `No agent available for request type 2`), so pairing fails although the
    pad is found. `_pair_session` pairs inside one interactive `bluetoothctl` session
    that registers its own `NoInputNoOutput` agent. Confirmed from the tab on the MAX
    duck on 2026-11-27 (forget, pair, reconnect).
  - BlueZ needs a few seconds until a removed or newly paired pad shows in its state.
    Judging at once reported "could not forget" for a forget that had worked;
    `_settled` waits for it.
  - **The gamepad reader thread must never die.** pygame 2.6.0 raised `SystemError`
    (from `KeyError: 0`) out of `pygame.event.get()` when the pad connected just as
    head puppet started at boot: the kernel registers the pad twice (hid-generic,
    then the microsoft driver) and the first one is removed before it was opened.
    Only `pygame.error` was caught, the thread died, and pad and Web UI stick were
    dead until a restart. In walk mode a dead reader leaves the duck on its last
    stick command. `xbox_controller.py` now catches everything, drops the pad,
    re-probes, and sends one neutral command (`test_xbox_reader_faults.py`).
  - **Get-up, first real attempts (MAX duck, 2026-11-27, hardwood):** not standing up
    yet. Simulated on the Mac (dk5426's training model in MuJoCo, our
    `GetUpController`): stands 12/12, and the 92 inputs rebuilt from the duck's
    recordings reproduce the recorded actions, so the robot-side pipeline matches the
    contract. Head gain 8, head mass +60%, floor friction 0.3 to 1.5, blend and soft
    start, and uniformly weak servos all still stand in sim. What does reproduce the
    failure is ONE blocked hip pitch: in both unaided recordings the left hip pitch
    (id 22) stands still at -0.49 rad for 0.3 s (0.24 to 0.56 s) while its target runs
    on to +0.3, the right one follows. The duck then reaches about 20 deg off upright,
    falls back and loops in a lopsided pose, skidding on its head. Cause of the block
    not yet found (cable from the rewiring, thigh against something, or torque).
    A get-up now reports blocked joints (`GetUpController.blocked()`).
  - **What unblocked it:** the MAX duck wore a decorative "tie" that held the neck
    pitch servo back. With it the neck and head needed ~1.5 s to get under the body
    and the left hip stalled alone under the weight; without it ~0.7 s and no stall.
    Anything restricting a joint kills the get-up. First attempt after removing it:
    the duck was on its feet from 3.7 s to 4.6 s (fused tilt under 20 deg, both feet
    down), then the get-up policy tipped it over backwards, because the standing test
    never latched: it used the bare accelerometer, which threw single samples of 0.3
    while the duck stood at 3 deg. The standing test now uses the fused tilt
    (`step(..., tilt_deg=)`); replayed on that recording it latches at 4.12 s.
    Instrumented replay of a get-up start: bus sags 7.5 V -> 5.6 V at 6.8 A peak, no
    protection flags; left hip pitch briefly at 100 % load / 3.4 A.
  - **Get-up state when testing stopped (2026-11-27 night):** after the tie came off
    and the fused-tilt latch went in, recording `214327_getup` goes from lying to
    standing in 3.0 s and balances 3 s, feet down (single recording; unknown whether a
    hand helped). Then the duck's neck got damaged; the user repairs it and comes back
    to the get-up later. Get-up stays in the build, off by default, marked
    experimental. Full write-up: `docs/STABILITY_SUITE.md`, "Get-up test results".
    Next: five unaided, filmed attempts on a charged battery.
  - **Head life = context animations (rebuilt 2026-11-28, tested on the Mac only).**
    `head_life.py`: 21 keyframed animations (`ANIMATIONS`: steps of move time, hold
    time, head pitch/yaw/roll, two ear values; kind `look` or `react`; optional voice
    category with a chance). Poses are reached along a smooth curve and then HELD, so
    it reads as a bird looking, not as a scan. Scheduler: walking = a new animation
    every 0.5 to 2 s from the whole library; standing = `look` kinds every 2.5 to 6 s
    and every 30 to 60 s a `react` that has a voice, always with its sound (user's
    wish 2026-11-29: one to two a minute; first version was every 45 to 110 s and
    mostly silent). Output: offsets on `last_commands[4:7]`
    (head pitch, yaw, roll; the neck is never touched) added BEFORE the observation is
    built (`RLWalk._apply_head_life`), `ears` (added to the ear animator's output in
    `_ears_with_animation`; a held trigger wins), `pop_voice()` (a sound category).
    (As first built the offsets went into `last_commands` before the observation;
    since the same day they are hidden from the policy, see the next point.)
    Hard caps whatever the settings: pitch 0.45, yaw 0.70, roll 0.40 rad; 4 / 5 / 4
    rad/s (times `speed` above 1). Settings `look`, `look_scale`, `speed`, `busy`,
    `ears`, `voice` (+ `lead`, `lead_s`); config key `head_life`, settings group
    `head` (key `play` = run one animation by name), telemetry `head_life`.
    Directions from the robot model: head_pitch + = up, head_yaw + = left, head_roll +
    = lean left, neck_pitch + = head BACK. Ear sign (+ = perked) is an assumption.
    The first, slow look-around was confirmed on the MAX duck ("pretty nice"); the
    quick version and the head lean are NOT yet tried on hardware: how fast the head
    may move before the walk suffers is unknown, `speed` is the knob.
    Trained head ranges (Open_Duck_Playground `joystick.py`): neck -0.34..1.1, pitch
    +-0.78, yaw +-1.5, roll +-0.5, drawn at random. Never edit `last_commands` in
    place: the pad hands the same array back on ticks without a fresh sample.
  - **Head offsets are HIDDEN from the walk policy (2026-11-28, simulation only).**
    Simulated with both walk policies in MuJoCo, in a loop that copies the robot's
    head handling (`tools/walk_sim/`, 8 to 12 runs of 20 to 30 s per cell). Findings:
    - The robot adds the head command to the policy's own head targets, and those
      targets and the resulting joint positions are in the next observation. The
      policies never saw their head that far from where they put it. dk5426 walker,
      forward 0.1 m/s commanded: head straight 0.072 m/s; head turned 0.2 rad 0.031;
      0.4 rad 0.000 (it stops); tilted up 0.2 rad 0.030; lean and tilt down: no
      effect. Stock walk: stops for tilt up 0.25 (0.007) and lean 0.28 (0.014), veers
      at 0.4 rad/s with the head turned.
    - Turning at 0.8 rad/s commanded: 0.72 reached with the head straight, 0.25 to
      0.58 with the head 0.45 rad into the turn (dk), 0.15 to 0.41 (stock). That is
      the user's "turning got much harder" with the sight lead, reproduced; it is the
      head angle, not the head start.
    - Animations (as first shipped, policy told): forward speed down 25 % at the
      defaults, 40 % at maximum. No falls with the head as modelled. With a head
      1.6 times heavier and stiff (the model in which the removed 10 deg neck bob
      falls 8 of 8, as it did on the real duck): defaults fall 3 of 10, maximum 8 of 10.
    - **Hidden** (offset not in the command, the lagged offset subtracted from the
      observed head positions, the sent offset from the observed head targets): walk
      speed, turn rate and lean are those of a straight head in every case above; 0
      falls in every cell, heavy head and maximum settings included. Robust to the
      assumed head lag from 0 to 0.6 s (`HEAD_LAG_TAU` = 0.12).
    Implemented in `RLWalk._apply_head_life` / `get_obs` / the head overlay;
    `head_life` config `hide: false` restores "told". Recordings still store the
    measured joint positions. NOT yet on a duck. Caveat: the simulation needed the
    heavier, stiffer head to show the neck-bob fall at all, so it is optimistic about
    head-induced instability; treat "no falls" as encouraging, not as proof.
  - **Release state v2.6 (2026-11-29):** everything below is merged into
    `Open-Duck-Supercharged-v2.5` (the fork's main Supercharged branch; the name stays)
    and runs on the MAX duck. The user tested the animations, voice, walk sound and
    recording announcements on it "a lot" and called the release done; the only
    change that came out of it is the next point. Not confirmed by the user in words:
    turning with the sight lead since the offsets are hidden, ear directions.
    README, `docs/WHATS_NEW.md` (v2.6 section + update guide) and the user guide
    describe this state. Next: the second (IHK) duck, then the ISO.
  - **A stale IMU trim makes a duck fall backwards in turns (IHK duck, 2026-11-29).**
    After the servos were re-zeroed the duck fell backwards "way more" than the first
    one, mostly while turning on the spot. Supply was weaker than on the first duck
    (all servos sag 0.7 to 1.1 V on a 46 % battery) and I ranked that first; wrong.
    The fix was the IMU trim, last measured before the re-zeroing: pitch +0.0195 ->
    -0.0050, roll -0.0283 -> -0.0560 rad (about 1.4 and 1.6 deg). Afterwards: "walks
    perfectly", one fall left at a full-stick turn (2.1 rad/s reached). **Always redo
    the IMU trim after re-zeroing** (`scripts/imu_health_check.py`, duck free-standing
    in the stance; if the body is visibly level, save).
  - **First real-duck result for the animations (user, 2026-11-29, "a lot of
    testing"):** the animations that tilt the head BACK (head_pitch up) make the duck
    prone to falling while it actually walks; standing still they are fine. So hiding
    the offsets from the policy did not remove the physical effect: the weight moves
    behind the duck and the policy cannot make up for it. Now `HeadLife` lets no
    upward pitch through while `walking` (fades out in `UP_FADE_S` = 0.3 s when the
    duck starts to move), and `look_up` / `sky_gaze` have walk weight 0. Downward
    pitch, yaw and lean are unchanged. The simulation had shown no falls for these:
    one more sign that it is optimistic about the head.
  - **Audio system (rebuilt 2026-11-28, tested on the Mac only).** `sounds.py`
    (`Sounds`: effects by file name, voice by category, master volume, never raises;
    mixer injectable for tests) + `duck_voice.py` (`DuckVoice`: picks a take not just
    heard, no talking over itself, 3 s pause between ordinary utterances, `urgent`
    cuts in; `load_manifest`). Library: `assets/voice/` = 55 WAVs (22.05 kHz mono) in
    13 categories + `voice.json`, rendered by `tools/render_voice_library.py` from a
    droid-voice checkout with fixed seeds. Only the synthesizer's moods built from
    generic blocks are used; NOT the "exact" scores, and not the moods containing the
    signature whistle or single-clip figures (whistle, trot, grumble, angry, bored,
    cheer, play). Callers: hello at start, worried on a fall (beep as fallback),
    happy after a get-up, animation voice events, B button (`play_random`, name goes
    into a running recording), head puppet greeting / tracking chatter via
    `play("say:<category>")`. Config `sound_volume`, settings group `sound`
    (`volume`, `say`), telemetry `sound`.
    **Announcements (2026-11-29):** `assets/announce/` holds spoken clips for the
    operator (the user's own recordings: takerecording_started / _stopped).
    `Sounds.announce(name, fallback=)`; loaded into their own dict so nothing random
    (B button, chatter, `say("*")`) can ever pick a human voice. Used for recording
    start/stop in walk and head puppet; playback start stays `beep1.wav` on the
    user's wish (no human voice during puppeteering).
    **Walk sound (2026-11-29):** 14 footstep clips (`walk` part of `voice.json`:
    step_left/right x4, turn_left/right x3, from droid-voice `walk_step` /
    `turn_step`, leading silence trimmed). `RLWalk._walk_sound_tick` plays one on the
    rising edge of each foot switch while driven (`Sounds.step(side, turning)`, 0.45
    of the voice level, takes rotate, 0.18 s per-foot debounce); turning on the spot
    uses the turn clips. Config `walk_sound` (default true), settings `sound.walk`.
    **Live synthesis was rejected:** the synthesizer does about 140x real time on the
    Mac (`cli.py --bench`), i.e. only a few times real time on a Pi Zero 2 W, in bursts
    of a few hundred ms next to a walk loop that needs half of every 20 ms tick.
    Estimated, not measured on the Pi. With the real mixer on the Mac (pygame 2.6.1,
    dummy device): all clips load, 16.7 MB in memory, `say()` takes about 0.01 ms.
    Loading 55 clips will lengthen the start on the Pi by a few seconds (not measured).
  - **Preview on a computer:** `webui/mock_server.py` runs the real `HeadLife` and
    `DuckVoice` in real time; `/preview` draws the head and ears and plays the clips.
  - **Sight lead** (`head_life` keys `lead`, `lead_s`): head yaw follows the turn and
    sidestep command (0.45 rad at full turn, 0.30 at full sidestep, threshold 15 % of
    the stick), and `HeadLife.body_scale` holds the turn/sidestep command at 0 for
    `lead_s` after a steering onset or reversal, then fades it in over 0.15 s. Forward
    speed and stops are never delayed. Sign convention assumed from the pad code
    (stick left = positive turn, positive sidestep, positive head yaw); confirm on the
    duck that the head looks INTO the turn.
    On the MAX duck (2026-11-28): looks good and the direction is right, but the duck
    turns much worse with it. The user's reading: the policy uses the head to help the
    turn. Kept in on the user's decision, with a note in the UI that the feet need
    grip. Not investigated; a smaller lead yaw would be the first thing to try.
  - **Head bob in step with the gait: tried, failed, removed.** Neck pitch nodding twice
    per gait cycle (0.54 s cycle, so about 3.7 Hz) off the gait clock. On the duck it
    visibly upset the walk; the one recorded walk at 10 deg fell after 8 s. The policy
    was trained with random head commands, never rhythmic ones. Needs a policy trained
    for it; do not retry on this one.
  - **Open: "the neck is all the way back and will not come forward"** (user,
    2026-11-27, standing with the first look-around on). My explanation at the time
    (the straight rest pose puts the neck further back than the policy does) had the
    direction wrong: in the robot model neck_pitch + is head BACK, the walk policy
    holds the neck about +0.14 to +0.2 (back) while walking, and the rest pose puts it
    at 0, i.e. further FORWARD. The recording I took afterwards showed the duck
    resting with the neck at 0 and following its target, so it does not show the
    moment the user saw. Not explained. Next time it happens: press MARK and read the
    neck command, target and position from that recording.
  - **"Rest pose stopped working" was stick drift, not the get-up.** From about 21:40
    the idle commands were a constant (0.005, 0, 0.017) instead of exactly 0, so the
    duck counted as driven and `RestPose` never engaged. An Xbox pad takes the stick
    position at connect as its centre, and the pad was reconnected many times that
    evening. `xbox_controller.apply_deadzone` (10 %, rescaled) now zeroes that.
    To check for drift: the `commands` column of any recording at standstill.
  - Raw servo telemetry (voltage, current, load, protection flag; rustypot cannot read
    them) can be read with a plain Feetech read over pyserial while no mode owns the
    bus. Scratch tools from this session: `reg_dump.py`, `prot_test.py`,
    `replay_probe.py` (were in the session scratchpad, not in the repo). `turn_off.py`
    is what makes the duck limp; stopping a mode leaves the servos powered and soft.
  - `SIM_STANDING_ACC` was wrong: (-1.22, -1.95, 9.54) from dk5426's
    `imu_offset_eval.py` is not their get-up model at rest. Measured: (0.03, 0, 9.81),
    fed to the policy unchanged. The old value rotated a level IMU by 15 deg and kept
    the standing test from latching (helped attempt: 0.23 s upright with it, 0.58 s
    without; 0.4 s needed). Now (0, 0, 9.81). Sim sandbox, if still there:
    `<scratchpad>/getup_sim/`.
  - The launcher runs Python with buffered output, so a mode's prints and tracebacks
    reach the journal late or only at exit. Read them with
    `journalctl -b _PID=<python pid>`.

### New 2026-11-24, branch `feature/stability-suite`

**Stability suite**: policy slots, early fall detection with a soft landing, a get-up, a
black-box recorder, a stick ramp and loop-health counters. Read `docs/STABILITY_SUITE.md`
first: it has the parts, the defaults and the ordered first-test plan for a real duck.

- Each part is a pure module in `mini_bdx_runtime/` (`policy_slots`, `fall_reflex`,
  `getup`, `flight_recorder`, `command_shaper`, `loop_health`) with its own test file. The
  walk loop connects them in the block marked "stability suite" in
  `scripts/v2_rl_walk_mujoco.py`. `test_walk_stability.py` runs the real loop on the
  simulated duck through switch, fall, landing, recovery and get-up.
- **Defaults keep the walk unchanged** (pinned by
  `test_default_config_changes_nothing_about_the_walk`): soft landing = `observe` (detects
  and records only), get-up off, stick ramp off, stock policy.
- The loop has an `_activity` besides paused/walking: `reflex`, `recover`, `getup`,
  `balance`, `switch`. Those ticks own the motors; every scripted write is clamped to the
  joint limits and speed-limited (rule 4). **A** aborts a get-up and is refused while a
  soft duck still lies down.
- `self._soft` means the servo stiffness is lowered; `self._needs_recover` means the
  servos hold a pose the walk policy must not start from (after a soft landing, a stopped
  get-up or glide, a policy swap while paused). Resume then goes through `_begin_recover`
  (goal = current joints, restore gains, glide to stance, fade the amplitude in). Never
  call `_reset_policy_state()` unless the servos really are at the stance: it declares
  the stance as the last target, which is what the speed limit measures from.
- Policies live in `policies/` (ONNX + JSON description, `policies/README.md`). The stock
  walk is always the slot `stock` = the `--onnx_model_path` file. `action_scale` and the
  gait offset are per policy: the top-level config keys stay the stock values, other
  slots keep theirs under `policies.tuning`.
- Recordings go to `~/duck_logs/*.npz`; download in the Web UI (TUNE → Health) and read
  with `scripts/analyze_falls.py`. New config keys, written only on Save from the phone
  and always off the control thread: `policies`, `fall_reflex`, `getup`,
  `flight_recorder`, `command_slew`.
- `rustypot` 0.1.0 cannot read voltage, so there is no voltage read while walking. Use
  `scripts/voltage_sag_test.py` (pypot, relative knee moves only) for the supply under load.
- Both deploy scripts verify what arrived: `mac_transfer.command` compares a checksum per
  file, `windows_transfer.ps1` one for the archive; both parse-check the Python files on
  the duck and stop if anything is broken. The Windows change is untested on Windows
  (its duck-side shell part was run locally).
- Web UI: the TUNE sheet is tabbed; the IMU trim card moved into Walk → Calibration.

### New 2026-11-06 — **NOT yet tested on hardware**

**Live joint offsets** (`/offsets`, `webui/offsets.html` + `offset_tuner.py`), based on a
contribution by Gene Turnbow (SCIFI.radio). The control loop owns the state; the server
stays stateless and only forwards edits over `/api/setting` (groups `joint_offsets`,
`stance`). Walk mode only. Validated by `test_walk_calibration.py`, which runs the real
`RLWalk.run()` on a fake servo bus, and in a browser on `mock_server.py`. First on-robot
check: tap HOLD STANCE with the duck supported, confirm the glide is gentle, nudge one
joint, save, then diff `~/duck_config.json` against its `.bak`.

The page's **Save is the one sanctioned way a running walk rewrites `joints_offsets`**
(rule 3 below): explicit user action, backup first, untouched joints byte-identical.

### New this session (2026-07-30) — **NOT yet tested on hardware**

Three features added; all pure logic is unit-tested (19 test files green) and every
touched module py-compiles, but nothing has run on a real duck yet. Validate on-robot
next, gently (motor-safety rules below still apply):

- **Antenna jitter fix (pigpio).** `antennas.py` now prefers pigpio hardware PWM and
  **falls back to pwmio** if pigpiod isn't running (so nothing breaks pre-install).
  Install kit: `ops/pigpio/setup-pigpio.sh` — runs pigpiod with **`-t 0`** (PWM clock)
  so it can't corrupt the **I2S speaker** (which uses the PCM clock — wrong timer can
  DAMAGE the speaker). New `antenna_anim.py` scripts a switchable "free animation"
  idle wiggle (manual triggers always override). Throw is unchanged (±500 µs).
- **Web UI live camera view + camera settings (head puppet).** `FaceCamera` now also
  publishes JPEG frames (`snapshot_jpeg`) and takes live libcamera controls; the phone
  shows a live preview and exposure/gain/brightness/… sliders. The *one* FaceCamera
  owns the picam and serves both tracking and the view — no second camera open.
  Persists to `camera_controls` in duck_config on Save. Channel-order const
  `JPEG_SWAP_RB` in `face_tracker.py` — flip it if the preview looks colour-swapped.
- **Web UI walk tuning.** A **TUNE** bottom-sheet (both modes) exposes action_scale
  (ramped, never stepped), gait offset, velocity_clip, max_motor_velocity, the full
  governor, and the antenna free-anim toggle — all live, Save persists to duck_config.
  Verified in-browser against `webui/mock_server.py` at iPhone-13-Pro size (390×844).

New knobs use a generic `/api/setting {group,key,value}` + `ControlBus.consume_settings`
path. New files to ship (already in `transfer.command` FILES): `antenna_anim.py`,
`antennas.py` (was missing from the list!), `ops/pigpio/*`. Backed up to the fork
(`fork` remote → maxmakesstuff, branch `feature/overnight-suite`) — see
[[deploy-and-git-workflow]]. Commit history was rewritten to drop the Claude
co-author trailer (user discloses in the README instead); do NOT re-add it.

---

## HARD SAFETY RULES (do not violate)

1. **Commit LOCALLY only. NEVER `git push`.** Work on `feature/overnight-suite` (a
   feature branch), never the default branch. Commit only when the user asks.
2. **Never restart NetworkManager or cycle the "Openduck" connection while SSH'd.**
   The duck is **AP-only** (its own Wi-Fi at `wlan0` = `10.42.0.1`); bouncing NM
   drops the AP and locks you *and the user* out. Firewall changes = **nftables only**.
   Config/dnsmasq changes activate on the user's **reboot**, which you never trigger.
3. **`~/duck_config.json` is sacred.** When editing it, the per-joint `joints_offsets`
   and `imu_trim` MUST survive byte-identical — they are this robot's mechanical zero.
   Always write via `duck_config.save_config_fields()` (backup-first) and **verify the
   calibration keys are unchanged afterward** (see `apply_stability_defaults.py` for
   the pattern). Never copy one duck's config onto another.
4. **Motor safety:** any authored/played-back motion must be clamped + slew-limited;
   never assume data is in-bounds. (See the walk loop's velocity clip, the puppet's
   `slew_list`.)
5. Hardware actions are hard to reverse — confirm before deleting/overwriting on the
   robot, and report outcomes honestly (if a test failed or a step was skipped, say so).

---

## Working with the real robot

- **SSH:** `bdxv2@bdxv2.local`, password `ilovemyduck`. Your Mac must be joined to the
  duck's **"Openduck" Wi-Fi AP**. (AP-only, no internet on the duck — that's normal.)
- **Flaky link:** the Openduck AP drops intermittently. If `bdxv2.local` won't resolve
  ("Could not resolve hostname"), the **Mac fell off the AP** — nothing is broken; ask
  the user to reconnect and continue. Don't thrash retries.
- **SSH from zsh:** use a per-command `expect` wrapper that sends the password (zsh does
  NOT word-split an unquoted `$OPTS`, so the ControlMaster-string trick fails here).
  `transfer.command` itself is bash and uses ControlMaster correctly.
- **Background/interactive over SSH is unreliable** through the tooling — foreground
  short commands return cleanly; long-lived/backgrounded ones often swallow output. For
  anything interactive (e.g. reading live gamepad input), have the **user run it** and
  paste the result.
- **venv python on the duck:** `/home/bdxv2/.virtualenvs/open-duck-mini-runtime/bin/python`.
  Repo root on the duck: `/home/bdxv2/Open_Duck_Mini_Runtime`.
- **Package-path shadowing gotcha:** `mini_bdx_runtime` (the installed editable pkg)
  resolves to the **inner** `mini_bdx_runtime/mini_bdx_runtime/`. Running `python -c
  "import mini_bdx_runtime..."` **from the repo root** shadows it with the outer wrapper
  dir (only `__init__.py`) → `ModuleNotFoundError`/wrong path. Run scripts from `scripts/`
  or import from a **neutral cwd** (e.g. `/tmp`). The walk runs from `scripts/`, so it's fine.
- **The duck's clock is wrong** (RTC reads ~2025) — timestamped `.bak` filenames look
  off-date; harmless.

## Deploying code

- **`mac_transfer.command`** (repo root, double-click / `bash mac_transfer.command`;
  formerly `transfer.command`) scp's every file in its `FILES` list to the duck via a
  reused ControlMaster connection, backing each up once as `<file>.orig`, and prints an
  ordered **new-duck bring-up checklist**. It deliberately does NOT touch
  `~/duck_config.json`. When you add/rename a runtime file, **add it to `FILES`** (the
  walk loop imports it at runtime — a missing entry = a broken duck).
- **`windows_transfer.ps1`** is the Windows twin (PowerShell; built-in ssh/scp/tar). It
  has **no ControlMaster** (unsupported on Windows OpenSSH), so it instead `tar`s the
  files, `scp`s the one archive, and extracts it on the robot with the same `.orig`
  backups → **2 password prompts**. **Keep its `$Files` list in sync with `FILES`.**
- The web server is served **inside the walk/head-puppet process** — code changes to it
  (e.g. `web_control.py`) take effect only when the user **restarts the walk**.

## Editing the robot's config safely

`~/duck_config.json` is per-robot (offsets, IMU trim, feature flags), not in git. To
change one field: `duck_config.save_config_fields({...})` writes it backup-first,
preserving all other keys. Then re-read and assert `joints_offsets` + `imu_trim` are
unchanged. Known minor issue: the `.bak` timestamp is second-resolution, so two writes
in the same second collide (the git config-snapshot in `config_snapshots/` is the
canonical "known-good" restore point).

## Off-robot dev & tests

Pure modules (governor, telemetry, duck_config, battery, control_bus, web_control
routing, walk_record, face-tracker math…) unit-test with **no hardware**:
`cd mini_bdx_runtime/mini_bdx_runtime && for t in test_*.py; do python3 "$t"; done`
(15 files, all green as of this writing). The Web UI has a `webui/mock_server.py` you
can run + drive with Playwright for visual checks. Most `import board`-level modules
only import on the Pi — don't try to import the walk loop off-robot; `py_compile` it instead.

---

## Deploying to the SECOND duck

`transfer.command` ships all **code + ops kits** identically. What it cannot ship is the
**per-robot calibration** — that must be measured on each duck.

**The one-command bring-up is `scripts/first_time_setup.py`** — a guided, skippable
terminal wizard (created by Max Schmierer) that runs every step in order: dependency
check + `pip install -e .`, config creation, motor IDs, `configure_all_motors.py`,
`find_soft_offsets.py`, IMU calibration + trim (+ `imu_upside_down`),
`apply_stability_defaults.py`, expression features, Xbox Bluetooth reconnect, captive
portal, and a final verification. It orchestrates the existing scripts (their own
prompts/safety still apply), writes config backup-first, and remembers progress in
`~/.openduck_setup_progress.json`. Prefer it over the manual steps; `transfer.command`'s
printed checklist points to it too.

Never copy duck 1's `duck_config.json` to duck 2 — the offsets/trim are wrong for it.

---

## Known open items / quirks

- **Walk recording won't reliably start via D-pad while actively walking** — documented
  workaround: pause (A), hold **D-pad Left 3 s** to start, unpause and drive, tap D-pad
  Left to stop (stopping works while walking). Root cause not fully confirmed (Xbox
  Series X pad over BT may report a rotated hat / a stick-axis D-pad). `gamepad_probe.py`
  is the diagnostic — but it needs the user to press buttons live.
- The stability governor rarely fires on flat ground (that's intended — it's a
  near-fall safety layer). Tune its deadbands from the **GOV** readout in the Web UI.

## Where to look

- **`../CLAUDE.md`** — base architecture, the 50 Hz loop, joint order, per-file gotchas.
- **`docs/Bedienungsanleitung.md`** — German end-user manual: every mode + full gamepad
  button map per mode. (`.docx` alongside for printing; keep both in sync if you edit.)
- **`ops/captive-portal/`**, **`ops/bluetooth/`** — one-time system setup (sudo + reboot).
- **`config_snapshots/`** — git-tracked known-good `duck_config.json` restore points.
- **git history** — every change this session has a descriptive commit; read it before
  assuming why something is the way it is.
