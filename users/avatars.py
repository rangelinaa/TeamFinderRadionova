import random
from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont

from team_finder.constants import (
    AVATAR_BACKGROUND_COLORS,
    AVATAR_FONT_PATH,
    AVATAR_FONT_SCALE,
    AVATAR_LETTER_COLOR,
    AVATAR_SIZE,
)


def _load_font(size):
    try:
        return ImageFont.truetype(str(AVATAR_FONT_PATH), size)
    except OSError:
        return ImageFont.load_default(size=size)


def generate_avatar(name):
    letter = (name or "").strip()[:1].upper() or "?"
    image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), random.choice(AVATAR_BACKGROUND_COLORS))
    draw = ImageDraw.Draw(image)
    font = _load_font(int(AVATAR_SIZE * AVATAR_FONT_SCALE))
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    x = (AVATAR_SIZE - (right - left)) / 2 - left
    y = (AVATAR_SIZE - (bottom - top)) / 2 - top
    draw.text((x, y), letter, font=font, fill=AVATAR_LETTER_COLOR)

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue())
