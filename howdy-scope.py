#!/usr/bin/python3
"""Guided camera preview and enrollment for the installed Howdy package."""

import configparser
import getpass
import subprocess
import sys
import time

import cv2
import dlib


WINDOW = "Howdy Scope | E enroll | Q quit"
CONFIG = "/etc/howdy/config.ini"


def message(title, body, error=False):
    kind = "--error" if error else "--info"
    subprocess.run(["zenity", kind, "--title", title, "--text", body], check=False)


def text(frame, label, x, y, color=(220, 235, 220), size=0.57):
    cv2.putText(frame, label, (x, y), cv2.FONT_HERSHEY_SIMPLEX,
                size, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(frame, label, (x, y), cv2.FONT_HERSHEY_SIMPLEX,
                size, color, 1, cv2.LINE_AA)


def draw_scope(frame, face):
    height, width = frame.shape[:2]
    cx, cy = width // 2, height // 2
    green = (70, 210, 125)
    amber = (45, 190, 245)
    ink = (25, 35, 25)
    radius = int(min(width, height) * 0.40)
    oval_axes = (int(width * 0.16), int(height * 0.27))

    # A thin classic scope reticle, with the center kept clear for the face.
    cv2.circle(frame, (cx, cy), radius, ink, 2, cv2.LINE_AA)
    gap = 18
    cv2.line(frame, (cx, cy - radius), (cx, cy - gap), ink, 2, cv2.LINE_AA)
    cv2.line(frame, (cx, cy + gap), (cx, cy + radius), ink, 2, cv2.LINE_AA)
    cv2.line(frame, (cx - radius, cy), (cx - gap, cy), ink, 2, cv2.LINE_AA)
    cv2.line(frame, (cx + gap, cy), (cx + radius, cy), ink, 2, cv2.LINE_AA)
    for distance in (60, 105, 150):
        for sign in (-1, 1):
            cv2.line(frame, (cx - 7, cy + sign * distance),
                     (cx + 7, cy + sign * distance), ink, 2, cv2.LINE_AA)
            cv2.line(frame, (cx + sign * distance, cy - 7),
                     (cx + sign * distance, cy + 7), ink, 2, cv2.LINE_AA)

    status = "CENTER YOUR FACE IN THE OVAL"
    color = amber
    if face is not None:
        fx = (face.left() + face.right()) // 2
        fy = (face.top() + face.bottom()) // 2
        face_width = face.right() - face.left()
        x_error = fx - cx
        y_error = fy - cy
        if abs(x_error) > width * 0.12:
            status = "MOVE " + ("LEFT" if x_error > 0 else "RIGHT")
        elif abs(y_error) > height * 0.13:
            status = "MOVE " + ("UP" if y_error > 0 else "DOWN")
        elif face_width < width * 0.16:
            status = "MOVE CLOSER"
        elif face_width > width * 0.42:
            status = "MOVE BACK"
        else:
            status = "READY - PRESS E TO ENROLL"
            color = green
        cv2.rectangle(frame, (face.left(), face.top()),
                      (face.right(), face.bottom()), color, 2, cv2.LINE_AA)

    cv2.ellipse(frame, (cx, cy), oval_axes, 0, 0, 360, color, 2, cv2.LINE_AA)
    cv2.rectangle(frame, (0, 0), (width, 42), (16, 30, 19), cv2.FILLED)
    cv2.rectangle(frame, (0, height - 55), (width, height), (16, 30, 19), cv2.FILLED)
    text(frame, "HOWDY  /  SCOPE PREVIEW", 16, 28, green)
    text(frame, status, 16, height - 28, color)
    text(frame, "E ENROLL   Q QUIT", width - 186, 28, green, 0.42)


def main():
    settings = configparser.ConfigParser()
    if not settings.read(CONFIG):
        message("Howdy Scope", "Howdy configuration was not found.", True)
        return 1
    device = settings.get("video", "device_path", fallback="none")
    if device == "none":
        message("Howdy Scope", "Choose a camera in Howdy first.", True)
        return 1

    camera = cv2.VideoCapture(device)
    if not camera.isOpened():
        message("Howdy Scope", "The configured camera could not be opened.", True)
        return 1
    detector = dlib.get_frontal_face_detector()
    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW, 960, 720)
    enroll = False
    last_check = 0.0
    face = None
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                message("Howdy Scope", "The camera stopped sending frames.", True)
                return 1
            frame = cv2.flip(frame, 1)
            now = time.monotonic()
            if now - last_check > 0.25 and frame.mean() > 3:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = detector(gray, 0)
                face = max(faces, key=lambda f: f.width() * f.height()) if faces else None
                last_check = now
            draw_scope(frame, face)
            cv2.imshow(WINDOW, frame)
            key = cv2.waitKey(20) & 0xFF
            if key in (ord("q"), ord("Q"), 27):
                break
            if key in (ord("e"), ord("E")):
                enroll = True
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()

    if enroll:
        message("Howdy enrollment", "Face the Logitech camera during the scan.\nClick OK to start.")
        result = subprocess.run(["pkexec", "howdy", "-U", getpass.getuser(), "-y", "add"],
                                capture_output=True, text=True, check=False)
        output = (result.stdout + "\n" + result.stderr).strip()
        message("Howdy enrollment", output or "Enrollment finished.", result.returncode != 0)
        return result.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
