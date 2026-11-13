# =============================================================================
# main.py  -  STARTER for this week's lab: a Morse SEND / RECEIVE station
#
# What is given to you:
#   - the exception that picks the hardware layer (hal_pico on a Pico / Wokwi,
#     hal_pc on your PC)
#   - a short DEMO that shows how to use the photoresistor
#   - the station loop that asks "send or receive?" each round
#
# What YOU write (this is the lab):
#   - send_message(message)   week 9 you wrote how to send a word, now (week 10)extend to a whole message (add word gaps)
#   - receive()               week 10, read the photoresistor and decode the message
#
# =============================================================================

# NEW in WEEK 10 - replace the hal_pico import and hal_pc imports with this try/except. 
# It will pick the right one for you, and you can run the same code on a Pico or on your PC.
try:
    import hal_pico as hw
except ImportError:
    import hal_pc as hw

import morse_code
from morse_code import WORD_GAP_MS, DOT_MS, DASH_MS, SYMBOL_GAP_MS, LETTER_GAP_MS, encode_message

# =============================================================================
# WEEK9 Lab - you sent a word
# WEEK10 Lab - extend to send a whole message
# =============================================================================
def send_message(message):
    patterns = encode_message(message)

    for pattern in patterns:
        if pattern == ' ':
            hw.set_led_timed(False, WORD_GAP_MS - LETTER_GAP_MS)# this makes the word gap
        elif pattern == '?':
            print('?')
        else:
            for symbol in pattern:
                if symbol == '.':
                    hw.set_led_timed(True, DOT_MS)
                    hw.set_led_timed(False, SYMBOL_GAP_MS)
                elif symbol == '-':
                    hw.set_led_timed(True, DASH_MS)
                    hw.set_led_timed(False, SYMBOL_GAP_MS)

            hw.set_led_timed(False, LETTER_GAP_MS - SYMBOL_GAP_MS) # This makes the letter gap

# =============================================================================
# WEEK10 Lab - read the photo resistor and decode the message
# =============================================================================
def receive():
    # How many reads make one dot: 200 ms / 5 ms = 40 reads
    dot_reads = morse_code.DOT_MS // morse_code.SAMPLE_MS

    text = ""          # the decoded message so far
    pattern = ""       # the dots and dashes of the letter being built
    on_count = 0       # how many reads in a row the light has been ON
    off_count = 0      # how many reads in a row the light has been OFF

    while True:
        # STEP 1: receive the light signal from the photoresistor
        value = hw.read_u16()

        if value > 500:
            # The light is ON.
            # If it was dark just before, this read ends a gap, so check how long the gap was.
            if off_count >= dot_reads * 5:
                # long gap = word gap: finish the letter and add a space
                text = text + morse_code.decode_pattern(pattern) + " "
                pattern = ""
            elif off_count >= dot_reads * 2:
                # medium gap = letter gap: finish the letter
                text = text + morse_code.decode_pattern(pattern)
                pattern = ""
            # (a short gap is just the gap inside a letter, so do nothing)
            off_count = 0
            on_count = on_count + 1

        else:
            # The light is OFF.
            # If it was on just before, the light just ended, so STEP 2: turn it into a dot or dash.
            if on_count >= dot_reads * 2:
                pattern = pattern + "-"
            elif on_count > 0:
                pattern = pattern + "."
            on_count = 0
            off_count = off_count + 1

            # Dark for longer than any normal gap = the message is over
            if off_count >= dot_reads * 10 and (text != "" or pattern != ""):
                break

        hw.sleep_ms(morse_code.SAMPLE_MS)    # keep the sampling rate steady

    # STEPS 3 and 4: look the last letter up in the dictionary (decode_pattern does this)
    if pattern != "":
        text = text + morse_code.decode_pattern(pattern)

    # STEP 5: return the text (the station loop prints it as "you received:")
    return text


# =============================================================================
# THE MORSE CODE STATION  (given - this is how your two functions get used)
# =============================================================================
print("Board:", hw.board_info())
print("Morse station. Choose a mode each round.")

while True:
    mode = input("\n[s]end or [r]eceive? (blank to quit) ")
    mode = mode.strip().lower()
    if mode == "":
        break

    if mode == "s" or mode == "send":
        message = input("  message to SEND: ")
        message = message.strip().upper()
        if message != "":
            send_message(message)             # <-- your function flashes the LED

    elif mode == "r" or mode == "receive":
        message = input("  message being sent to you: ")
        message = message.strip().upper()
        if message != "":
            hw.play(message)                  # fake sensor: make it "see" this message
            decoded = receive()               # <-- your function reads + decodes
            print("  you received:", decoded)

    else:
        print("  please type s or r")

print("done.")
