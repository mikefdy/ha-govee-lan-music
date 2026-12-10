from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).parents[1] / "custom_components/govee_lan_music/brand"
SCALE = 4
SIZE = 512
TOP = 50
BARS = [100, 170, 130, 210, 150, 185, 115]
BAR_WIDTH = 36
BAR_GAP = 10
COLOURS = ["#7c4dff", "#a64dff", "#d24cf5", "#f048c8", "#ff4f8b", "#ff7a4d", "#ff9e2c"]
SHADES = {"": "#263238", "dark_": "#eceff1"}


def box(x0, y0, x1, y1):
    return [x0 * SCALE, (y0 + TOP) * SCALE, x1 * SCALE, (y1 + TOP) * SCALE]


def point(x, y):
    return (x * SCALE, (y + TOP) * SCALE)


def draw(shade):
    image = Image.new("RGBA", (SIZE * SCALE, SIZE * SCALE), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    d.ellipse(box(236, 0, 276, 40), fill=shade)
    d.rounded_rectangle(box(246, 24, 266, 56), radius=6 * SCALE, fill=shade)
    d.polygon([point(176, 50), point(336, 50), point(412, 186), point(100, 186)], fill=shade)
    d.rounded_rectangle(box(100, 168, 412, 198), radius=15 * SCALE, fill=shade)
    left = (SIZE - len(BARS) * BAR_WIDTH - (len(BARS) - 1) * BAR_GAP) // 2
    for i, (height, colour) in enumerate(zip(BARS, COLOURS)):
        x = left + i * (BAR_WIDTH + BAR_GAP)
        d.rounded_rectangle(box(x, 212, x + BAR_WIDTH, 212 + height), radius=BAR_WIDTH // 2 * SCALE, fill=colour)
    return image.resize((SIZE, SIZE), Image.LANCZOS)


OUT.mkdir(exist_ok=True)
for prefix, shade in SHADES.items():
    image = draw(shade)
    image.save(OUT / f"{prefix}icon@2x.png", optimize=True)
    image.resize((SIZE // 2, SIZE // 2), Image.LANCZOS).save(OUT / f"{prefix}icon.png", optimize=True)
