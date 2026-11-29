"""
Everything the duck plays through its speaker.

  * Sound effects: the WAV files in assets/ (beeps, the "happy" jingles, whatever
    else an owner drops in). Played by file name: `play("beep1.wav")`.
  * The voice: categorised clips in assets/voice (see duck_voice.py). Asked for by
    category: `say("curious", now)`. A clip can also be played by its file name, so
    a recorded performance replays exactly what was heard.
  * Announcements: spoken clips for the operator in assets/announce, played only
    where the code asks for one by name: `announce("takerecording_started")`.
  * The walking sound: one short clip per footstep, `step(side)`, called when a foot
    touches down. Left and right differ slightly and each has a few takes.

Everything is loaded once at start, so playing costs the control loop nothing. No
call here raises: a duck without a working sound card walks on in silence
(`ok` is False then).

`play("say:<category>")` is the same as `say(category)`; it lets code that only
knows file names (recordings, the face-tracking greeting) use the voice.
"""
import os
import random
import time

try:
    from mini_bdx_runtime.duck_voice import DuckVoice, load_manifest, load_walk
except ImportError:  # flat import off the package (tests, diagnostic scripts)
    from duck_voice import DuckVoice, load_manifest, load_walk

VOICE_DIR = "voice"
# Spoken announcements for the operator ("take recording started"). They live in
# their own folder so that nothing random (the B button, the chatter) can ever pick a
# human voice: the duck itself only speaks droid.
ANNOUNCE_DIR = "announce"
# A footstep is this loud next to the voice (1 = as loud). It sounds two to four
# times a second, so it has to sit under everything else.
STEP_LEVEL = 0.45


def _clamp01(v, default=1.0):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    if not v == v:
        return default
    return min(1.0, max(0.0, v))


class Sounds:
    def __init__(self, volume=1.0, sound_directory="./", voice_directory=None, mixer=None,
                 rng=None):
        self.sounds = {}                   # effect file name -> loaded sound
        self._voice_clips = {}             # voice file name -> loaded sound
        self.ok = False
        self.volume = _clamp01(volume)
        self._mixer = mixer
        if self._mixer is None:
            try:
                import pygame
                self._mixer = pygame.mixer
            except Exception as e:  # noqa: BLE001
                print(f"[sound] no sound library: {e}")
        if self._mixer is not None:
            try:
                self._mixer.init()
            except Exception as e:  # noqa: BLE001
                print(f"[sound] could not open the speaker: {e}")
                self._mixer = None

        self._announce = {}                # announcement file name -> loaded sound
        if self._mixer is not None:
            self._load_dir(sound_directory, self.sounds)
            adir = os.path.join(sound_directory, ANNOUNCE_DIR)
            if os.path.isdir(adir):
                self._load_dir(adir, self._announce)
        if voice_directory is None:
            voice_directory = os.path.join(sound_directory, VOICE_DIR)
        categories = load_manifest(voice_directory) if self._mixer is not None else {}
        usable = {}
        for cat, takes in categories.items():
            kept = [(n, s) for n, s in takes if self._load(voice_directory, n, self._voice_clips)]
            if kept:
                usable[cat] = kept
        self.voice = DuckVoice(usable, self._play_voice_clip, rng=rng)
        self._steps = {}                   # kind -> loaded footstep sounds
        self._step_n = {}
        for kind, files in (load_walk(voice_directory) if self._mixer is not None else {}).items():
            loaded = {}
            for name in files:
                self._load(voice_directory, name, loaded)
            if loaded:
                self._steps[kind] = list(loaded.values())
        self.ok = bool(self.sounds or self._voice_clips)
        if self._mixer is not None:
            print(f"[sound] {len(self.sounds)} effects, {len(self._voice_clips)} voice clips "
                  f"in {len(usable)} categories, "
                  f"{sum(len(v) for v in self._steps.values())} footsteps")
        if not self.ok:
            print("[sound] nothing to play.")

    # --------------------------------------------------------------- loading ----
    def _load(self, directory, name, into):
        try:
            snd = self._mixer.Sound(os.path.join(directory, name))
            snd.set_volume(self.volume)
            into[name] = snd
            return True
        except Exception as e:  # noqa: BLE001
            print(f"[sound] could not load {name}: {e}")
            return False

    def _load_dir(self, directory, into):
        try:
            names = sorted(os.listdir(directory))
        except OSError:
            print(f"[sound] folder {directory} not found.")
            return
        for name in names:
            if name.endswith(".wav"):
                self._load(directory, name, into)

    # --------------------------------------------------------------- playing ----
    def _start(self, snd):
        try:
            snd.set_volume(self.volume)
            snd.play()
            return True
        except Exception as e:  # noqa: BLE001
            print(f"[sound] playback failed: {e}")
            return False

    def _play_voice_clip(self, name):
        snd = self._voice_clips.get(name)
        return self._start(snd) if snd is not None else False

    def play(self, sound_name):
        """Play an effect or a voice clip by file name, or "say:<category>".
        Returns True if something started. Unknown names are ignored."""
        if not isinstance(sound_name, str):
            return False
        if sound_name.startswith("say:"):
            return self.say(sound_name[4:], urgent=True) is not None
        snd = self.sounds.get(sound_name)
        if snd is None:
            snd = self._voice_clips.get(sound_name)
        if snd is None:
            return False
        return self._start(snd)

    def announce(self, name, fallback=None):
        """Play a spoken announcement for the operator (file name without ".wav").
        A duck without that clip plays `fallback` (an effect name) instead.
        Returns True if something played."""
        snd = self._announce.get(str(name) + ".wav")
        if snd is not None:
            return self._start(snd)
        return self.play(fallback) if fallback else False

    def say(self, category, now=None, urgent=False):
        """Say something of that category ("curious", "happy", ... or "*" for
        anything). Returns the clip's file name, or None if the duck stayed quiet."""
        return self.voice.say(category, time.time() if now is None else now, urgent=urgent)

    @property
    def has_steps(self):
        return bool(self._steps.get("step_left")) and bool(self._steps.get("step_right"))

    def step(self, side, turning=False):
        """One footstep: side 0 = left, 1 = right. `turning` plays the lighter step
        heard while the duck turns on the spot. Takes rotate, so two steps in a row
        never sound identical. Returns True if it played. Never raises."""
        kind = ("turn_" if turning else "step_") + ("right" if side else "left")
        takes = self._steps.get(kind) or self._steps.get("step_right" if side else "step_left")
        if not takes:
            return False
        n = self._step_n.get(kind, 0)
        self._step_n[kind] = n + 1
        try:
            snd = takes[n % len(takes)]
            snd.set_volume(self.volume * STEP_LEVEL)
            snd.play()
            return True
        except Exception:  # noqa: BLE001
            return False

    def play_random(self, now=None):
        """What the B button does: say anything; a duck without a voice library
        plays a random effect instead. Returns the name played, or None."""
        name = self.say("*", now, urgent=True)
        if name is None and self.sounds:
            name = random.choice(list(self.sounds.keys()))
            if not self.play(name):
                return None
        return name

    # kept for older callers
    def play_random_sound(self):
        self.play_random()

    def play_happy(self):
        if self.say("happy", urgent=True) is None:
            self.play("happy1.wav")

    def set_volume(self, volume):
        """Master volume 0..1, for everything that plays from now on and whatever is
        sounding right now."""
        self.volume = _clamp01(volume, self.volume)
        for snd in [s for takes in self._steps.values() for s in takes]:
            try:
                snd.set_volume(self.volume * STEP_LEVEL)
            except Exception:  # noqa: BLE001
                pass
        for snd in (list(self.sounds.values()) + list(self._voice_clips.values())
                    + list(self._announce.values())):
            try:
                snd.set_volume(self.volume)
            except Exception:  # noqa: BLE001
                pass

    def stop(self):
        try:
            if self._mixer is not None:
                self._mixer.stop()
        except Exception:  # noqa: BLE001
            pass

    def public(self):
        return {"ok": bool(self.ok), "volume": round(self.volume, 2),
                "voice": bool(self.voice.ok), "talk": bool(self.voice.enabled),
                "categories": sorted(self.voice.categories), "last": self.voice.last,
                "steps": self.has_steps}


# Example usage
if __name__ == "__main__":
    player = Sounds(1.0, "../assets/")
    for cat in ("hello", "curious", "happy", "notice"):
        print(cat, "->", player.say(cat, urgent=True))
        time.sleep(3)
