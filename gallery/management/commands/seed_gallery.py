"""Create the standard gallery categories without adding photos."""

from django.core.management.base import BaseCommand

from gallery.models import GalleryCategory


CATEGORIES = [
    ('Beekeeping activities', 'fa-solid fa-bug'),
    ('Honey harvesting', 'fa-solid fa-bottle-droplet'),
    ('Honey processing', 'fa-solid fa-filter'),
    ('Beekeeping training', 'fa-solid fa-chalkboard-user'),
    ('Beehive installation', 'fa-solid fa-house-circle-check'),
    ('Community activities', 'fa-solid fa-users'),
    ('Business events', 'fa-solid fa-calendar-days'),
]


class Command(BaseCommand):
    help = 'Create the seven standard photo gallery categories (idempotent).'

    def handle(self, *args, **options):
        for order, (name, icon) in enumerate(CATEGORIES, start=1):
            GalleryCategory.objects.update_or_create(
                name=name,
                defaults={
                    'description': f'Photos showing {name.lower()}.',
                    'icon': icon,
                    'order': order,
                },
            )
        self.stdout.write(self.style.SUCCESS(
            f'{len(CATEGORIES)} gallery categories are ready.'
        ))
