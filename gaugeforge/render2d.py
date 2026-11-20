from dataclasses import dataclass
from functools import lru_cache
from math import ceil, cos, radians, sin

from PIL import Image, ImageDraw, ImageFont

from .oracle import angle
from .spec import GaugeSpec, PanelSpec

CELL = (300, 318)
RADIUS = 122
AA = 3


@dataclass(frozen=True)
class Geometry:
    cx: int
    cy: int
    radius: int
    labels: tuple[tuple[int, int, int, int], ...]
    display: tuple[int, int, int, int] | None
    needle_angle: float


def polar(cx, cy, radius, theta):
    return cx + radius * cos(radians(theta)), cy + radius * sin(radians(theta))


@lru_cache(maxsize=32)
def font(size):
    return ImageFont.load_default(size=size)


def render(panel: PanelSpec, *, draw_pointers: bool = True) -> tuple[Image.Image, list[Geometry]]:
    width = panel.columns * CELL[0]
    height = ceil(len(panel.gauges) / panel.columns) * CELL[1]
    image = Image.new("RGB", (width * AA, height * AA))
    draw = ImageDraw.Draw(image)

    def points(coords):
        return [round(value * AA) for value in coords]

    def box(x, y, r):
        return points((x - r, y - r, x + r, y + r))

    def line(a, b, fill, width=1):
        draw.line(points((*a, *b)), fill, round(width * AA))

    def text(x, y, content, size, fill):
        xy = tuple(points((x, y)))
        face = font(size * AA)
        draw.text(xy, content, font=face, fill=fill, anchor="mm")
        return tuple(round(value / AA) for value in draw.textbbox(xy, content, font=face, anchor="mm"))

    for y in range(height):
        shade = round(30 + 12 * (1 - y / height))
        draw.rectangle(points((0, y, width, y + 1)), fill=(shade, shade + 8, shade + 12))
    draw.rounded_rectangle(points((5, 5, width - 6, height - 6)), radius=16 * AA,
                           outline="#647278", width=AA)

    geometries = []
    for index, gauge in enumerate(panel.gauges):
        col, row = index % panel.columns, index // panel.columns
        x, y = col * CELL[0] + 150, row * CELL[1] + 140
        r = RADIUS
        for sx in (x - 135, x + 135):
            for sy in (y - 119, y + 133):
                draw.ellipse(box(sx, sy, 4), "#768184", outline="#263035", width=AA)
                line((sx - 2, sy + 1), (sx + 2, sy - 1), "#202b31")
        for radius, color in ((r + 8, "#192328"), (r + 5, "#829096"), (r + 2, "#354148"),
                              (r, "#aab3b4"), (r - 3, "#151e22"), (r - 6, face_color(gauge))):
            draw.ellipse(box(x, y + 2 if radius == r + 8 else y, radius), fill=color)
        draw.arc(box(x, y, r + 2), 199, 323, "#e5eeee", 2 * AA)
        label_boxes = []
        if gauge.red_zone_from is not None:
            a, b = sorted((angle(gauge, gauge.red_zone_from), angle(gauge, gauge.vmax)))
            draw.arc(box(x, y, r * .91), a, b, "#d64e40", 8 * AA)
        tick_count = round(gauge.span / gauge.minor)
        for tick in range(tick_count + 1):
            value = gauge.vmin + tick * gauge.minor
            theta = angle(gauge, value)
            major = tick % gauge.minor_divisions == 0
            line(polar(x, y, r * (.77 if major else .855), theta),
                 polar(x, y, r * .945, theta), "#24313a", 2.2 if major else 1)
            if major:
                tx, ty = polar(x, y, r * .649, theta)
                label_boxes.append(text(tx, ty, f"{value:g}", 15, "#172c37"))

        text(x, y - 35, gauge.label, 9, "#38494d")
        label_boxes.append(text(x, y + 32, gauge.unit, 18, "#1d343b"))
        display = None
        if gauge.digital_value is not None:
            draw.rounded_rectangle(points((x - 43, y + 49, x + 43, y + 75)), radius=4 * AA,
                                   fill="#192c2a", outline="#587569", width=AA)
            display = text(x, y + 62, f"{gauge.digital_value:g}", 19, "#dcffcd")
        if gauge.setpoint is not None:
            theta = angle(gauge, gauge.setpoint)
            polygon = [polar(x, y, r * .815, theta), polar(x, y, r * .955, theta - 3),
                       polar(x, y, r * .955, theta + 3)]
            draw.polygon([tuple(points(point)) for point in polygon], fill="#f29930", outline="#9f4919",
                         width=AA)
        if draw_pointers and gauge.maxhold_pointer is not None:
            theta = angle(gauge, gauge.maxhold_pointer)
            line(polar(x, y, r * .02, theta), polar(x, y, r * .805, theta), "#a93e34", 1.8)
        theta = angle(gauge, gauge.needle_value)
        needle = [polar(x, y, r * .81, theta), polar(x, y, 4, theta + 90),
                  polar(x, y, r * .19, theta + 180), polar(x, y, 4, theta - 90)]
        if draw_pointers:
            draw.polygon([tuple(points(point)) for point in needle], fill="#142e42")
            draw.ellipse(box(x, y, 8), "#354d57", outline="#102632", width=2 * AA)
            draw.ellipse(box(x - 1, y - 1, 3), "#73848a")
        draw.rounded_rectangle(points((x - 28, y + 141, x + 28, y + 163)), radius=4 * AA, fill="#141e24",
                               outline="#637179", width=AA)
        text(x, y + 152, f"G{index + 1}", 12, "#eff1e2")
        geometries.append(Geometry(x, y, r, tuple(label_boxes), display, theta))
    return image.resize((width, height), Image.Resampling.LANCZOS), geometries


def face_color(gauge):
    return {"ivory": "#efead7", "white": "#eef0ed", "silver": "#d2dfdc"}[gauge.face_style]
