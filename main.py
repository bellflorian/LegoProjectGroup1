#!/usr/bin/env pybricks-micropython
import json
from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor, ColorSensor
from pybricks.nxtdevices import LightSensor
from pybricks.parameters import Port, Button
from pybricks.tools import wait

# =========================================================
# HARDWARE SETUP
# =========================================================
ev3 = EV3Brick()

left_motor = Motor(Port.A)
right_motor = Motor(Port.D)

right_sensor = ColorSensor(Port.S1)
left_sensor = LightSensor(Port.S4)

# =========================================================
# GLOBAL TUNING PARAMETERS
# =========================================================

BASE_SPEED_SCALE = 1.00
# Global multiplier for all motor speeds.

FORWARD_SPEED = 280
# Reliable straight speed for cruising between the two black borders.

LEFT_BLACK_THRESHOLD = 40
RIGHT_BLACK_THRESHOLD = 25
# Thresholds kept from the earlier calibration.

CLEAR_CONFIRM_COUNT = 2
# How many white readings are required before a hard turn is considered finished.

OPPOSITE_CONFIRM_COUNT = 2
# How many opposite black hits are required before switching turn direction.

TURN_OUTER_SPEED = 320
# Faster outer wheel speed while escaping from a border.

TURN_INNER_SPEED = -160
# Reverse inner wheel speed for a tight hook turn.

TURN_BOOST_OUTER_SPEED = 360
# Stronger outer wheel speed for the first moment of a sharp turn.

TURN_BOOST_INNER_SPEED = -260
# Stronger reverse inner wheel speed for the first moment of a sharp turn.

TURN_BOOST_STEPS = 4
# How long the stronger initial turn boost stays active.

EXIT_OUTER_SPEED = 280
# Outer wheel speed for the short follow-through arc after the border is cleared.

EXIT_INNER_SPEED = 100
# Inner wheel speed for the short follow-through arc after the border is cleared.

EXIT_STEPS = 8
# How long the follow-through arc remains active after clearing a border.

BOTH_BLACK_SPEED = 140
# Safety speed if both sensors suddenly see black at the same time.

LOOP_DELAY_MS = 10
# Fast loop for responsive border detection.

# =========================================================
# STATE
# =========================================================

CONFIG_FILE = "config.json"

# =========================================================
# CONFIG MENU
# =========================================================

CONFIG_ITEMS = [
    ("BASE_SPEED_SCALE", "float", 0.05, 0.10, 3.00),
    ("FORWARD_SPEED", "int", 10, 80, 600),
    ("LEFT_BLACK_THRESHOLD", "int", 1, 0, 100),
    ("RIGHT_BLACK_THRESHOLD", "int", 1, 0, 100),
    ("CLEAR_CONFIRM_COUNT", "int", 1, 1, 8),
    ("OPPOSITE_CONFIRM_COUNT", "int", 1, 1, 8),
    ("TURN_OUTER_SPEED", "int", 10, 50, 700),
    ("TURN_INNER_SPEED", "int", 10, -400, 200),
    ("TURN_BOOST_OUTER_SPEED", "int", 10, 50, 800),
    ("TURN_BOOST_INNER_SPEED", "int", 10, -500, 200),
    ("TURN_BOOST_STEPS", "int", 1, 0, 20),
    ("EXIT_OUTER_SPEED", "int", 10, 50, 700),
    ("EXIT_INNER_SPEED", "int", 10, -100, 400),
    ("EXIT_STEPS", "int", 1, 0, 30),
    ("BOTH_BLACK_SPEED", "int", 10, 50, 400),
    ("LOOP_DELAY_MS", "int", 1, 5, 100),
]

# =========================================================
# HELPERS
# =========================================================

def get_config_dict():
    data = {}

    for name, _, _, _, _ in CONFIG_ITEMS:
        data[name] = globals()[name]

    return data

def save_config():
    with open(CONFIG_FILE, "w") as config_file:
        json.dump(get_config_dict(), config_file)

def apply_config_value(name, value_type, value):
    if value_type == "float":
        globals()[name] = round(float(value), 2)
    else:
        globals()[name] = int(value)

def load_config():
    try:
        with open(CONFIG_FILE, "r") as config_file:
            config = json.load(config_file)
    except (OSError, ValueError):
        save_config()
        return

    for name, value_type, _, min_value, max_value in CONFIG_ITEMS:
        if name not in config:
            continue

        value = config[name]
        value = max(min_value, min(max_value, value))
        apply_config_value(name, value_type, value)

    save_config()

def scale(value):
    return int(value * BASE_SPEED_SCALE)

def any_button_pressed():
    return len(ev3.buttons.pressed()) > 0

def stop_requested():
    return any_button_pressed()

def stop_robot():
    left_motor.stop()
    right_motor.stop()

def wait_release():
    while ev3.buttons.pressed():
        wait(20)

def adjust(name, value_type, step, min_value, max_value, direction):
    value = globals()[name]
    value += step * direction
    value = max(min_value, min(max_value, value))
    apply_config_value(name, value_type, value)
    save_config()

def set_drive(left_speed, right_speed):
    left_motor.run(scale(left_speed))
    right_motor.run(scale(right_speed))

def left_black():
    return left_sensor.reflection() <= LEFT_BLACK_THRESHOLD

def right_black():
    return right_sensor.reflection() <= RIGHT_BLACK_THRESHOLD

def start_turn_away_from_left():
    return "TURN_RIGHT"

def start_turn_away_from_right():
    return "TURN_LEFT"

def turn_speeds(mode):
    if mode == "BOOST_RIGHT":
        return TURN_BOOST_OUTER_SPEED, TURN_BOOST_INNER_SPEED
    if mode == "BOOST_LEFT":
        return TURN_BOOST_INNER_SPEED, TURN_BOOST_OUTER_SPEED
    if mode == "TURN_RIGHT":
        return TURN_OUTER_SPEED, TURN_INNER_SPEED
    return TURN_INNER_SPEED, TURN_OUTER_SPEED

def exit_speeds(mode):
    if mode == "EXIT_RIGHT":
        return EXIT_OUTER_SPEED, EXIT_INNER_SPEED
    return EXIT_INNER_SPEED, EXIT_OUTER_SPEED

# =========================================================
# DISPLAY
# =========================================================

def draw_main_menu(index):
    entries = ["START", "CONFIG"]

    ev3.screen.clear()
    ev3.screen.draw_text(10, 10, "MAIN MENU")

    for i, entry in enumerate(entries):
        prefix = ">" if i == index else " "
        ev3.screen.draw_text(10, 30 + i * 20, prefix + " " + entry)

def draw_config(index, start):
    ev3.screen.clear()
    ev3.screen.draw_text(0, 0, "CONFIG")

    visible = 3
    row_height = 40

    for i in range(visible):
        j = start + i
        if j >= len(CONFIG_ITEMS):
            break

        name = CONFIG_ITEMS[j][0]
        prefix = ">" if j == index else " "
        y = 15 + i * row_height

        ev3.screen.draw_text(0, y, prefix + name)
        ev3.screen.draw_text(10, y + 15, str(globals()[name]))

def draw_angry_face():
    ev3.screen.clear()

    for i in range(6):
        ev3.screen.draw_line(20, 25 + i, 80, 15 + i)
        ev3.screen.draw_line(160, 25 + i, 100, 15 + i)

    for y in range(40, 65):
        ev3.screen.draw_line(30, y, 80, y)

    for y in range(40, 65):
        ev3.screen.draw_line(100, y, 150, y)

    for y in range(48, 58):
        ev3.screen.draw_line(50, y, 60, y)
        ev3.screen.draw_line(120, y, 130, y)

    for i in range(6):
        ev3.screen.draw_line(30, 100 + i, 60, 90 + i)
        ev3.screen.draw_line(60, 90 + i, 90, 100 + i)
        ev3.screen.draw_line(90, 100 + i, 120, 90 + i)
        ev3.screen.draw_line(120, 90 + i, 150, 100 + i)

# =========================================================
# MENUS
# =========================================================

def main_menu():
    index = 0
    entries = ["START", "CONFIG"]

    while True:
        draw_main_menu(index)
        pressed = ev3.buttons.pressed()

        if Button.UP in pressed:
            index = (index - 1) % len(entries)
            wait_release()

        elif Button.DOWN in pressed:
            index = (index + 1) % len(entries)
            wait_release()

        elif Button.CENTER in pressed:
            wait_release()
            return entries[index]

        wait(100)

def config_menu():
    index = 0

    while True:
        start = max(0, index - 2)
        draw_config(index, start)

        pressed = ev3.buttons.pressed()

        if Button.UP in pressed:
            index = (index - 1) % len(CONFIG_ITEMS)
            wait_release()

        elif Button.DOWN in pressed:
            index = (index + 1) % len(CONFIG_ITEMS)
            wait_release()

        elif Button.LEFT in pressed:
            name, value_type, step, min_value, max_value = CONFIG_ITEMS[index]
            adjust(name, value_type, step, min_value, max_value, -1)
            wait_release()

        elif Button.RIGHT in pressed:
            name, value_type, step, min_value, max_value = CONFIG_ITEMS[index]
            adjust(name, value_type, step, min_value, max_value, 1)
            wait_release()

        elif Button.CENTER in pressed:
            wait_release()
            return

        wait(100)

# =========================================================
# DRIVE LOGIC
# =========================================================

def drive():
    mode = "CRUISE"
    exit_steps_left = 0
    turn_boost_steps_left = 0
    clear_count = 0
    opposite_count = 0

    draw_angry_face()

    while True:
        if stop_requested():
            stop_robot()
            wait_release()
            return

        left_on_black = left_black()
        right_on_black = right_black()

        if mode == "CRUISE":
            if left_on_black and not right_on_black:
                mode = start_turn_away_from_left()
                turn_boost_steps_left = TURN_BOOST_STEPS
                clear_count = 0
                opposite_count = 0
            elif right_on_black and not left_on_black:
                mode = start_turn_away_from_right()
                turn_boost_steps_left = TURN_BOOST_STEPS
                clear_count = 0
                opposite_count = 0
            elif left_on_black and right_on_black:
                set_drive(BOTH_BLACK_SPEED, BOTH_BLACK_SPEED)
                wait(LOOP_DELAY_MS)
                continue
            else:
                set_drive(FORWARD_SPEED, FORWARD_SPEED)
                wait(LOOP_DELAY_MS)
                continue

        if mode == "TURN_RIGHT":
            if left_on_black:
                clear_count = 0
            else:
                clear_count += 1

            if right_on_black:
                opposite_count += 1
            else:
                opposite_count = 0

            if opposite_count >= OPPOSITE_CONFIRM_COUNT:
                mode = "TURN_LEFT"
                turn_boost_steps_left = TURN_BOOST_STEPS
                clear_count = 0
                opposite_count = 0
            elif clear_count >= CLEAR_CONFIRM_COUNT:
                mode = "EXIT_RIGHT"
                exit_steps_left = EXIT_STEPS

            if turn_boost_steps_left > 0:
                left_speed, right_speed = turn_speeds("BOOST_RIGHT")
                turn_boost_steps_left -= 1
            else:
                left_speed, right_speed = turn_speeds("TURN_RIGHT")
            set_drive(left_speed, right_speed)
            wait(LOOP_DELAY_MS)
            continue

        if mode == "TURN_LEFT":
            if right_on_black:
                clear_count = 0
            else:
                clear_count += 1

            if left_on_black:
                opposite_count += 1
            else:
                opposite_count = 0

            if opposite_count >= OPPOSITE_CONFIRM_COUNT:
                mode = "TURN_RIGHT"
                turn_boost_steps_left = TURN_BOOST_STEPS
                clear_count = 0
                opposite_count = 0
            elif clear_count >= CLEAR_CONFIRM_COUNT:
                mode = "EXIT_LEFT"
                exit_steps_left = EXIT_STEPS

            if turn_boost_steps_left > 0:
                left_speed, right_speed = turn_speeds("BOOST_LEFT")
                turn_boost_steps_left -= 1
            else:
                left_speed, right_speed = turn_speeds("TURN_LEFT")
            set_drive(left_speed, right_speed)
            wait(LOOP_DELAY_MS)
            continue

        if mode == "EXIT_RIGHT":
            left_speed, right_speed = exit_speeds("EXIT_RIGHT")
            set_drive(left_speed, right_speed)
            exit_steps_left -= 1

            if left_on_black:
                mode = "TURN_RIGHT"
                turn_boost_steps_left = TURN_BOOST_STEPS
                clear_count = 0
                opposite_count = 0
            elif exit_steps_left <= 0:
                mode = "CRUISE"

            wait(LOOP_DELAY_MS)
            continue

        if mode == "EXIT_LEFT":
            left_speed, right_speed = exit_speeds("EXIT_LEFT")
            set_drive(left_speed, right_speed)
            exit_steps_left -= 1

            if right_on_black:
                mode = "TURN_LEFT"
                turn_boost_steps_left = TURN_BOOST_STEPS
                clear_count = 0
                opposite_count = 0
            elif exit_steps_left <= 0:
                mode = "CRUISE"

            wait(LOOP_DELAY_MS)

# =========================================================
# MAIN LOOP
# =========================================================

load_config()

while True:
    action = main_menu()

    if action == "START":
        drive()

    elif action == "CONFIG":
        config_menu()
