from django.contrib import admin

from .models import (
    Address,
    BulkEnquiry,
    BusinessInfo,
    Category,
    ContactMessage,
    CustomerNotification,
    DeliveryArea,
    NewsletterMessage,
    NewsletterSubscriber,
    Order,
    OrderItem,
    Product,
    ProductReview,
    Profile,
    Promotion,
    PromotionProduct,
    Testimonial,
    WishlistItem,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon', 'order', 'product_count')
    list_editable = ('order',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}

    @admin.display(description='Products')
    def product_count(self, obj):
        return obj.products.count()


class PromotionProductInline(admin.TabularInline):
    model = PromotionProduct
    extra = 1
    autocomplete_fields = ('product',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'category', 'price', 'current_price', 'unit', 'stock',
        'is_featured', 'is_active',
    )
    list_editable = ('price', 'stock', 'is_featured', 'is_active')
    list_filter = ('category', 'is_featured', 'is_active')
    search_fields = ('name', 'short_description', 'description', 'specifications')
    prepopulated_fields = {'slug': ('name',)}
    list_per_page = 20
    fieldsets = (
        ('Product details', {
            'fields': ('category', 'name', 'slug', 'short_description', 'description'),
        }),
        ('Specifications', {
            'fields': ('specifications',),
            'description': 'Enter one specification per line for product comparison.',
        }),
        ('Pricing and stock', {
            'fields': ('price', 'unit', 'stock'),
        }),
        ('Photo and visibility', {
            'fields': ('image', 'is_featured', 'is_active'),
        }),
    )

    @admin.display(description='Current price')
    def current_price(self, obj):
        return obj.current_price


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'is_live_now', 'discount_type', 'discount_value',
        'starts_at', 'ends_at', 'featured', 'is_active',
    )
    list_editable = ('featured', 'is_active')
    list_filter = ('is_active', 'featured', 'discount_type', 'starts_at', 'ends_at')
    search_fields = ('name', 'description', 'banner_text')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [PromotionProductInline]
    list_per_page = 20
    fieldsets = (
        ('Offer details', {
            'fields': ('name', 'slug', 'description', 'banner', 'banner_text', 'featured'),
        }),
        ('Discount', {
            'fields': ('discount_type', 'discount_value'),
            'description': (
                'Add products using the Products section below. An exact price '
                'there overrides the percentage or fixed discount.'
            ),
        }),
        ('Schedule and visibility', {
            'fields': ('starts_at', 'ends_at', 'is_active'),
        }),
    )

    @admin.display(description='Live now', boolean=True)
    def is_live_now(self, obj):
        return obj.is_live()


@admin.register(DeliveryArea)
class DeliveryAreaAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'fee', 'estimated_days', 'is_active', 'order',
    )
    list_editable = ('fee', 'estimated_days', 'is_active', 'order')
    list_filter = ('is_active',)
    search_fields = ('name', 'instructions')
    prepopulated_fields = {'slug': ('name',)}
    list_per_page = 25


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'unit_price', 'quantity', 'line_total')

    @admin.display(description='Line total')
    def line_total(self, obj):
        return obj.line_total


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'reference', 'full_name', 'phone', 'delivery_area', 'subtotal',
        'delivery_fee', 'total', 'status', 'delivery_status', 'created_at',
    )
    list_filter = ('status', 'delivery_status', 'delivery_area', 'payment_method', 'created_at')
    search_fields = (
        'reference', 'full_name', 'phone', 'email', 'location',
        'delivery_address', 'dispatch_reference',
    )
    readonly_fields = (
        'reference', 'user', 'location', 'subtotal', 'delivery_fee', 'total',
        'dispatched_at', 'delivered_at', 'status_updated_at', 'created_at', 'updated_at',
    )
    inlines = [OrderItemInline]
    date_hierarchy = 'created_at'
    list_per_page = 25
    autocomplete_fields = ('delivery_area',)
    fieldsets = (
        ('Customer', {
            'fields': ('reference', 'user', 'full_name', 'phone', 'email'),
        }),
        ('Delivery', {
            'fields': (
                'delivery_area', 'location', 'delivery_address',
                'delivery_instructions', 'delivery_fee', 'estimated_delivery',
                'delivery_status', 'dispatch_reference', 'dispatched_at', 'delivered_at',
            ),
        }),
        ('Payment and totals', {
            'fields': ('payment_method', 'subtotal', 'total'),
        }),
        ('Progress', {
            'fields': ('status', 'status_updated_at', 'notes', 'created_at', 'updated_at'),
        }),
    )


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = (
        'subject', 'name', 'enquiry_type', 'status', 'phone', 'email',
        'is_read', 'created_at',
    )
    list_filter = ('enquiry_type', 'status', 'is_read', 'created_at')
    search_fields = (
        'name', 'phone', 'email', 'subject', 'message', 'admin_response',
    )
    readonly_fields = (
        'name', 'phone', 'email', 'enquiry_type', 'subject', 'message',
        'product', 'order', 'created_at', 'responded_at',
    )
    list_editable = ('is_read', 'status')
    list_per_page = 25
    fieldsets = (
        ('Customer message', {
            'fields': (
                'name', 'phone', 'email', 'enquiry_type', 'subject', 'message',
                'product', 'order', 'created_at',
            ),
        }),
        ('Response', {
            'fields': ('status', 'is_read', 'admin_response', 'responded_at'),
        }),
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'default_delivery_area', 'updated_at')
    search_fields = ('user__username', 'user__email', 'phone')
    autocomplete_fields = ('default_delivery_area',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = (
        'recipient_name', 'user', 'label', 'delivery_area', 'is_default', 'updated_at',
    )
    list_filter = ('label', 'is_default', 'delivery_area')
    search_fields = (
        'user__username', 'recipient_name', 'phone', 'address_line',
    )
    autocomplete_fields = ('delivery_area',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__username', 'product__name')
    readonly_fields = ('created_at',)


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = (
        'product', 'user', 'rating', 'is_approved', 'created_at',
    )
    list_filter = ('is_approved', 'rating', 'created_at')
    search_fields = ('product__name', 'user__username', 'title', 'body')
    list_editable = ('is_approved',)
    readonly_fields = ('user', 'product', 'created_at', 'updated_at')


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'business', 'location', 'is_approved', 'is_featured', 'created_at',
    )
    list_filter = ('is_approved', 'is_featured', 'created_at')
    search_fields = ('name', 'business', 'location', 'message')
    list_editable = ('is_approved', 'is_featured')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ('email', 'is_active', 'subscribed_at', 'source')
    list_filter = ('is_active', 'subscribed_at')
    search_fields = ('email', 'source')
    list_editable = ('is_active',)
    readonly_fields = ('subscribed_at', 'unsubscribed_at')


@admin.register(NewsletterMessage)
class NewsletterMessageAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'created_by', 'published_at', 'updated_at')
    list_filter = ('status', 'published_at')
    search_fields = ('title', 'summary', 'body')
    prepopulated_fields = {'slug': ('title',)}
    list_editable = ('status',)
    readonly_fields = ('created_by', 'published_at', 'created_at', 'updated_at')

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(BulkEnquiry)
class BulkEnquiryAdmin(admin.ModelAdmin):
    list_display = (
        'business_name', 'contact_person', 'product_requested', 'quantity',
        'status', 'agreed_price', 'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = (
        'business_name', 'contact_person', 'phone', 'email',
        'product_requested', 'delivery_location',
    )
    readonly_fields = ('created_at', 'updated_at', 'responded_at')
    list_per_page = 25
    fieldsets = (
        ('Request', {
            'fields': (
                'business_name', 'contact_person', 'phone', 'email',
                'product', 'product_requested', 'quantity', 'delivery_location',
                'additional_information', 'created_at',
            ),
        }),
        ('Administrator response', {
            'fields': (
                'status', 'agreed_price', 'admin_response', 'converted_order',
                'responded_at', 'updated_at',
            ),
        }),
    )


@admin.register(CustomerNotification)
class CustomerNotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'kind', 'order', 'is_read', 'created_at')
    list_filter = ('kind', 'is_read', 'created_at')
    search_fields = ('title', 'message', 'user__username', 'order__reference')
    readonly_fields = (
        'user', 'order', 'kind', 'title', 'message', 'related_url', 'created_at',
    )
    list_editable = ('is_read',)


@admin.register(BusinessInfo)
class BusinessInfoAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'phone', 'location', 'updated_at')
    readonly_fields = ('updated_at',)
    fieldsets = (
        ('Business identity', {
            'fields': ('business_name', 'tagline', 'about_text'),
        }),
        ('Location and contact', {
            'fields': (
                'location', 'address', 'phone', 'whatsapp_number', 'email',
                'opening_hours', 'map_url',
            ),
        }),
        ('Customer policies', {
            'fields': ('delivery_policy', 'returns_policy'),
        }),
        ('Social links', {
            'fields': ('facebook_url', 'instagram_url'),
        }),
    )

    def has_add_permission(self, request):
        return not BusinessInfo.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.site_header = 'Malandula Enterprise — Store Manager'
admin.site.site_title = 'Malandula Enterprise'
admin.site.index_title = 'Manage your shop'
