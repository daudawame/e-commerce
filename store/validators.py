"""Validation helpers for store images and customer uploads."""

import os

from django.core.exceptions import ValidationError

MAX_IMAGE_SIZE = 5 * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.gif')


def validate_store_image(value):
    """Keep optional store images small and in web-friendly formats."""
    extension = os.path.splitext(value.name)[1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError('Upload a JPG, PNG, WEBP or GIF image.')
    if value.size > MAX_IMAGE_SIZE:
        raise ValidationError('Images must be smaller than 5 MB.')
