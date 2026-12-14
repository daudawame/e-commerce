from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image

from gallery.models import GalleryImage
from learning.models import Article, TrainingProgramme, TutorialPhoto
from store.models import Product
from victory.images import optimise_bytes
from victory.images import optimise_image_field
from videos.models import Video


IMAGE_FIELDS = (
    (Product, 'image', 'image_width', 'image_height'),
    (Video, 'thumbnail', 'thumbnail_width', 'thumbnail_height'),
    (Article, 'image', 'image_width', 'image_height'),
    (TutorialPhoto, 'image', 'image_width', 'image_height'),
    (TrainingProgramme, 'image', 'image_width', 'image_height'),
    (GalleryImage, 'image', 'image_width', 'image_height'),
)


class Command(BaseCommand):
    help = 'Resize/recompress uploaded images and build responsive WebP variants.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Recompress images even when their variants already exist.',
        )
        parser.add_argument(
            '--static',
            action='store_true',
            help='Also recompress the JPEG files shipped in static/images/.',
        )

    def handle(self, *args, **options):
        total = 0
        for model, field_name, width_field, height_field in IMAGE_FIELDS:
            changed = 0
            for instance in model.objects.all().iterator(chunk_size=100):
                if optimise_image_field(instance, field_name, force=options['force']):
                    instance.save(
                        update_fields=[field_name, width_field, height_field]
                    )
                    changed += 1
            total += changed
            self.stdout.write(
                f'{model._meta.verbose_name_plural}: updated {changed} image(s).'
            )

        self.stdout.write(self.style.SUCCESS(f'Uploaded images checked: {total} updated.'))

        if options['static']:
            self.optimise_static_images()

    def optimise_static_images(self):
        """Losslessly recompress local JPEG assets in place."""
        image_dir = Path(settings.BASE_DIR) / 'static' / 'images'
        if not image_dir.exists():
            self.stdout.write('No static image directory found.')
            return

        updated = 0
        for path in sorted(image_dir.rglob('*.jpg')):
            data = path.read_bytes()
            optimised = optimise_bytes(data, path.name)
            if optimised is None:
                continue
            with Image.open(BytesIO(optimised)) as image:
                image.verify()
            path.write_bytes(optimised)
            updated += 1

        self.stdout.write(self.style.SUCCESS(f'Static JPEGs compressed: {updated}.'))
