# =============================================================================
# hal_pc.py  -  the PC version of the hardware (the "emulator")
#
# There are no real pins on your PC, so this file PRETENDS:
#   - the LED just prints "[LED] ON" / "[LED] OFF"
#   - the photoresistor reads the fake sensor engine (photoresistor.py)
#
# NEW THIS WEEK:
#   - the fake sensor FOLLOWS the LED, so turning the LED off/on lets you
#     measure "dark" and "lit" during calibration.
#   - is_lit() uses HYSTERESIS so noise near the line cannot make it chatter:
#       set_threshold(v)      one line  (fine when the signal is clean)
#       set_band(low, high)   two lines with a gap (robust against noise)
#
# hal_pico.py has these SAME function names for the real Pico, so the SAME
# program runs in both places without changing a line.
# =============================================================================

import time
import photoresistor      # the fake photoresistor engine

# Your calibrated on/off lines live here. 0 means NOT CALIBRATED yet.
_OFF_LINE = 0             # turn OFF below this
_ON_LINE = 0             # turn ON above this
_is_on = False           # the current remembered state (for hysteresis)


# --- LED ---------------------------------------------------------------------
def set_led(on):
    if on:
        print("[LED] ON")
    else:
        print("[LED] OFF")
    photoresistor.set_led(on)      # emulator: the fake sensor follows the LED


def sleep_ms(ms):
    time.sleep(ms / 1000.0)


def set_led_timed(on, ms):
    set_led(on)
    print("[LED] TIMED for", ms, "ms")
    sleep_ms(ms)


def now_ms():
    return int(time.monotonic() * 1000)


def elapsed_ms(since):
    return now_ms() - since


def board_info():
    return "PC emulator (hal_pc)"


# --- photoresistor (there is no real ADC on a PC, so we use the fake one) -----
def read_u16():
    return photoresistor.read()      # the latest value from the fake sensor


def play(message):
    # Test helper: make the photoresistor "see" this message, as if a real sender
    # were blinking it at you.
    global _is_on
    _is_on = False
    photoresistor.play(message)


# --- calibration: turn a noisy number into a clean on/off --------------------
# is_lit() REMEMBERS whether the light is on. It turns ON only when the reading
# rises above the ON line, and OFF only when it falls below the OFF line. Between
# the two lines it HOLDS - so a little noise near one line cannot flip it.
def set_threshold(value):
    # One line: ON above it, OFF below it. Simple, but chatters if the signal is
    # noisy right at the line.
    set_band(value, value)


def set_band(low, high):
    # Two lines with a gap (hysteresis): OFF below low, ON above high, hold in
    # between. Make the gap bigger than the noise and chatter disappears.
    global _OFF_LINE, _ON_LINE, _is_on
    _OFF_LINE = low
    _ON_LINE = high
    _is_on = False


def is_lit():
    global _is_on
    value = read_u16()
    if _is_on:
        if value < _OFF_LINE:
            _is_on = False
    else:
        if value > _ON_LINE:
            _is_on = True
    return _is_on
