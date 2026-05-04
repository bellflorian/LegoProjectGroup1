# EV3 Roboterprogramm mit Linien- und Kantenerkennung

Diese Datei erklaert den Aufbau und Ablauf von `main.py`. Das Programm ist fuer einen LEGO Mindstorms EV3 mit Pybricks geschrieben. Der Roboter faehrt vorwaerts, erkennt links und rechts schwarze Linien und korrigiert seine Richtung. Zusaetzlich prueft ein vorne montierter EV3-Infrarotsensor, ob vor dem Roboter noch Boden vorhanden ist. Wenn der Sensor einen Wert ueber dem eingestellten Grenzwert misst, stoppt das Fahrprogramm sofort.

## Hardware

Die Hardware wird am Anfang von `main.py` eingerichtet:

```python
ev3 = EV3Brick()

left_motor = Motor(Port.A)
right_motor = Motor(Port.D)

right_sensor = ColorSensor(Port.S1)
left_sensor = LightSensor(Port.S4)
front_sensor = InfraredSensor(Port.S3)
```

Verwendete Anschluesse:

- Linker Motor: `Port.A`
- Rechter Motor: `Port.D`
- Rechter Farbsensor: `Port.S1`
- Vorderer Infrarotsensor: `Port.S3`
- Linker Lichtsensor: `Port.S4`

Der rechte Sensor ist ein EV3-`ColorSensor`, der linke Sensor ist ein NXT-`LightSensor`. Beide werden zur Linienerkennung verwendet. Der `InfraredSensor` vorne dient als Sicherheitsstop, damit der Roboter nicht vom Tisch faehrt.

## Einstellbare Parameter

Im Abschnitt `GLOBAL TUNING PARAMETERS` stehen alle wichtigen Werte, mit denen das Fahrverhalten angepasst wird.

`BASE_SPEED_SCALE` ist ein globaler Geschwindigkeitsfaktor. Alle Motor-Geschwindigkeiten werden mit diesem Wert multipliziert. Wenn dieser Wert groesser wird, faehrt der Roboter insgesamt schneller. Wenn er kleiner wird, wird alles langsamer.

`FORWARD_SPEED` ist die normale Vorwaertsgeschwindigkeit. Diese Geschwindigkeit wird in `drive_forward()` verwendet.

`REVERSE_SPEED`, `REVERSE_TIME_MS` und `SHARP_REVERSE_TIME_MS` steuern das Rueckwaertsfahren nach einer Linienerkennung. Bei normalen Korrekturen wird `REVERSE_TIME_MS` verwendet. Wenn kurz davor schon eine Linie erkannt wurde, wird die Situation als scharfe Kurve behandelt und `SHARP_REVERSE_TIME_MS` verwendet.

`TURN_SPEED`, `TURN_TIME_MS` und `SHARP_TURN_TIME_MS` steuern das Drehen. Auch hier gibt es normale und staerkere Korrekturen.

`EXIT_FORWARD_SPEED` und `EXIT_FORWARD_TIME_MS` sorgen dafuer, dass der Roboter nach einer Korrektur kurz wieder vorwaerts faehrt. Dadurch stabilisiert er seine Richtung, bevor die Sensoren wieder normal abgefragt werden.

`LEFT_BLACK_THRESHOLD` und `RIGHT_BLACK_THRESHOLD` sind die Grenzwerte fuer die Linienerkennung. Wenn der Messwert des linken Sensors kleiner oder gleich `LEFT_BLACK_THRESHOLD` ist, gilt links als schwarz. Beim rechten Sensor gilt dasselbe mit `RIGHT_BLACK_THRESHOLD`.

`IR_EDGE_THRESHOLD` ist der Grenzwert fuer den vorderen Infrarotsensor. Wenn `front_sensor.distance()` groesser als dieser Wert ist, stoppt der Roboter sofort. In diesem Programm ist der Wert auf `10` gesetzt:

```python
IR_EDGE_THRESHOLD = 10
```

Wichtig: Bei Pybricks liefert der EV3-Infrarotsensor mit `distance()` keinen exakten Zentimeterwert, sondern einen relativen Abstandswert. Trotzdem kann dieser Wert als Schwellwert verwendet und am echten Roboter getestet und angepasst werden.

`SHARP_CURVE_WINDOW_MS` legt fest, wie lange eine zweite Linienerkennung nach der letzten Korrektur noch als scharfe Kurve zaehlt.

`DETECTION_COOLDOWN_MS` ist eine kurze Pause nach einer Korrektur, damit der Roboter nicht mehrfach auf dieselbe Linie reagiert.

`LOOP_DELAY_MS` steuert, wie oft die Hauptschleife Sensoren abfragt. Je kleiner der Wert, desto schneller reagiert der Roboter.

## Config-Menue

Die Liste `CONFIG_ITEMS` bestimmt, welche Werte direkt am EV3 veraendert werden koennen:

```python
CONFIG_ITEMS = [
    ("BASE_SPEED_SCALE", "float", 0.05, 0.10, 3.00),
    ("FORWARD_SPEED", "int", 10, 50, 1200),
    ...
    ("IR_EDGE_THRESHOLD", "int", 1, 0, 100),
    ...
]
```

Jeder Eintrag besteht aus:

- Name der globalen Variable
- Datentyp: `int` oder `float`
- Schrittweite beim Veraendern
- Minimalwert
- Maximalwert

Das Config-Menue nutzt diese Liste automatisch. Dadurch muss ein neuer Parameter nur in `CONFIG_ITEMS` eingetragen werden, damit er im Menue sichtbar und einstellbar ist.

## Hilfsfunktionen

### `scale(value)`

```python
def scale(value):
    return int(value * BASE_SPEED_SCALE)
```

Diese Funktion rechnet jede Geschwindigkeit mit dem globalen Faktor `BASE_SPEED_SCALE` um. Dadurch muss nicht jede Geschwindigkeit einzeln angepasst werden.

### `left_black()` und `right_black()`

```python
def left_black():
    return left_sensor.reflection() <= LEFT_BLACK_THRESHOLD

def right_black():
    return right_sensor.reflection() <= RIGHT_BLACK_THRESHOLD
```

Diese Funktionen kapseln die Linienerkennung. Sie liefern `True`, wenn der jeweilige Sensor eine schwarze Linie erkennt.

### `edge_detected()`

```python
def edge_detected():
    return front_sensor.distance() > IR_EDGE_THRESHOLD
```

Diese Funktion prueft den vorderen Infrarotsensor. Wenn der gemessene Abstand groesser als der Grenzwert ist, wird angenommen, dass vor dem Roboter kein Boden mehr ist oder die Tischkante erreicht wurde.

### `stop_requested()`

```python
def stop_requested():
    return any_button_pressed() or edge_detected()
```

Diese Funktion fasst alle Stop-Bedingungen zusammen. Das Programm stoppt also entweder bei einem Tastendruck am EV3 oder wenn der Infrarotsensor eine Kante erkennt.

Der Vorteil ist, dass der Rest des Programms nicht wissen muss, warum gestoppt wird. Es fragt nur `stop_requested()` ab.

## Bewegungsfunktionen

`stop_robot()` stoppt beide Motoren:

```python
def stop_robot():
    left_motor.stop()
    right_motor.stop()
```

`drive_forward()` laesst beide Motoren mit der Vorwaertsgeschwindigkeit laufen:

```python
def drive_forward():
    left_motor.run(scale(FORWARD_SPEED))
    right_motor.run(scale(FORWARD_SPEED))
```

`backward(ms)`, `turn_left(ms)`, `turn_right(ms)` und `exit_forward(ms)` fuehren einzelne Bewegungen aus. Alle diese Funktionen verwenden `safe_wait(ms)`.

## Abbrechbares Warten mit `safe_wait(ms)`

`safe_wait(ms)` ist eine wichtige Sicherheitsfunktion:

```python
def safe_wait(ms):
    global time_since_last_correction_ms

    elapsed = 0
    while elapsed < ms:
        if stop_requested():
            stop_robot()
            return False
        wait(10)
        elapsed += 10
        time_since_last_correction_ms += 10
    return True
```

Statt einfach nur `wait(ms)` aufzurufen, wartet diese Funktion in kleinen 10-ms-Schritten. Nach jedem Schritt wird geprueft, ob gestoppt werden soll.

Dadurch kann der Roboter auch waehrend einer Rueckwaertsbewegung oder Drehung sofort abbrechen, wenn eine Taste gedrueckt wird oder der IR-Sensor eine Kante erkennt. Die Funktion gibt `False` zurueck, wenn abgebrochen wurde, und `True`, wenn die Zeit normal abgelaufen ist.

## Display und Menues

`draw_main_menu(index)` zeichnet das Hauptmenue mit den Eintraegen `START` und `CONFIG`.

`draw_config(index, start)` zeichnet das Konfigurationsmenue. Es zeigt immer drei Eintraege aus `CONFIG_ITEMS` an und markiert den aktuell ausgewaehlten Eintrag mit `>`.

`draw_angry_face()` zeichnet ein Gesicht am EV3-Display. Dieses Gesicht wird angezeigt, waehrend der Roboter faehrt.

## Hauptmenue

`main_menu()` zeigt das Startmenue:

- Mit `UP` und `DOWN` wird zwischen `START` und `CONFIG` gewechselt.
- Mit `CENTER` wird der aktuelle Eintrag ausgewaehlt.
- `START` startet die Fahrlogik.
- `CONFIG` oeffnet das Einstellungsmenue.

## Konfigurationsmenue

`config_menu()` erlaubt das Veraendern der Werte aus `CONFIG_ITEMS`:

- `UP` und `DOWN`: naechster oder vorheriger Parameter
- `LEFT`: Wert verringern
- `RIGHT`: Wert erhoehen
- `CENTER`: Menue verlassen

Die eigentliche Aenderung passiert in `adjust(...)`. Diese Funktion holt den aktuellen Wert ueber `globals()[name]`, veraendert ihn und begrenzt ihn auf Minimal- und Maximalwert.

## Linienkorrektur

Wenn der rechte Sensor eine Linie erkennt, wird `handle_right_line()` ausgefuehrt. Der Roboter:

1. wartet kurz abbrechbar,
2. faehrt rueckwaerts,
3. dreht nach links,
4. faehrt kurz vorwaerts,
5. setzt den Korrektur-Timer zurueck,
6. wartet kurz im Cooldown.

Wenn der linke Sensor eine Linie erkennt, macht `handle_left_line()` dasselbe in die andere Richtung. Der Roboter dreht dann nach rechts.

Ob eine normale oder scharfe Korrektur verwendet wird, entscheidet `sharp_curve()`:

```python
def sharp_curve():
    return time_since_last_correction_ms < SHARP_CURVE_WINDOW_MS
```

Wenn seit der letzten Korrektur nur wenig Zeit vergangen ist, wird angenommen, dass der Roboter in einer scharfen Kurve oder schwierigen Situation ist. Dann werden laengere Rueckwaerts- und Drehzeiten verwendet.

## Fahrlogik in `drive()`

`drive()` ist die zentrale Funktion fuer den Fahrbetrieb:

```python
def drive():
    global time_since_last_correction_ms
    time_since_last_correction_ms = 999999

    draw_angry_face()

    while True:
        if stop_requested():
            stop_robot()
            wait_release()
            return

        drive_forward()

        if stop_requested():
            stop_robot()
            wait_release()
            return

        if right_black():
            stop_robot()
            if not handle_right_line():
                wait_release()
                return

        elif left_black():
            stop_robot()
            if not handle_left_line():
                wait_release()
                return

        wait(LOOP_DELAY_MS)
        time_since_last_correction_ms += LOOP_DELAY_MS
```

Der Ablauf ist:

1. Der Korrektur-Timer wird auf einen grossen Startwert gesetzt.
2. Das Gesicht wird angezeigt.
3. In einer Endlosschleife wird zuerst geprueft, ob ein Stop angefordert wurde.
4. Der Roboter faehrt vorwaerts.
5. Direkt danach wird nochmals geprueft, ob gestoppt werden muss.
6. Wenn rechts schwarz erkannt wird, stoppt der Roboter und korrigiert nach links.
7. Wenn links schwarz erkannt wird, stoppt der Roboter und korrigiert nach rechts.
8. Danach wartet die Schleife kurz und zaehlt die Zeit seit der letzten Korrektur hoch.

Der IR-Sensor ist hier besonders wichtig: Weil `stop_requested()` sowohl vor als auch direkt nach `drive_forward()` geprueft wird und zusaetzlich in `safe_wait()` vorkommt, kann die Kantenerkennung in fast allen Bewegungsphasen abbrechen.

## Programmstart

Ganz unten befindet sich die Hauptschleife:

```python
while True:
    action = main_menu()

    if action == "START":
        drive()

    elif action == "CONFIG":
        config_menu()
```

Das Programm bleibt dauerhaft im Hauptmenue. Wenn `drive()` beendet wird, zum Beispiel durch Tastendruck oder IR-Kantenerkennung, kehrt das Programm wieder ins Hauptmenue zurueck. Dadurch kann der Roboter nach einem Stop neu gestartet oder konfiguriert werden.

