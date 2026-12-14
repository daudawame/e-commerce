from decimal import Decimal

from django.core.management.base import BaseCommand

from store.models import Category, Product


CATEGORIES = [
    {
        'name': 'Natural Honey',
        'slug': 'natural-honey',
        'icon': 'fa-solid fa-jar',
        'order': 1,
        'description': 'Raw, natural honey harvested with care from local apiaries.',
    },
    {
        'name': 'Beekeeping Equipment',
        'slug': 'beekeeping-equipment',
        'icon': 'fa-solid fa-toolbox',
        'order': 2,
        'description': 'Practical, durable equipment for new and experienced beekeepers.',
    },
    {
        'name': 'Beeswax & By-Products',
        'slug': 'beeswax-by-products',
        'icon': 'fa-solid fa-cubes',
        'order': 3,
        'description': 'Useful beeswax products from the hive, prepared with care.',
    },
]


PRODUCTS = [
    {
        'category': 'natural-honey',
        'name': 'Pure Natural Honey – 500 ml',
        'slug': 'pure-natural-honey-500ml',
        'price': Decimal('12000.00'),
        'unit': '500 ml jar',
        'stock': 50,
        'is_featured': True,
        'image': 'products/pure-natural-honey-500ml.jpg',
        'short_description': (
            'Raw, unfiltered honey from the Miombo woodlands — smooth, golden and full of natural goodness.'
        ),
        'description': (
            'Our signature honey is harvested from local apiaries around Dwangwa and bottled without '
            'artificial additives. It has a rich, rounded sweetness that works beautifully in tea, on '
            'bread or straight from the spoon.\n\n'
            'Each jar is filled by hand, so you can enjoy honey the way nature intended: raw, natural '
            'and full of character.'
        ),
    },
    {
        'category': 'natural-honey',
        'name': 'Pure Natural Honey – 1 Litre',
        'slug': 'pure-natural-honey-1-litre',
        'price': Decimal('22000.00'),
        'unit': '1 litre jar',
        'stock': 35,
        'is_featured': True,
        'image': 'products/pure-natural-honey-1-litre.jpg',
        'short_description': (
            'A generous family-size jar of our natural honey. Better value for everyday use.'
        ),
        'description': (
            'The same carefully harvested natural honey in a larger, family-friendly jar. Ideal for '
            'homes, cafés, guest houses and anyone who uses honey every day.\n\n'
            'Supplied in a clean, resealable glass jar to keep your honey fresh to the last spoonful.'
        ),
    },
    {
        'category': 'natural-honey',
        'name': 'Raw Honeycomb – 500 g',
        'slug': 'raw-honeycomb-500g',
        'price': Decimal('18000.00'),
        'unit': '500 g pack',
        'stock': 20,
        'is_featured': True,
        'image': 'products/raw-honeycomb-500g.jpg',
        'short_description': (
            'Beautiful pieces of natural honeycomb, cut fresh from the frame. Honey at its purest.'
        ),
        'description': (
            'Honeycomb is honey exactly as the bees made it. Our comb is cut carefully from healthy '
            'frames and packed fresh, giving you the full flavour and texture of the hive.\n\n'
            'Enjoy it on a cheese board, with bread, or simply as a special treat. A wonderful gift '
            'for anyone who loves real, natural food.'
        ),
    },
    {
        'category': 'natural-honey',
        'name': 'Forest Blossom Honey – 500 ml',
        'slug': 'forest-blossom-honey-500ml',
        'price': Decimal('13500.00'),
        'unit': '500 ml jar',
        'stock': 30,
        'is_featured': True,
        'image': 'products/forest-blossom-honey-500ml.jpg',
        'short_description': (
            'A seasonal honey with a bright, floral character gathered from woodland blossoms.'
        ),
        'description': (
            'Every harvest carries the taste of the season. Our forest blossom honey is gathered from '
            'woodland flowers and has a lighter, more aromatic flavour than our classic honey.\n\n'
            'Because it is a natural seasonal product, colour and flavour can vary slightly from one '
            'harvest to the next — that is part of what makes it special.'
        ),
    },
    {
        'category': 'beekeeping-equipment',
        'name': 'Complete Langstroth Beehive',
        'slug': 'langstroth-beehive-complete',
        'price': Decimal('85000.00'),
        'unit': 'per hive',
        'stock': 8,
        'is_featured': True,
        'image': 'products/langstroth-beehive-complete.jpg',
        'short_description': (
            'A sturdy, complete hive set for beekeepers who want to start or expand their apiary.'
        ),
        'description': (
            'Our Langstroth hive set gives you the core parts needed to establish a productive colony. '
            'Built for local conditions and made to be practical, durable and easy to work with.\n\n'
            'Contact us to confirm current availability and to discuss the best hive setup for your '
            'location and experience level.'
        ),
    },
    {
        'category': 'beekeeping-equipment',
        'name': 'Stainless Steel Bee Smoker',
        'slug': 'bee-smoker-stainless-steel',
        'price': Decimal('28000.00'),
        'unit': 'each',
        'stock': 15,
        'is_featured': False,
        'image': 'products/bee-smoker-stainless-steel.jpg',
        'short_description': (
            'A reliable smoker that helps keep hive inspections calm, safe and comfortable.'
        ),
        'description': (
            'A good smoker is one of the most useful tools in the apiary. This stainless steel smoker '
            'is designed for steady, controlled smoke during inspections and harvesting.\n\n'
            'A practical choice for both new and experienced beekeepers. Always use smoke responsibly '
            'and follow safe beekeeping practices.'
        ),
    },
    {
        'category': 'beekeeping-equipment',
        'name': 'Beekeeper Protective Suit',
        'slug': 'beekeeper-protective-suit',
        'price': Decimal('65000.00'),
        'unit': 'per suit',
        'stock': 12,
        'is_featured': True,
        'image': 'products/beekeeper-protective-suit.jpg',
        'short_description': (
            'Comfortable protective clothing with a veil, designed to keep you confident around the hive.'
        ),
        'description': (
            'Protective clothing makes beekeeping safer and more enjoyable. Our suit is designed to '
            'cover the body and face while still allowing you to move comfortably around the apiary.\n\n'
            'Please contact us to confirm sizes and current stock before ordering.'
        ),
    },
    {
        'category': 'beekeeping-equipment',
        'name': '4-Frame Stainless Honey Extractor',
        'slug': 'honey-extractor-4-frame',
        'price': Decimal('320000.00'),
        'unit': 'each',
        'stock': 4,
        'is_featured': True,
        'image': 'products/honey-extractor-4-frame.jpg',
        'short_description': (
            'A durable stainless steel extractor for cleaner, faster honey harvesting.'
        ),
        'description': (
            'For beekeepers who are ready to harvest more efficiently, a stainless steel extractor is '
            'a worthwhile investment. This four-frame model is designed for practical, small-scale '
            'honey production.\n\n'
            'Contact us for a demonstration, delivery arrangements and advice on the right extractor '
            'for your operation.'
        ),
    },
    {
        'category': 'beekeeping-equipment',
        'name': 'Hive Inspection Tool',
        'slug': 'hive-inspection-tool',
        'price': Decimal('7500.00'),
        'unit': 'each',
        'stock': 25,
        'is_featured': False,
        'image': 'products/hive-inspection-tool.jpg',
        'short_description': (
            'A simple, strong hive tool for lifting frames and keeping inspections tidy.'
        ),
        'description': (
            'A hive tool is one of the small essentials every beekeeper reaches for. Use it to lift '
            'frames, separate boxes and keep your apiary work organised.\n\n'
            'An affordable addition to any beekeeping toolkit.'
        ),
    },
    {
        'category': 'beeswax-by-products',
        'name': 'Pure Beeswax Blocks – 1 kg',
        'slug': 'pure-beeswax-blocks-1kg',
        'price': Decimal('15000.00'),
        'unit': '1 kg pack',
        'stock': 40,
        'is_featured': True,
        'image': 'products/pure-beeswax-blocks-1kg.jpg',
        'short_description': (
            'Clean, natural beeswax for candle making, wood care, cosmetics and craft projects.'
        ),
        'description': (
            'Our beeswax is a natural by-product of honey harvesting and is cleaned and prepared for '
            'practical use. It is well suited to candle making, natural wood finishes, balms and '
            'other small craft projects.\n\n'
            'Supplied in blocks. Contact us for larger quantities or bulk pricing.'
        ),
    },
]


class Command(BaseCommand):
    help = 'Create the starter categories and products for the Malandula shop.'

    def handle(self, *args, **options):
        categories = {}
        for data in CATEGORIES:
            category, _ = Category.objects.update_or_create(
                slug=data['slug'],
                defaults={
                    'name': data['name'],
                    'description': data['description'],
                    'icon': data['icon'],
                    'order': data['order'],
                },
            )
            categories[category.slug] = category
            self.stdout.write(f'Category ready: {category.name}')

        created_count = 0
        for data in PRODUCTS:
            category = categories[data['category']]
            _, created = Product.objects.update_or_create(
                slug=data['slug'],
                defaults={
                    'category': category,
                    'name': data['name'],
                    'short_description': data['short_description'],
                    'description': data['description'],
                    'price': data['price'],
                    'unit': data['unit'],
                    'stock': data['stock'],
                    'is_featured': data['is_featured'],
                    'is_active': True,
                    'image': data['image'],
                },
            )
            if created:
                created_count += 1
            self.stdout.write(f'Product ready: {data["name"]}')

        self.stdout.write(self.style.SUCCESS(
            f'Store seeded successfully. {len(PRODUCTS)} products available '
            f'({created_count} newly created).'
        ))
