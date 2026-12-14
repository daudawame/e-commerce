"""Shared image optimisation helpers for uploaded site media.

The helpers keep uploaded files under a sensible mobile-web size, create
responsive WebP variants and provide ready-made ``srcset`` strings. GIFs are
left untouched so animations are never flattened accidentally.
"""

import os
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image, ImageOps

MAX_DIMENSION = 1800
VARIANT_WIDTHS = (480, 800, 1200)
JPEG_QUALITY = 82
WEBP_QUALITY = 78
ANIMATED_EXTENSIONS = {'.gif'}


def extension(name):
    return os.path.splitext(name or '')[1].lower()


def variant_name(name, width):
    """Return the deterministic storage name for one responsive variant."""
    if not name or extension(name) in ANIMATED_EXTENSIONS:
        return ''
    stem, _ = os.path.splitext(name)
    return f'{stem}-{width}.webp'


def variant_url(image, width):
    """Return a variant URL only when that variant has actually been generated."""
    if not image or not getattr(image, 'name', ''):
        return ''
    name = variant_name(image.name, width)
    if not name or not default_storage.exists(name):
        return ''
    return default_storage.url(name)


def responsive_srcset(image, widths=VARIANT_WIDTHS):
    """Build a srcset value from the variants that exist in storage."""
    candidates = []
    for width in widths:
        url = variant_url(image, width)
        if url:
            candidates.append(f'{url} {width}w')
    return ', '.join(candidates)


def ensure_parent_directory(name):
    """Create the local parent directory for a storage path when possible."""
    if not hasattr(default_storage, 'path'):
        return
    try:
        parent = os.path.dirname(default_storage.path(name))
    except Exception:
        return
    if parent:
        os.makedirs(parent, exist_ok=True)


def write_storage_file(name, data):
    """Write bytes to storage, creating local parent directories first."""
    ensure_parent_directory(name)
    with default_storage.open(name, 'wb') as destination:
        destination.write(data)


def pending_attribute(field_name):
    """Name of the instance attribute holding deferred variant source bytes."""
    return f'_pending_variant_data_{field_name}'


def build_pending_variants(instance, field_name):
    """Build variants after the model save has assigned the final image name."""
    attribute = pending_attribute(field_name)
    data = getattr(instance, attribute, None)
    if data is None:
        return False
    written = build_variants(getattr(instance, field_name), data)
    delattr(instance, attribute)
    return written


def read_image(image):
    """Read an image without closing its file; Django may still need to save it."""
    image.open('rb')
    image.seek(0)
    data = image.read()
    image.seek(0)
    return data


def optimise_bytes(data, name):
    """Resize/recompress an image; return ``None`` when it should be left alone."""
    ext = extension(name)
    if ext in ANIMATED_EXTENSIONS or ext not in {'.jpg', '.jpeg', '.png', '.webp'}:
        return None

    try:
        with Image.open(BytesIO(data)) as original:
            image = ImageOps.exif_transpose(original)
            source_size = image.size

            if max(image.size) > MAX_DIMENSION:
                image.thumbnail(
                    (MAX_DIMENSION, MAX_DIMENSION),
                    Image.Resampling.LANCZOS,
                )

            output = BytesIO()
            if ext in {'.jpg', '.jpeg'}:
                image.convert('RGB').save(
                    output,
                    format='JPEG',
                    quality=JPEG_QUALITY,
                    optimize=True,
                    progressive=True,
                )
            elif ext == '.png':
                image.save(output, format='PNG', optimize=True)
            else:
                image.save(output, format='WEBP', quality=WEBP_QUALITY, method=6)

            result = output.getvalue()
            if image.size == source_size and len(result) >= len(data):
                return None
            return result
    except Exception:
        # Never let an optional optimisation break an admin upload.
        return None


def build_variants(image, data=None):
    """Write WebP variants next to the original file in media storage."""
    if not image or not getattr(image, 'name', ''):
        return False
    if extension(image.name) in ANIMATED_EXTENSIONS:
        return False

    if data is None:
        try:
            data = read_image(image)
        except Exception:
            return False

    written = False
    try:
        with Image.open(BytesIO(data)) as original:
            image_data = ImageOps.exif_transpose(original)
            original_width = image_data.width

            for width in VARIANT_WIDTHS:
                if original_width <= width:
                    continue

                height = max(1, round(image_data.height * width / original_width))
                resized = image_data.resize(
                    (width, height),
                    Image.Resampling.LANCZOS,
                )
                output = BytesIO()
                resized.save(output, format='WEBP', quality=WEBP_QUALITY, method=6)

                name = variant_name(image.name, width)
                write_storage_file(name, output.getvalue())
                written = True
    except Exception:
        return written

    return written


def clear_dimension_cache(image):
    """Force Django's ImageField to re-read dimensions after a file replacement."""
    for attribute in ('_width', '_height'):
        if hasattr(image, attribute):
            setattr(image, attribute, None)


def optimise_image_field(instance, field_name, force=False):
    """Optimise one ImageField and prepare its responsive variants.

    Variants for newly uploaded files are written after the model save, when
    Django has assigned the final stored filename. Returns ``True`` when the
    source file changed, so callers can decide whether a database save is
    needed.
    """
    image = getattr(instance, field_name, None)
    if not image or not getattr(image, 'name', ''):
        return False

    tracker = f'_original_{field_name}_name'
    pending = pending_attribute(field_name)
    original_name = getattr(instance, tracker, None)
    source_changed = force or original_name != image.name
    is_new_upload = not getattr(image, '_committed', True)
    changed_source = False
    data = None

    if source_changed:
        try:
            data = read_image(image)
        except Exception:
            data = None

        if data is not None:
            optimised = optimise_bytes(data, image.name)
            if optimised is not None:
                data = optimised
                changed_source = True
                if is_new_upload:
                    # Let Django write the final file on save; the stored name
                    # may change if a file with this name already exists.
                    image.file = ContentFile(data, name=image.name)
                    image._committed = False
                else:
                    write_storage_file(image.name, data)
                    image.file = ContentFile(data, name=image.name)
                    image._committed = True
                clear_dimension_cache(image)
                field = instance._meta.get_field(field_name)
                if hasattr(field, 'update_dimension_fields'):
                    field.update_dimension_fields(instance, force=True)

        setattr(instance, pending, data)
        setattr(instance, tracker, image.name)
        return changed_source

    if not hasattr(instance, pending):
        try:
            source_width = image.width
        except Exception:
            source_width = max(VARIANT_WIDTHS)
        missing_variants = any(
            width < source_width
            and not default_storage.exists(variant_name(image.name, width))
            for width in VARIANT_WIDTHS
            if variant_name(image.name, width)
        )
        if missing_variants:
            written = build_variants(image)
            setattr(instance, tracker, image.name)
            return written

    setattr(instance, tracker, image.name)
    return False
