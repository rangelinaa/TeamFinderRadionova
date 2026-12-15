import uuid
from pathlib import Path


def user_avatar_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f"avatars/{uuid.uuid4()}{extension}"
