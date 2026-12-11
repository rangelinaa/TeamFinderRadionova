import random
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

AVATAR_SIZE = 256
FONT_PATH = settings.BASE_DIR / "static" / "fonts" / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"

BACKGROUND_COLORS = [
    (253, 255, 182),
    (202, 255, 191),
    (155, 246, 255),
    (189, 224, 254),
    (255, 214, 165),
    (255, 198, 255),
    (255, 173, 173),
    (219, 206, 255),
    (208, 244, 222),
    (250, 224, 228),
]
LETTER_COLOR = (31, 41, 55)


def _load_font(size):
    try:
        return ImageFont.truetype(str(FONT_PATH), size)
    except OSError:
        return ImageFont.load_default()


def generate_avatar(name):
    letter = (name or "").strip()[:1].upper() or "?"
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), random.choice(BACKGROUND_COLORS))
    draw = ImageDraw.Draw(image)
    font = _load_font(int(AVATAR_SIZE * 0.55))
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    x = (AVATAR_SIZE - (right - left)) / 2 - left
    y = (AVATAR_SIZE - (bottom - top)) / 2 - top
    draw.text((x, y), letter, font=font, fill=LETTER_COLOR)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())
