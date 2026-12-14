from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from gallery.models import GalleryCategory
from learning.models import Article, ArticleCategory, TrainingProgramme
from store.models import Category, NewsletterMessage, Product
from videos.models import Video, VideoCategory


class StaticPageSitemap(Sitemap):
    """Stable, indexable pages that do not come from a database record."""

    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        return [
            'store:home',
            'store:shop',
            'store:offers',
            'store:delivery_info',
            'store:bulk_enquiry',
            'store:updates',
            'store:about',
            'store:services',
            'store:contact',
            'videos:home',
            'videos:categories',
            'learning:home',
            'learning:materials',
            'learning:articles',
            'learning:tutorials',
            'learning:programmes',
            'learning:sessions',
            'learning:faq',
            'gallery:home',
        ]

    def location(self, item):
        return reverse(item)


class CategorySitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.6

    def items(self):
        return Category.objects.all()

    def location(self, item):
        return item.get_absolute_url()


class ProductSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.7

    def items(self):
        return Product.objects.filter(is_active=True).select_related('category')

    def location(self, item):
        return item.get_absolute_url()

    def lastmod(self, item):
        return item.updated_at


class NewsletterSitemap(Sitemap):
    changefreq = 'monthly'
    priority = 0.5

    def items(self):
        return NewsletterMessage.objects.filter(status='published')

    def location(self, item):
        return item.get_absolute_url()

    def lastmod(self, item):
        return item.updated_at


class VideoSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.6

    def items(self):
        return Video.published.select_related('category')

    def location(self, item):
        return item.get_absolute_url()

    def lastmod(self, item):
        return item.updated_at


class VideoCategorySitemap(Sitemap):
    changefreq = 'monthly'
    priority = 0.5

    def items(self):
        return VideoCategory.objects.all()

    def location(self, item):
        return item.get_absolute_url()


class ArticleSitemap(Sitemap):
    changefreq = 'monthly'
    priority = 0.6

    def items(self):
        return Article.published.select_related('category')

    def location(self, item):
        return item.get_absolute_url()

    def lastmod(self, item):
        return item.updated_at


class ArticleCategorySitemap(Sitemap):
    changefreq = 'monthly'
    priority = 0.5

    def items(self):
        return ArticleCategory.objects.all()

    def location(self, item):
        return item.get_absolute_url()


class TrainingProgrammeSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.7

    def items(self):
        return TrainingProgramme.available.select_related('category')

    def location(self, item):
        return item.get_absolute_url()

    def lastmod(self, item):
        return item.updated_at


class GalleryCategorySitemap(Sitemap):
    changefreq = 'monthly'
    priority = 0.5

    def items(self):
        return GalleryCategory.objects.all()

    def location(self, item):
        return item.get_absolute_url()


sitemaps = {
    'pages': StaticPageSitemap,
    'categories': CategorySitemap,
    'products': ProductSitemap,
    'updates': NewsletterSitemap,
    'videos': VideoSitemap,
    'video_categories': VideoCategorySitemap,
    'articles': ArticleSitemap,
    'article_categories': ArticleCategorySitemap,
    'training_programmes': TrainingProgrammeSitemap,
    'gallery_categories': GalleryCategorySitemap,
}
