"""Validation helpers for learning-centre uploads.

Images and documents are checked for both file type and size so visitors on
slower mobile connections never have to download unnecessarily large files.
"""

import os

from django.core.exceptions import ValidationError

MAX_IMAGE_SIZE = 5 * 1024 * 1024
MAX_DOCUMENT_SIZE = 15 * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.gif')
ALLOWED_DOCUMENT_EXTENSIONS = (
    '.pdf', '.doc', '.docx', '.txt', '.md', '.rtf', '.zip',
)


def validate_learning_image(value):
    """Keep learning images small and in web-friendly formats."""
    extension = os.path.splitext(value.name)[1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError('Upload a JPG, PNG, WEBP or GIF image.')
    if value.size > MAX_IMAGE_SIZE:
        raise ValidationError('Images must be smaller than 5 MB.')


def validate_learning_document(value):
    """Only allow published learning resources that browsers can safely serve."""
    extension = os.path.splitext(value.name)[1].lower()
    if extension not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError(
            'Upload a PDF, Word document, text file, Markdown file or ZIP resource.'
        )
    if value.size > MAX_DOCUMENT_SIZE:
        raise ValidationError('Downloadable resources must be smaller than 15 MB.')
