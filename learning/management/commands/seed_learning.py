"""Create the standard learning-centre categories without adding article content."""

from django.core.management.base import BaseCommand

from learning.models import ArticleCategory


CATEGORIES = [
    ('Introduction to Beekeeping', 'fa-solid fa-seedling'),
    ('Starting a Beekeeping Business', 'fa-solid fa-chart-line'),
    ('Types of Beehives', 'fa-solid fa-house'),
    ('Honey Harvesting', 'fa-solid fa-bottle-droplet'),
    ('Honey Processing', 'fa-solid fa-filter'),
    ('Beekeeping Equipment', 'fa-solid fa-toolbox'),
    ('Bee Colony Management', 'fa-solid fa-users-gear'),
    ('Sustainable Beekeeping', 'fa-solid fa-leaf'),
]


class Command(BaseCommand):
    help = 'Create the eight standard Learning Centre categories (idempotent).'

    def handle(self, *args, **options):
        for order, (name, icon) in enumerate(CATEGORIES, start=1):
            ArticleCategory.objects.update_or_create(
                name=name,
                defaults={
                    'description': f'Articles, tutorials and guides about {name.lower()}.',
                    'icon': icon,
                    'order': order,
                },
            )
        self.stdout.write(self.style.SUCCESS(
            f'{len(CATEGORIES)} learning categories are ready.'
        ))
