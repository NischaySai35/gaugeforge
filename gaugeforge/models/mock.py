"""Image-only heuristic mocks for checking the workflow without API credentials."""

import hashlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from ..validator import detect_needle
from .base import Response

MOCKS = ("rounder", "tilt-sensitive", "ignores-red")


def locate_faces(rgb):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    cutoff = gray.min() + .42 * (np.percentile(gray, 95) - gray.min())
    mask = np.uint8(gray > cutoff)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), dtype=np.uint8))
    outlines, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    faces = []
    for outline in outlines:
        if len(outline) >= 5 and cv2.contourArea(outline) > gray.size * .035:
            (x, y), (a, b), _ = cv2.fitEllipse(outline)
            if .52 < a / b < 1.9:
                faces.append((x, y, (a + b) / 4))
    if not faces:
        h, w = gray.shape
        faces.append((w / 2, h * .44, min(w, h) * .38))
    row_height = max(item[2] for item in faces) * 1.65
    baseline = min(item[1] for item in faces)
    return sorted(faces, key=lambda item: (round((item[1] - baseline) / row_height), item[0]))


def bearing(a, b):
    return float((a - b + 180) % 360 - 180)


def inspect_face(rgb, face, jitter):
    x, y, radius = face
    theta = detect_needle(rgb, x, y, radius).angle + jitter
    angles = np.arange(360)
    ray = np.deg2rad(angles)
    radii = np.linspace(.79, 1.04, 10)
    values = cv2.remap(rgb, (x + np.cos(ray[:, None]) * radius * radii).astype(np.float32),
                       (y + np.sin(ray[:, None]) * radius * radii).astype(np.float32), cv2.INTER_LINEAR)
    r, g, b = values.astype(float).transpose(2, 0, 1)
    red = ((r - g > 20) & (r - b > 22) & (g < .79 * r)).sum(axis=1) >= 2
    orange = ((r - g > 23) & (g > .40 * r) & (g - b > 21)).sum(axis=1)
    orange[red] = 0
    red_angles = angles[red]
    boundary = None
    clockwise = True
    if len(red_angles) >= 4:
        sides = (red_angles - 270 + 180) % 360 - 180
        clockwise = np.median(sides) > 0
        boundary = red_angles[int(np.argmin(abs(sides)))]
    return theta, clockwise, bool(red[round(theta) % 360]), boundary, (
        int(np.argmax(orange)) if orange.max() else None
    )


class MockAdapter:
    def __init__(self, name: str):
        if name not in MOCKS:
            raise ValueError(f"Unknown mock profile {name}")
        self.name = name
        self.model_id = f"mock:{name}"

    async def answer(self, image_path: Path, question: str) -> Response:
        payload = image_path.read_bytes()
        rng = np.random.default_rng(int.from_bytes(hashlib.sha256(payload + question.encode()).digest()[:8], "big"))
        with Image.open(image_path) as image:
            rgb = np.asarray(image.convert("RGB"))
        faces = locate_faces(rgb)
        jitter = rng.normal(0, {"rounder": 1.4, "tilt-sensitive": 6, "ignores-red": 3}[self.name])
        q = question.lower()
        if q.startswith("which gauge"):
            observations = [inspect_face(rgb, face, jitter) for face in faces]
            offsets = [180 if boundary is None else abs(bearing(theta, boundary))
                       for theta, _, _, boundary, _ in observations]
            return Response(f"ANSWER: G{int(np.argmin(offsets)) + 1}")
        theta, clockwise, red, _, marker = inspect_face(rgb, faces[0], jitter)
        if q.startswith("is the main needle"):
            if self.name == "ignores-red":
                return Response("The indicator looks SAFE.")
            return Response(f"ANSWER: {'YES' if red else 'NO'}")
        if q.startswith("does the digital"):
            return Response(f"ANSWER: {'YES' if rng.random() < .5 else 'NO'}")
        span = next((scale for unit, scale in (("mpa", 1.6), ("bar", 10), ("psi", 100), ("°c", 160))
                     if unit in q), 250)
        fraction = bearing(theta, 270) / 240 * (1 if clockwise else -1)
        reading = span * np.clip(fraction + .5, 0, 1)
        if q.startswith("in ") and "setpoint" in q:
            reading = 0 if marker is None else span * bearing(theta, marker) / 240 * (1 if clockwise else -1)
        if self.name == "rounder":
            reading = round(reading / (span / 5)) * (span / 5)
        return Response(f"The reading is about {reading:.4g}.")

    async def close(self) -> None:
        pass
