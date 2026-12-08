# =============================================================================
# hal_pico.py  -  the REAL hardware version, for the Pico 2 (on Wokwi or a board)
#
# Same function names as hal_pc.py, so the SAME program runs here without any
# change. This file is the only place that knows about real pins.
# =============================================================================

from machine import Pin, ADC
import time
import photoresistor      # the fake photoresistor engine (used until USE_REAL)

# Flip to True once a REAL photoresistor is wired to GP26. Nothing else in your
# program changes - read_u16() keeps working the same way.
USE_REAL = False

# --- Pins --------------------------------------------------------------------
ONBOARD_LED_PIN = 25           # the Pico 2's built-in LED (no wiring needed)
TX_LED_PIN      = 25           # the LED we TRANSMIT on
LDR_ADC_PIN     = 26           # ADC0 - wire the photoresistor's AO pin here

# Your calibrated on/off lines live here. 0 means NOT CALIBRATED yet.
_OFF_LINE = 0
_ON_LINE = 0
_is_on = False

hwLED = Pin(TX_LED_PIN, Pin.OUT)
hwPR = ADC(Pin(LDR_ADC_PIN))


def set_led(on):
    if on:
        hwLED.value(1)
    else:
        hwLED.value(0)
    if not USE_REAL:
        photoresistor.set_led(on)    # fake-sensor mode: it follows the LED


def sleep_ms(ms):
    time.sleep_ms(ms)


def set_led_timed(on, ms):
    set_led(on)
    time.sleep_ms(ms)


def now_ms():
    return time.ticks_ms()


def elapsed_ms(since):
    # ticks_diff handles the timer wrapping around; use it instead of a - b.
    return time.ticks_diff(time.ticks_ms(), since)


def board_info():
    return "Raspberry Pi Pico 2 (hal_pico)"


# --- photoresistor -----------------------------------------------------------
def read_u16():
    if USE_REAL:
        return hwPR.read_u16()       # the REAL photoresistor on GP26 (ADC0)
    else:
        return photoresistor.read()  # the fake sensor (no wiring needed)


def play(message):
    # With the fake sensor, make it "see" this message. On real hardware the
    # light comes from a real sender, so there is nothing to play.
    global _is_on
    _is_on = False
    if not USE_REAL:
        photoresistor.play(message)


# --- calibration: turn a noisy number into a clean on/off --------------------
# is_lit() REMEMBERS whether the light is on. ON only above the ON line, OFF only
# below the OFF line, HOLD between - so noise near one line cannot make it chatter.
def set_threshold(value):
    set_band(value, value)           # one line (simple; chatters if noisy)


def set_band(low, high):
    # Two lines with a gap (hysteresis). Make the gap bigger than the noise.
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
