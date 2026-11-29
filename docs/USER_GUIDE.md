# Open Duck Mini — User Guide

This guide covers every way to operate the robot: the two on-robot programs, the full
**Xbox gamepad map** for each, and the **phone Web UI** (including live tuning).

> **The robot has two programs** — **Walk mode** and **Head-puppet mode**. They're
> started separately, and the gamepad is mapped **differently** in each. The two big
> tables below show exactly which button does what, where.

---

## Modes at a glance

| Program | What it does | Start |
|---|---|---|
| **Walk mode** | The robot walks (the AI locomotion policy). Drive, sprint, cadence, record, control the head. | `v2_rl_walk_mujoco.py` |
| **Head-puppet mode** | Legs hold still; you puppet the **head**. Includes **idle recording** and **face tracking** + a live camera view. | `head_puppet.py` |

Both programs also serve a **phone Web UI** (see [section 3](#3-the-phone-web-ui)).

### Choosing a mode with the foot switches (flashed image / auto-start)

On the flashable image the duck auto-starts and lets you pick the mode with the **foot
switches** — no terminal:

- 🦶 **Hold the RIGHT foot switch (~5 s)** → **Walk mode**.
- 🦶 **Hold the LEFT foot switch (~5 s)** → **Head-puppet mode**.

Power on, let it boot, then press and hold the foot for the mode you want for about 5
seconds until it springs to life (it re-checks the switches every ~5 s). If you hold no
foot, it just waits. To switch modes, restart and hold the other foot.

With a speaker fitted (`"speaker": true`), the duck **says which mode it is starting**
as soon as the press went through, a few seconds before it moves. So you know which
foot you held. The clips are `mini_bdx_runtime/assets/modes/walk_mode.wav` and
`headpuppet_mode.wav`; replace them with your own to change the voice.

### Starting the robot from source (terminal on the robot)

```bash
cd ~/Open_Duck_Mini_Runtime/scripts

# Walk mode (the model path is required):
python v2_rl_walk_mujoco.py --onnx_model_path <path>/BEST_WALK_ONNX_2.onnx

# Head-puppet mode:
python head_puppet.py
```

On start the robot first moves into its standing pose (let it settle). In walk mode it
starts **paused** by default — press **A** to unpause.

---

## 1. Walk mode

### Driving (left + right stick)
- **Left stick up/down** → forward / backward
- **Left stick left/right** → strafe sideways
- **Right stick left/right** → turn (in place / through a curve)

### Cadence — **D-pad ↑ / ↓**
The **D-pad up/down** changes the **step frequency** (how fast the legs step) in steps
of ±0.05:
- **D-pad ↑** → faster stepping
- **D-pad ↓** → slower stepping (**calmer and more stable**)

> Slower cadence = noticeably steadier. The current value shows as **GAIT** in the Web UI.

### Sprint — **LB (hold)**
**Hold LB** for a faster gait, for as long as you hold it.

### Control the head — **Y**
**Y** toggles **head-control mode** (experimental): the sticks then steer the **head**
(pitch / yaw / roll) instead of driving. Press **Y** again to return to driving.

### Record & play back a run
The robot can record a driven sequence and loop it.

> **Reliable way to start a recording:**
> 1. Press **A** → **pause** the robot.
> 2. **Hold D-pad Left ~3 s** → recording starts (a voice says **"take recording started"**).
> 3. Press **A** → unpause and **drive**. Everything is recorded.
> 4. **Tap D-pad Left** → **stop** recording (the voice says **"take recording stopped"**). Stopping also works **while
>    walking**. The take is saved (`walk_recording.pkl`) and survives a restart.
>
> **Playback:** tap **D-pad Right** → the take loops (sound *beep1*). Stop with **D-pad
> Right** again, or simply **move a stick** (live control resumes instantly).

### Balance fine-tuning (IMU trim) — **RB + D-pad**
To trim balance while walking, **hold RB**; the D-pad then adjusts the tilt correction
(instead of cadence/recording):
- **RB + D-pad ↑ / ↓** → pitch trim (front/back)
- **RB + D-pad ← / →** → roll trim (left/right)
- **RB + Y** → **save** the current trim permanently

> While **RB** is held, cadence (D-pad ↑/↓) and record/playback (D-pad ←/→) are
> **disabled** so nothing double-fires.

### After a fall
With soft landing on **Active** (TUNE → Safety) the duck goes limp when it falls. Stand
it up, then press **A** (or **RESUME** on the phone): it stiffens, glides to its stance
and walks on. While it still lies down, A does nothing, on purpose. **A** also stops a
running get-up. First-time setup and testing: [STABILITY_SUITE.md](STABILITY_SUITE.md).

### Other buttons
- **A** → pause / resume (the robot also **auto-pauses on a fall** — right it, then **A**).
- **X** → projector / "scanner LED" on/off.
- **B** → the duck says something (a random phrase; on a duck without the voice library, a random sound file).
- **LT / RT** → move the antennas.

### 📋 Gamepad map — Walk mode

| Button / combo | Function |
|---|---|
| Left stick ↑↓ | forward / backward |
| Left stick ←→ | strafe |
| Right stick ←→ | turn |
| **A** | pause / resume (also after a fall) |
| **X** | projector (scanner LED) on/off |
| **B** | the duck says something |
| **Y** | toggle head-control mode |
| **LB** (hold) | sprint (faster gait) |
| **LT / RT** | antennas |
| **D-pad ↑ / ↓** | cadence faster / slower (±0.05) |
| **D-pad ←** (hold 3 s) | start recording *(pause the robot first)* |
| **D-pad ←** (tap) | stop recording |
| **D-pad →** | start / stop playback |
| **RB + D-pad ↑ / ↓** | IMU trim: pitch |
| **RB + D-pad ← / →** | IMU trim: roll |
| **RB + Y** | save IMU trim |
| **RB + B** | get up (if switched on in TUNE → Safety) |

---

## 2. Head-puppet mode

The legs hold their standing pose — you control only the **head**.

### Head & antennas
- **Left stick ←→** → head **yaw** (turn left/right)
- **Left stick ↑↓** → head **pitch** (up/down)
- **Right stick ←→** → head **roll** (tilt)
- **LT / RT** → antennas
- **B** → the duck says something
- **X** → projector / scanner LED on/off

### Idle recording (your own motion loop)
- **Hold D-pad Left ~3 s** → recording starts (a voice says **"take recording started"**). It captures **head
  motion, antennas, sounds, and the projector**. Auto-stops after **60 s**, or **tap
  D-pad Left** to stop (voice: *take recording stopped*).
- **D-pad Right** → play the saved loop **forever** (sound *beep1*). Stop with **D-pad
  Right** again, or touch **any stick / trigger / button**.

### Face tracking — **D-pad ↑**
- **D-pad ↑** → face tracking: the head follows the **nearest face** (camera + OpenCV).
  - Hold a face **1.5 s** and the robot **greets** it (antenna wiggle + sound *happy2* +
    a ~5 s scanner "scan"); on **losing** the face it wiggles goodbye.
  - With **no face** in view it replays your **recorded idle loop**.
  - **Stop:** **D-pad ↑** again, or move a **stick**.
- Requires `camera: true` in the config and a connected camera. Without a camera the
  feature is simply disabled (no crash).

### 📋 Gamepad map — Head-puppet mode

| Button | Function |
|---|---|
| Left stick ←→ | head yaw (turn) |
| Left stick ↑↓ | head pitch |
| Right stick ←→ | head roll (tilt) |
| **LT / RT** | antennas |
| **B** | the duck says something |
| **X** | projector (scanner LED) on/off |
| **D-pad ↑** | face tracking on/off |
| **D-pad ←** (hold 3 s) | start idle recording |
| **D-pad ←** (tap) | stop recording |
| **D-pad →** | play / stop the idle loop |

> Head-puppet mode has **no** pause (A), **no** sprint (LB), and **no** cadence (D-pad
> ↑/↓ is used for tracking here).

---

## 3. The phone Web UI

Both programs also serve a small web app so you can control the robot **from your phone**
— on-screen joysticks and buttons, plus live attitude, battery, temperature, etc.

### Connect (no IP typing needed)
1. On your phone, join the robot's Wi-Fi (**"Openduck"**). The connection **stays up**
   (no more nagging "sign-in" popup).
2. Open **any `http://` address** in the browser — you're auto-forwarded to the control
   page. Or open **`http://10.42.0.1:8080`** directly.
3. Tip: use **"Add to Home Screen"** for one-tap access.

> Only **`http://`** works (not `https://`). The robot has no internet — that's normal.

The app auto-detects whether **Walk** or **Head-puppet** mode is running and shows the
matching controls.

### Readouts (both modes)
Top: artificial horizon (pitch/roll), battery (volts/percent), loop rate (Hz),
temperature, record status, uptime. In walk mode it also shows **GOV** (the stability
governor) when enabled.

### Walk mode in the app
- **DRIVE** (left on-screen joystick) = move, **TURN** (right) = turn
- Buttons: **Y** (head), **X** (scanner), **B** (sound), **A** (pause)
- D-pad: **GAIT+ / GAIT−** (cadence), **REC** (hold = record), **PLAY** (playback)
- **LB** (hold = sprint)
- **Policy chip** (below the readouts): shows the running walk policy; tap to change it
- **MARK**: saves the last 20 seconds to a recording (for "what just happened?")
- After a fall: **GET UP** (if switched on) and **RESUME** appear as buttons, with one
  line of text about what the duck needs from you

### Head-puppet mode in the app
- On-screen joysticks steer the **head**
- Buttons: **X** (scanner), **B** (sound)
- D-pad: **TRACK** (face tracking), **REC** (hold = record), **PLAY** (playback)

> The gamepad and the app work **at the same time** — both drive the same robot.

### 🎛️ TUNE — live tuning
Tap **TUNE** (top right) for a panel where **every setting is live** and nothing is
saved until you press **Save**:

- **Walk mode** — five tabs:
  - **Policy** — pick the walk policy. The duck stands still for a moment, switches and
    remembers the choice. Below it, **When the sticks are idle**: keep the policy's own
    standing pose (some stand crooked or look up) or choose **Straight stance**, where
    the duck eases into an even stance after about 1.5 s and the policy returns the
    moment you touch a stick or nudge the duck. If it never eases into the stance, a
    stick is resting far off-centre: switch the pad off and on again **without
    touching the sticks** (the pad takes their position at power-on as the centre).
  - **Animation** — everything that makes the duck look alive.
    - **Animations** (the master switch; with it off the head stays straight):
      while **walking** the duck is busy and curious (quick glances,
      head tilts, double takes, nods, sniffing the ground: 21 animations, a new one
      every second or two; it never tilts its head back while it moves, because that
      made the real duck fall); while **standing** it looks around calmly and reacts
      to something once or twice a minute, with a sound. **Ears join in** and **Voice joins in** switch
      the ears and the sounds that go with it. *Liveliness* = how often, *Speed* = how
      quick the head moves, *Size* = how far. On our duck the defaults walk fine. Ducks
      differ (head weight, floor), so **if the walk gets unsteady, lower Speed first,
      then Size.** "Try an animation" plays
      any single one, also with Animations switched off.
    - **Look where it goes**: the head turns into a turn or sidestep first, the body
      follows after the **Head start** (0.25 s by default; set it to 0 if steering
      feels slow). On the real duck turning got harder with it on; that was reworked
      and fixed in simulation but not re-tested, so for now the feet need good grip
      (sticky soles, a floor that is not slippery).
    - **Voice & sound**: **Walk sound** on/off (a short sound with every footstep),
      volume, and a board that makes the duck say something in any of its moods.
    - **Ear antennas**: the ears' own idle wiggle.
    Nothing here runs while you steer the head with **Y**, during playback of a
    recording, or in a fall or get-up; a held trigger always gives you the ears.
  - **Walk** — action scale, gait offset and **steering trim** (all kept per policy),
    joint speed limit, stick ramp, the stability governor, and the **IMU trim** card.
    Steering trim: if the duck curves with only the forward stick, move it until it
    walks straight, then save.
  - **Safety** — soft landing (Off / Observe / Active) with a gauge of how far the duck
    leans, and the get-up.
  - **Health** — recorder (MARK, takes, download), late control steps, servo voltages.
  - **Ears** — antenna animation.
- **Head-puppet mode** — a **live camera view** plus **exposure, gain, brightness,
  contrast, saturation, sharpness and white-balance** controls.
- **Both modes** — ear-antenna **free animation** on/off and **ear-sync** on/off, and
  the **Gamepad** tab (below).

### 🎮 Gamepad tab — pair and reconnect without a terminal
**TUNE → Gamepad**, in walk and in head-puppet mode.

- **Your gamepads** lists the pads this duck knows, with **CONNECTED** or **NOT
  CONNECTED**. A known pad normally comes back by itself when you press its Xbox button.
  If it does not, tap **CONNECT** (the pad must be switched on).
- **DISCONNECT** drops the link. A pad that stays switched on may reconnect by itself.
- **FORGET** (tap twice) removes the pad from the duck. Use it for a pad you no longer
  use, or when a pad refuses to connect: forget it, then pair it again. That is also
  the fix after the pad was used with a console or another duck in between.
- **Add a gamepad:** switch the pad on, hold its small pair button on the top edge until
  the Xbox light blinks fast, tap **SEARCH FOR GAMEPADS** and pick it from the list. The
  search runs for 20 seconds. Other Bluetooth devices nearby are folded away below.

Pause the duck before you disconnect or forget the pad you are driving with. The
on-screen sticks keep working either way.

Two touches that make tuning easy:

- **ⓘ Tap-to-explain** — every control has a small **ⓘ**; tap the name to reveal what it
  does and what lower-vs-higher values change.
- **↺ Reset to defaults** — each section (walk / camera / antennas, and the IMU-trim
  card) has a reset button that restores the known-good defaults with one tap.

### 🎯 Joint offsets & IMU trim

Dial in each joint's zero by eye, with the duck standing in front of you. Open **TUNE →
JOINT OFFSETS & IMU TRIM** in Walk mode, or go straight to `http://<duck>:8080/offsets`.
Use it to refine the rough zeros from `find_soft_offsets.py`, not to replace them.

1. **Support the duck** with a stand or a hand.
2. Tap **HOLD STANCE**. The walk stops and the legs glide to the standing pose. Joints
   stay locked until then, on purpose: the duck is only worth judging in this pose.
3. Pick a step size (**0.002 / 0.01 / 0.05 rad**), then tap **− / +** or type a value. A
   change reaches the motor gently, however large it is. A dot marks every unsaved joint.
4. **Try it:** resume with **A** or on the Control page and walk. Unsaved values stay
   active until the next restart. Tap **HOLD STANCE** again to keep tuning.
5. Tap **SAVE** when you're happy. It writes only `joints_offsets`, after backing up
   `~/duck_config.json`. **REVERT** (two taps) glides back to the last saved values.

The same page tunes the **IMU trim** and shows the saved value next to the live one.

> **Always redo the IMU trim after changing joint offsets.** The offsets change how
> the duck stands, so an old trim no longer fits. On one of our ducks a trim that was
> about 1.5° off after re-zeroing made it fall backwards in turns; a fresh trim fixed it.

> Walk mode only. Head-puppet mode holds the legs at low stiffness, so they sag under the
> duck's weight and what you would judge isn't the stance it walks on.

Live offset tuning is based on a contribution by Gene Turnbow (SCIFI.radio).

---

## Sound feedback

When a speaker is enabled:

| Event | Sound |
|---|---|
| Recording **started** | spoken: "take recording started" (`happy1` on a duck without the clip) |
| Recording **stopped** / full | spoken: "take recording stopped" (`beep2` without the clip) |
| Playback **started** | `beep1` |
| Playback **stopped** (manual) | *(no sound)* |
| Fall detected | a worried phrase (`beep2` without the voice library) |
| Mode starting (foot press) | spoken: "walk mode" / "head puppet mode" |
| Walk started | a hello |
| Back on its feet after a get-up | a happy phrase |
| Every footstep | the walk sound (switch: TUNE → Animation → Walk sound) |
| Animations | now and then a matching phrase (switch: Voice joins in) |

---

## Cheat sheet

**Walk mode:** sticks = drive/turn · **A** = pause · **LB** = sprint · **D-pad ↑↓** =
cadence · **D-pad ←** (3 s) = record (pause first) · **D-pad →** = playback · **Y** =
head · **X** = scanner · **B** = sound · **RB + D-pad / Y** = balance trim.

**Head-puppet mode:** sticks = head · **D-pad ↑** = face tracking · **D-pad ←** (3 s) =
idle record · **D-pad →** = playback · **X** = scanner · **B** = sound · **LT/RT** =
antennas.

**Web UI:** join the "Openduck" Wi-Fi → `http://10.42.0.1:8080` (or any http page) →
Add to Home Screen. Tap **TUNE** for live sliders, **ⓘ** hints, and **↺** resets.
