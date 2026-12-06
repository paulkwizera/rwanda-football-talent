"""
Shrink uploaded pictures so profile pages stay fast on mobile data.

A 5 MB phone photo becomes a ~100-300 KB JPEG, turned the right way up,
with location and camera data (EXIF) removed.
"""
from io import BytesIO

from PIL import Image, ImageOps

AVATAR_SIZE = (600, 600)
COVER_SIZE = (1600, 1200)
MAX_UPLOAD_MB = 10


def shrink_image(fileobj, max_size, square=False, quality=82):
    """Return JPEG bytes that fit inside max_size (never upscaled)."""
    image = Image.open(fileobj)
    image = ImageOps.exif_transpose(image)  # respect the phone's rotation

    # JPEG has no transparency: put transparent images on a white background.
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        image = image.convert("RGBA")
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.getchannel("A"))
        image = background
    elif image.mode != "RGB":
        image = image.convert("RGB")

    if square:
        side = min(image.size)
        image = ImageOps.fit(image, (side, side), centering=(0.5, 0.4))

    image.thumbnail(max_size, Image.Resampling.LANCZOS)

    output = BytesIO()
    # Saving without exif=... drops EXIF data, including GPS location.
    image.save(output, format="JPEG", quality=quality, optimize=True, progressive=True)
    return output.getvalue()
