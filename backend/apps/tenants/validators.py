from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

MAX_LOGO_FILE_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB
MIN_LOGO_WIDTH = 200
MIN_LOGO_HEIGHT = 200
MAX_LOGO_WIDTH = 4096
MAX_LOGO_HEIGHT = 4096
MAX_ASPECT_RATIO = 5.0
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}


def validate_company_logo(file_obj):
    """
    Validate uploaded company logo for file size, image format integrity,
    and minimum pixel resolution/clarity (minimum 200x200 px, max 2 MB).
    """
    if not file_obj:
        return

    if getattr(file_obj, "size", 0) <= 0:
        raise ValidationError("Uploaded logo file is empty.")

    if file_obj.size > MAX_LOGO_FILE_SIZE_BYTES:
        size_mb = round(file_obj.size / (1024 * 1024), 2)
        raise ValidationError(
            f"Logo file size ({size_mb} MB) exceeds the maximum allowed limit of 2 MB."
        )

    pos = file_obj.tell() if hasattr(file_obj, "tell") else 0
    try:
        file_obj.seek(0)
        with Image.open(file_obj) as img:
            img_format = (img.format or "").upper()
            width, height = img.size
            img.verify()
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValidationError("Invalid or corrupted image file. Upload a valid PNG, JPEG, or WEBP logo.")
    finally:
        if hasattr(file_obj, "seek"):
            file_obj.seek(pos)

    if img_format not in ALLOWED_FORMATS:
        raise ValidationError(
            f"Unsupported image format '{img_format}'. Allowed formats: PNG, JPEG, WEBP."
        )

    if width < MIN_LOGO_WIDTH or height < MIN_LOGO_HEIGHT:
        raise ValidationError(
            f"Logo resolution ({width}×{height} px) is too low for clear rendering. "
            f"Minimum required clarity is {MIN_LOGO_WIDTH}×{MIN_LOGO_HEIGHT} px."
        )

    if width > MAX_LOGO_WIDTH or height > MAX_LOGO_HEIGHT:
        raise ValidationError(
            f"Logo resolution ({width}×{height} px) exceeds the maximum allowed {MAX_LOGO_WIDTH}×{MAX_LOGO_HEIGHT} px."
        )

    aspect_ratio = max(width / height, height / width)
    if aspect_ratio > MAX_ASPECT_RATIO:
        raise ValidationError(
            f"Logo aspect ratio ({round(aspect_ratio, 1)}:1) is too extreme. Keep aspect ratio within {int(MAX_ASPECT_RATIO)}:1."
        )
