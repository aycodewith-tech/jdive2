"""Unit test: the Record button sends by itself when the talking stops.

No microphone needed — a fake speech session feeds partial text into the real
PttEngine, and the real auto-stop watchdog has to end the recording.

usage: python3 tools_dev/verify_voice_autosend.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.getcwd())
from platforms.macos import ptt as P                                    # noqa: E402

rep, fail = {}, []

# speed the test up — same code path, shorter clock
P.AUTO_SILENCE_AFTER_TEXT = 0.6
P.AUTO_SILENCE_NO_TEXT = 1.2
P.AUTO_RECORD_MAX = 6.0


class FakeSession:
    def __init__(self, text="hello world"):
        self.text = text
        self.stopped = False

    def stop(self, timeout=6.0):
        self.stopped = True
        return self.text


def make_engine(settings=None):
    s = {"ptt_auto_stop": True, "ptt_auto_send": True, "ptt_enabled": True}
    if settings:
        s.update(settings)
    return P.PttEngine(settings_getter=lambda: s)


def arm(eng, text="hello world"):
    eng._session = FakeSession(text)
    eng.recording = True
    eng.state_name = "recording"
    eng._last_voice_at = time.time()
    eng._auto_stop_gen += 1
    return eng._auto_stop_gen


# ── 1 · words arrive, then the user stops → it closes and finalises ────────
eng = make_engine()
gen = arm(eng)
t0 = time.time()
import threading                                                        # noqa: E402
th = threading.Thread(target=eng._auto_stop_watch, args=(gen,), daemon=True)
th.start()
time.sleep(0.25)
eng._on_partial("hello")
time.sleep(0.25)
eng._on_partial("hello world")          # each partial resets the pause clock
th.join(timeout=5)
dt = round(time.time() - t0, 2)
rep["after_speech"] = {"stopped": not eng.recording, "text": eng.last_text,
                       "final_seq": eng.final_seq, "seconds": dt}
if eng.recording:
    fail.append("the recording did not end by itself after the speech stopped")
if eng.last_text != "hello world":
    fail.append("the heard text was lost: %r" % eng.last_text)
if eng.final_seq < 1:
    fail.append("final_seq did not bump — the page would never send the message")
if dt < P.AUTO_SILENCE_AFTER_TEXT:
    fail.append("it stopped while the user was still talking (%.2fs)" % dt)

# ── 2 · nothing was said → the microphone closes instead of recording air ──
eng2 = make_engine()
gen2 = arm(eng2, text="")          # a silent room: the recogniser returns nothing
t0 = time.time()
eng2._auto_stop_watch(gen2)
dt2 = round(time.time() - t0, 2)
rep["silence"] = {"stopped": not eng2.recording, "text": eng2.last_text, "seconds": dt2}
if eng2.recording:
    fail.append("an empty recording never closed")
if eng2.last_text:
    fail.append("an empty recording produced text: %r" % eng2.last_text)

# ── 3 · Stop (cancel) must NOT finalise — nothing is sent ─────────────────
eng3 = make_engine()
arm(eng3)
before = eng3.final_seq
out = eng3.stop_recording(cancel=True)
rep["cancel"] = {"final_seq": eng3.final_seq, "before": before, "ok": out.get("ok")}
if eng3.final_seq != before:
    fail.append("cancelling still bumped final_seq — Stop would have sent a message")

# ── 4 · the switch can turn it off ────────────────────────────────────────
eng4 = make_engine({"ptt_auto_stop": False})
rep["switch"] = eng4.settings()
if eng4.settings().get("ptt_auto_stop") is not False:
    fail.append("ptt_auto_stop is not honoured in settings()")

# ── 5 · hold-to-talk (a held key) is NOT auto-stopped ─────────────────────
src = open("platforms/macos/ptt.py", encoding="utf-8").read()
rep["hold_to_talk_untouched"] = 'if source == "notch" and s.get("ptt_auto_stop", True):' in src
if not rep["hold_to_talk_untouched"]:
    fail.append("the watchdog is not limited to tapped (notch) recordings")

rep["FAIL"] = fail
print(json.dumps(rep, indent=1))
sys.exit(1 if fail else 0)
