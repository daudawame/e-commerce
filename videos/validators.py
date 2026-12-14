"""Validation helpers for uploaded videos and external video links."""

import os
from urllib.parse import urlparse

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

MAX_UPLOAD_SIZE = getattr(settings, 'VIDEO_MAX_UPLOAD_SIZE', 150 * 1024 * 1024)
MAX_THUMBNAIL_SIZE = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = ('.mp4', '.m4v', '.webm', '.mov')
ALLOWED_IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.gif')
YOUTUBE_ID_CHARS = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_')


def validate_video_file(value):
    """Restrict uploads to common HTML5 video files of a reasonable size."""
    extension = os.path.splitext(value.name)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            'Unsupported file type. Upload an MP4, M4V, WEBM or MOV video.'
        )
    if value.size > MAX_UPLOAD_SIZE:
        limit_mb = MAX_UPLOAD_SIZE // (1024 * 1024)
        raise ValidationError(f'Video files must be smaller than {limit_mb} MB.')


def validate_thumbnail_file(value):
    """Keep thumbnail uploads small and in web-friendly formats."""
    extension = os.path.splitext(value.name)[1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError('Upload a JPG, PNG, WEBP or GIF image.')
    if value.size > MAX_THUMBNAIL_SIZE:
        raise ValidationError('Thumbnails must be smaller than 5 MB.')


def youtube_video_id(url):
    """Return the 11-character YouTube video ID from a supported URL."""
    if not url:
        return ''
    try:
        parsed = urlparse(str(url).strip())
    except ValueError:
        return ''

    host = (parsed.hostname or '').lower()
    if host in {'youtu.be', 'www.youtu.be'}:
        candidate = parsed.path.strip('/').split('/')[0]
    elif host in {'youtube.com', 'www.youtube.com', 'm.youtube.com'}:
        if parsed.path == '/watch':
            from urllib.parse import parse_qs
            candidate = parse_qs(parsed.query).get('v', [''])[0]
        elif parsed.path.startswith('/embed/') or parsed.path.startswith('/shorts/'):
            candidate = parsed.path.split('/')[2] if len(parsed.path.split('/')) > 2 else ''
        else:
            return ''
    elif host in {'youtube-nocookie.com', 'www.youtube-nocookie.com'}:
        parts = parsed.path.split('/')
        candidate = parts[2] if len(parts) > 2 else ''
    else:
        return ''

    if len(candidate) == 11 and all(char in YOUTUBE_ID_CHARS for char in candidate):
        return candidate
    return ''


def validate_video_url(value):
    """Only accept a YouTube link or a direct HTML5 video file URL."""
    if not value:
        return

    URLValidator(schemes=['http', 'https'])(value)

    if youtube_video_id(value):
        return

    parsed = urlparse(str(value).strip())
    if parsed.scheme != 'https':
        raise ValidationError('External videos must use a secure HTTPS link.')
    if os.path.splitext(parsed.path)[1].lower() not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            'Enter a YouTube link or a direct link to an MP4, M4V, WEBM or MOV video.'
        )
