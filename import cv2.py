
# Bibliotheken
import cv2
import math
import os
import serial
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

# zoek het model in de map van mijn programma
# __file__           = dit Python-bestand
# os.path.abspath    = het volledige pad naar dit bestand
# os.path.dirname    = alleen de map waarin het staat
# os.chdir           = maak van die map de werkmap
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# handherkenning, instellingen: welk modelbestand moet gebruikt worden?
opties = vision.HandLandmarkerOptions(BaseOptions("hand_landmarker.task"))

# Maak de detector met die instellingen
detector = vision.HandLandmarker.create_from_options(opties)

camera = cv2.VideoCapture(0)
try:
    arduino = serial.Serial("COM8", 9600)
except serial.SerialException:
    print("Kan geen verbinding maken met Arduino")

#Klasse
class Vinger:
    def __init__(self, naam, open_code, dicht_code):
        self.naam = naam
        self.open_code = open_code
        self.dicht_code = dicht_code

    def beweeg(self, stand):
        if stand == "open":
            arduino.write(self.open_code)
        else:
            arduino.write(self.dicht_code)

# Afgeleide klasse
class SlimmeVinger(Vinger):
    def beweeg(self, stand):
        print(self.naam + " beweegt naar " + stand)
        super().beweeg(stand)

# Maak de vijf vingers aan
duim = SlimmeVinger("Duim", b"1", b"0")
wijsvinger = SlimmeVinger("Wijsvinger", b"3", b"2")
middelvinger = SlimmeVinger("Middelvinger", b"5", b"4")
ringvinger = SlimmeVinger("Ringvinger", b"7", b"6")
pink = SlimmeVinger("Pink", b"9", b"8")

# De hand heeft 21 punten (0 - 20)
verbindingen = [
    # Duim
    (0, 1), (1, 2), (2, 3), (3, 4),
    # Wijsvinger
    (0, 5), (5, 6), (6, 7), (7, 8),
    # Middelvinger
    (0, 9), (9, 10), (10, 11), (11, 12),
    # Ringvinger
    (0, 13), (13, 14), (14, 15), (15, 16),
    # Pink
    (0, 17), (17, 18), (18, 19), (19, 20),
    # Handpalm
    (0, 5), (5, 9), (9, 13), (13, 17),
]

# Deze functie berekent de afstand tussen twee punten op de hand. Zo kan het programma bepalen of een vinger gestrekt of gebogen is.
def afstand(a, b):
    return math.dist((a.x, a.y), (b.x, b.y))

# Hoofdlus, De camera blijft beelden opnemen. Met cv2.flip wordt het beeld horizontaal gespiegeld.
while True:
    gelukt, frame = camera.read()
    if not gelukt:
        break
    frame = cv2.flip(frame, 1)

# OpenCV leest het beeld in als BGR, maar MediaPipe heeft RGB nodig. Daarom zet ik eerst de kleuren om en maak ik er dan een MediaPipe-afbeelding van
# Mediapipe is alleen verwerkt met RGB beelden
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

    # Detecteer de handen
    resultaat = detector.detect(mp_image)

    # Teken lijnen en punten
    hoogte, breedte, _ = frame.shape
    for hand in resultaat.hand_landmarks:
        punten = []
        for p in hand:
            x_waarde = int(p.x * breedte)       # Omdat cv2.line en cv2.circle met pixels werken, en MediaPipe geen pixels geeft maar
            y_waarde = int(p.y * hoogte)        # een positie van 0 tot 1. Zetten we die positie van waarde 0 - 1 om naar pixels
            punten.append((x_waarde, y_waarde))
            print(hand[0].x, hand[0].y) # Test (x-waarde, y-waarde) die hand[0] wijst naar punt 0 op de hand (POLS)

        for begin, einde in verbindingen:   # lijnen
            cv2.line(frame, punten[begin], punten[einde], 0)

        for punt in punten:   # Punten
            cv2.circle(frame, punt, 1, 0, 3)

        # ZIE PUNTEN OP WEBSITE
        # DUIM
        if afstand(hand[4], hand[17]) > afstand(hand[9], hand[17]):
            duim.beweeg("open")
        else:
            duim.beweeg("dicht")

        # WIJSVINGER
        if afstand(hand[8], hand[0]) > afstand(hand[6], hand[0]):
            wijsvinger.beweeg("open")
        else:
            wijsvinger.beweeg("dicht")

        # MIDDELVINGER
        if afstand(hand[12], hand[0]) < afstand(hand[10], hand[0]):
            middelvinger.beweeg("open")
        else:
            middelvinger.beweeg("dicht")

        # RINGVINGER
        if afstand(hand[16], hand[0]) < afstand(hand[14], hand[0]):
            ringvinger.beweeg("open")
        else:
            ringvinger.beweeg("dicht")

        # PINK
        if afstand(hand[20], hand[0]) < afstand(hand[18], hand[0]):
            pink.beweeg("open")
        else:
            pink.beweeg("dicht")

    cv2.imshow("Hand landmark detection", frame)

    # Stop de lus door de toets q in te drukken
    if cv2.waitKey(1) & 0xFF == ord("q"):  # ord zet letter q om naar zijn decimale waarde (ASCII tabel)
        break

#     waitKey geeft:  00010000 00000000 01110001    (1048689)
#     0xFF:           00000000 00000000 11111111    (255)
#                --------------------------  &
#     resultaat:      00000000 00000000 01110001    (113 = q)

camera.release()
cv2.destroyAllWindows()
