"""Validation helpers for gallery photo uploads."""

import os

from django.core.exceptions import ValidationError

MAX_IMAGE_SIZE = 10 * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.gif')


def validate_gallery_image(value):
    """Keep uploaded photos small and in web-friendly formats."""
    extension = os.path.splitext(value.name)[1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError('Upload a JPG, PNG, WEBP or GIF image.')
    if value.size > MAX_IMAGE_SIZE:
        raise ValidationError('Images must be smaller than 10 MB.')
