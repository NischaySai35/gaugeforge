from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image

KEYS = ("tilt", "rotation", "glare", "blur", "low_light", "noise", "jpeg",
        "occlusion", "dirt", "low_resolution", "distractor")
PRESETS = {
    1: dict(zip(KEYS, (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0))),
    2: dict(zip(KEYS, (.15, .12, .12, .12, .12, .08, .08, 0, 0, .12, 0))),
    3: dict(zip(KEYS, (.31, .25, .35, .28, .28, .16, .18, .28, .22, .28, .45))),
    4: dict(zip(KEYS, (.54, .44, .55, .42, .45, .28, .31, .52, .38, .45, .72))),
    5: dict(zip(KEYS, (.79, .62, .73, .57, .58, .39, .47, .70, .60, .60, .95))),
}


@dataclass
class CameraFrame:
    image: Image.Image
    transform: np.ndarray
    occluded: np.ndarray


def augment(image: Image.Image, seed: int, knobs: dict[str, float]) -> CameraFrame:
    rng = np.random.default_rng(seed ^ 0x4741554745)
    width, height = image.size
    h, w = height - 1, width - 1
    src = np.array([[0, 0], [w, 0], [w, h], [0, h]], dtype=np.float32)
    tilt = knobs["tilt"] * rng.choice([-1, 1])
    shift = .11 * min(w, h) * tilt
    dst = src + np.array([[abs(shift), shift], [-abs(shift), -shift],
                          [-abs(shift), shift], [abs(shift), -shift]], dtype=np.float32)
    perspective = cv2.getPerspectiveTransform(src, dst)
    rotation = knobs["rotation"] * rng.choice([-1, 1]) * 15
    zoom = 1 / (1 + abs(rotation) * .015 * max(w, h) / min(w, h))
    affine = np.vstack([cv2.getRotationMatrix2D((w / 2, h / 2), rotation, zoom), [0, 0, 1]])
    transform = affine @ perspective
    buffer = cv2.warpPerspective(np.asarray(image), transform, image.size, borderValue=(24, 30, 34))
    buffer = buffer.astype(np.float32) * (1 - .66 * knobs["low_light"])
    y, x = np.ogrid[:height, :width]
    if knobs["glare"]:
        gx, gy = rng.uniform(.1, .9) * w, rng.uniform(.12, .58) * h
        light = np.exp(-((x - gx) / (.19 * width)) ** 2 - ((y - gy) / (.075 * height)) ** 2)
        alpha = light[:, :, None] * knobs["glare"] * .83
        buffer = buffer * (1 - alpha) + np.array([255, 251, 223]) * alpha
    if knobs["dirt"]:
        for _ in range(4):
            dx, dy = rng.uniform(0, w), rng.uniform(0, h)
            haze = np.exp(-((x - dx) / (.075 * width)) ** 2 - ((y - dy) / (.075 * height)) ** 2)
            buffer *= (1 - haze[:, :, None] * .28 * knobs["dirt"])
    buffer += rng.normal(0, 12 * knobs["noise"], size=(height, width, 1))
    buffer = np.uint8(np.clip(buffer, 0, 255))
    occluded = np.zeros((height, width), dtype=np.uint8)
    if knobs["occlusion"] and rng.random() < knobs["occlusion"]:
        y_start = int(h * rng.uniform(.1, .89))
        offset = int(min(w, h) * rng.uniform(-.3, .3))
        thickness = max(2, int(min(w, h) * .085 * knobs["occlusion"]))
        end = int(w * rng.uniform(.14, .36))
        start = 0
        if rng.random() < .5:
            start, end = w, w - end
        a, b = (start, y_start), (end, y_start + offset)
        cv2.line(occluded, a, b, 1, thickness)
        cv2.line(buffer, a, b, (57, 65, 69), thickness)
        cv2.line(buffer, (a[0], a[1] - thickness // 5), (b[0], b[1] - thickness // 5), (90, 102, 105), 2)
    blur = knobs["blur"]
    if blur and rng.random() < .5:
        buffer = cv2.GaussianBlur(buffer, (0, 0), sigmaX=.22 + 1.45 * blur)
    elif blur:
        size = (int(blur * 4) * 2) + 1
        kernel = np.eye(size, dtype=np.float32) / size
        buffer = cv2.filter2D(buffer, -1, kernel)
    scale = 1 - .55 * knobs["low_resolution"]
    if scale < 1:
        size = (int(width * scale), int(height * scale))
        buffer = cv2.resize(buffer, size, interpolation=cv2.INTER_AREA)
        occluded = cv2.resize(occluded, size, interpolation=cv2.INTER_NEAREST)
        transform = np.diag([size[0] / width, size[1] / height, 1]) @ transform
    if knobs["jpeg"]:
        rgb = cv2.cvtColor(buffer, cv2.COLOR_RGB2BGR)
        ok, encoded = cv2.imencode(".jpg", rgb, [cv2.IMWRITE_JPEG_QUALITY, round(98 - 66 * knobs["jpeg"])])
        if not ok:
            raise RuntimeError("OpenCV JPEG encoding failed")
        buffer = cv2.cvtColor(cv2.imdecode(encoded, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    return CameraFrame(Image.fromarray(buffer), transform, occluded)
