# =============================================================================
# photoresistor.py  -  the FAKE photoresistor ENGINE (the HAL uses this for you)
#
# You do NOT use this file directly. The HAL calls it. In your program you just
# talk to the hardware layer:
#
#     value = hw.read_u16()   # read the light level, like any ADC pin
#     hw.play("SOS")          # make the fake sensor "see" a message (receive test)
#
# NEW THIS WEEK - the signal is now REALISTIC, like a real photoresistor:
#   * a DARK floor above zero (ambient light), and a LIT level - and the two
#     levels are DIFFERENT EVERY RUN, so you cannot hard-code a threshold.
#   * NOISE on every read (the number jitters).
#   * a RAMP: when the light changes the reading slides toward the new level
#     instead of jumping, so a very fast dot never reaches full brightness.
# That is why you must CALIBRATE: measure dark and lit, then pick a threshold in
# the gap between them.
#
# TWO FLAGS:
#   NOISY = True   realistic signal (this week). False = clean 100/900 squares.
#   STEP_MODE      only affects a PLAYED message: one sample per read, for the
#                  debugger. (Calibration follows the LED on the real clock.)
# =============================================================================

NOISY = True          # True = realistic (noisy, ramped); False = clean squares
STEP_MODE = False     # True = one sample per read of a PLAYED message (debugger)

# Realism knobs (used only when NOISY). NOISE is the one the lab turns up in Part B.
NOISE = 10            # reading jitters by about +/- this much. Part B: raise to 28.
TAU = 70.0            # ramp time constant, ms (how slowly the reading catches up)

import time
import math
import random
import morse_code

# A millisecond clock that works on both the PC and MicroPython (Pico / Wokwi).
try:
    _ticks = time.ticks_ms            # MicroPython
    _diff = time.ticks_diff
except AttributeError:
    def _ticks():                     # the PC
        return int(time.monotonic() * 1000)
    def _diff(a, b):
        return a - b

# --- the dark and lit levels (DIFFERENT EACH RUN when NOISY) ------------------
if NOISY:
    # The whole room is brighter or darker EACH RUN, so the dark floor and the
    # lit level both shift together. A hard-coded threshold like 500 cannot work
    # across runs - you have to MEASURE this run's dark and lit and split them.
    _ambient = random.randint(80, 520)
    DARK = _ambient                               # the dark floor this run
    LIT = min(_ambient + random.randint(320, 420), 980)   # how bright "on" reads
else:
    DARK = 100
    LIT = 900

# --- the sensor's source: it either FOLLOWS the LED, or PLAYS a message -------
_mode = "led"         # "led" = follow the LED (for calibration); "message" = play
_led_on = False       # current LED state (led mode)
_edge_t = 0           # when the LED last changed
_edge_v = float(DARK) # the true level at that change (for the ramp)

# message-mode state
_signal = []
_bounds = []          # (start_ms, end_ms, target_level, level_at_start)
_total = 0
_start = 0
_virtual = 0
_end_v = float(DARK)


def _target(on):
    return LIT if on else DARK


def _ramp(v_start, target, dt):
    # Where the reading has slid to, dt ms after starting at v_start heading to
    # target. With no ramp (clean mode) it is just the target.
    if not NOISY or TAU <= 0:
        return float(target)
    if dt < 0:
        dt = 0
    return target + (v_start - target) * math.exp(-dt / TAU)


def _noisy(value):
    if NOISY:
        value = value + random.uniform(-NOISE, NOISE)
    value = int(value)
    if value < 0:
        value = 0
    return value


# --- LED-follow mode (this is what makes CALIBRATION possible) ----------------
def set_led(on):
    # The emulator makes the fake sensor follow your own LED, so that turning the
    # LED off and on lets you measure "dark" and "lit". On a real board the light
    # does this for real; here we fake it. (Called for you by the HAL.)
    global _led_on, _edge_t, _edge_v, _mode
    now = _ticks()
    _edge_v = _level_led(now)      # capture where the ramp is right now...
    _edge_t = now                  # ...then start a new ramp toward the new level
    _led_on = on
    _mode = "led"


def _level_led(now):
    return _ramp(_edge_v, _target(_led_on), _diff(now, _edge_t))


# --- message mode (what you read when someone SENDS you a message) ------------
def build_signal(message):
    # Turn the message into a list of (is_on, how_many_ms) pieces. Gaps go
    # BETWEEN the parts, each already at its correct length.
    signal = []
    words = message.split(" ")
    for w in range(len(words)):
        if w > 0:
            signal.append((False, morse_code.WORD_GAP_MS))
        patterns = morse_code.encode_message(words[w])
        for p in range(len(patterns)):
            if p > 0:
                signal.append((False, morse_code.LETTER_GAP_MS))
            pattern = patterns[p]
            for s in range(len(pattern)):
                if s > 0:
                    signal.append((False, morse_code.SYMBOL_GAP_MS))
                if pattern[s] == ".":
                    signal.append((True, morse_code.DOT_MS))
                else:
                    signal.append((True, morse_code.DASH_MS))
    return signal


def play(message):
    # Load a message and start "playing" it from the beginning.
    global _mode, _signal, _bounds, _total, _start, _virtual, _end_v
    _mode = "message"
    _signal = build_signal(message)
    _bounds = []
    v = float(DARK)
    t = 0
    for on, ms in _signal:
        tgt = _target(on)
        _bounds.append((t, t + ms, tgt, v))
        v = _ramp(v, tgt, ms)          # level reached by the end of this piece
        t = t + ms
    _total = t
    _end_v = v
    _start = _ticks()
    _virtual = 0


def _advance():
    # STEP mode: hand back the current spot, then step forward one sample.
    global _virtual
    here = _virtual
    _virtual = _virtual + morse_code.SAMPLE_MS
    return here


def _level_message(elapsed):
    if elapsed >= _total:
        return _ramp(_end_v, DARK, elapsed - _total)   # gone quiet, decays to dark
    for start, end, tgt, v0 in _bounds:
        if elapsed < end:
            return _ramp(v0, tgt, elapsed - start)
    return float(DARK)


# --- the one call the HAL makes to read the light ----------------------------
def read():
    if _mode == "message":
        if STEP_MODE:
            elapsed = _advance()
        else:
            elapsed = _diff(_ticks(), _start)
        return _noisy(_level_message(elapsed))
    else:
        return _noisy(_level_led(_ticks()))
