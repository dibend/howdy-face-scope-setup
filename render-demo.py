#!/usr/bin/python3
"""Render a privacy-safe demo frame with the real Howdy Scope overlay."""

import importlib.util
from pathlib import Path

import cv2
import dlib
import numpy as np


root = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("howdy_scope", root / "howdy-scope.py")
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)

height, width = 480, 640
frame = np.zeros((height, width, 3), dtype=np.uint8)
frame[:] = (58, 66, 63)
cv2.circle(frame, (320, 213), 116, (103, 116, 110), cv2.FILLED, cv2.LINE_AA)
cv2.ellipse(frame, (320, 530), (232, 208), 0, 180, 360,
            (91, 103, 97), cv2.FILLED, cv2.LINE_AA)
cv2.ellipse(frame, (320, 210), (87, 119), 0, 0, 360,
            (143, 158, 148), cv2.FILLED, cv2.LINE_AA)
cv2.putText(frame, "SIMULATED CAMERA VIEW", (197, 397),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (212, 221, 215), 1, cv2.LINE_AA)
scope.draw_scope(frame, dlib.rectangle(232, 91, 408, 331))
output = root / "demo" / "scope-preview.png"
output.parent.mkdir(parents=True, exist_ok=True)
if not cv2.imwrite(str(output), frame):
    raise SystemExit("Could not write demo PNG")
print(output)
