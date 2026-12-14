from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import models, transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from gallery.models import GalleryImage
from learning.models import FAQ
from videos.models import Video

from .cart import Cart
from .forms import (
    AddressForm,
    BulkEnquiryForm,
    CheckoutForm,
    ContactForm,
    CustomerLoginForm,
    CustomerPasswordChangeForm,
    CustomerProfileForm,
    CustomerRegistrationForm,
    NewsletterForm,
    OrderTrackingForm,
    ProductReviewForm,
)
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
    Promotion,
    Testimonial,
    WishlistItem,
)
from .pricing import attach_pricing


COMPARE_SESSION_KEY = 'compare'
MAX_COMPARE_ITEMS = 4


def _safe_next(request, fallback, field='next'):
    next_url = request.POST.get(field, '') or request.GET.get(field, '')
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return fallback


def _normalise_phone(value):
    return ''.join(character for character in (value or '') if character.isdigit())


def _business_info():
    return BusinessInfo.objects.first()


def _compare_ids(request):
    ids = request.session.get(COMPARE_SESSION_KEY, [])
    return [int(item) for item in ids if str(item).isdigit()][:MAX_COMPARE_ITEMS]


def _save_compare_ids(request, ids):
    request.session[COMPARE_SESSION_KEY] = [int(item) for item in ids[:MAX_COMPARE_ITEMS]]
    request.session.modified = True


def _customer_can_review(user, product):
    if not user.is_authenticated:
        return False
    return OrderItem.objects.filter(
        product=product,
        order__user=user,
        order__status='delivered',
    ).exists()


def home(request):
    featured_products = attach_pricing(
        Product.objects.filter(
            is_active=True,
            is_featured=True,
        ).select_related('category')[:8]
    )
    offers = Promotion.objects.filter(
        is_active=True,
        starts_at__lte=timezone.now(),
        ends_at__gte=timezone.now(),
    ).prefetch_related('products')[:3]
    categories = Category.objects.all()
    honey_products = attach_pricing(
        Product.objects.filter(is_active=True, category__slug='natural-honey')
        .select_related('category').order_by('-is_featured', '-created_at')[:4]
    )
    equipment_products = attach_pricing(
        Product.objects.filter(is_active=True, category__slug='beekeeping-equipment')
        .select_related('category').order_by('-is_featured', '-created_at')[:4]
    )
    featured_videos = Video.published.select_related('category').order_by('-created_at')[:3]
    featured_gallery_images = GalleryImage.published.filter(
        show_on_home=True,
    ).select_related('category')[:6]
    testimonials = Testimonial.approved.filter(is_featured=True)[:3]
    updates = NewsletterMessage.objects.filter(status='published')[:3]
    return render(request, 'store/home.html', {
        'featured_products': featured_products,
        'offers': offers,
        'categories': categories,
        'honey_products': honey_products,
        'equipment_products': equipment_products,
        'featured_videos': featured_videos,
        'featured_gallery_images': featured_gallery_images,
        'testimonials': testimonials,
        'updates': updates,
        'contact_form': ContactForm(),
        'newsletter_form': NewsletterForm(),
        'business': _business_info(),
    })


def shop(request):
    products = Product.objects.filter(is_active=True).select_related('category')
    categories = Category.objects.all()

    category_slug = request.GET.get('category', '').strip()
    query = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', 'featured')
    show_offers = request.GET.get('offers') == '1'
    active_category = None

    if category_slug:
        active_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=active_category)

    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(short_description__icontains=query)
            | Q(description__icontains=query)
            | Q(specifications__icontains=query)
            | Q(category__name__icontains=query)
        )

    products = attach_pricing(products)

    if show_offers:
        products = [product for product in products if product.on_offer]

    if sort == 'price_asc':
        products.sort(key=lambda product: product.display_price)
    elif sort == 'price_desc':
        products.sort(key=lambda product: product.display_price, reverse=True)
    elif sort == 'newest':
        products.sort(key=lambda product: product.created_at, reverse=True)
    else:
        products.sort(key=lambda product: (not product.is_featured, product.name))

    paginator = Paginator(products, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    canonical_url = request.build_absolute_uri(request.path)
    if active_category:
        canonical_url = f'{canonical_url}?category={active_category.slug}'

    return render(request, 'store/shop.html', {
        'page_obj': page_obj,
        'products': page_obj.object_list,
        'categories': categories,
        'active_category': active_category,
        'query': query,
        'sort': sort,
        'show_offers': show_offers,
        'querystring': params.urlencode(),
        'canonical_url': canonical_url,
    })


def offers(request):
    now = timezone.now()
    promotions = Promotion.objects.filter(
        is_active=True,
        starts_at__lte=now,
        ends_at__gte=now,
    ).prefetch_related('products')
    products = attach_pricing(
        Product.objects.filter(
            is_active=True,
            promotions__in=promotions,
        ).distinct().select_related('category')
    )
    return render(request, 'store/offers.html', {
        'promotions': promotions,
        'products': products,
    })


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related('category'),
        slug=slug,
        is_active=True,
    )
    attach_pricing([product])
    related_products = attach_pricing(
        Product.objects.filter(
            is_active=True,
            category=product.category,
        ).exclude(pk=product.pk).select_related('category')[:4]
    )
    reviews = product.reviews.select_related('user').filter(
        is_approved=True,
    ).order_by('-created_at')[:6]
    review_stats = product.reviews.filter(is_approved=True).aggregate(
        count=models.Count('id'),
        average=models.Avg('rating'),
    )

    product_url = request.build_absolute_uri(product.get_absolute_url())
    image_path = product.image.url if product.image else static('images/product-placeholder.jpg')
    product_schema = {
        '@context': 'https://schema.org',
        '@type': 'Product',
        'name': product.name,
        'description': product.short_description,
        'image': request.build_absolute_uri(image_path),
        'url': product_url,
        'sku': product.slug,
        'brand': {'@type': 'Brand', 'name': 'Malandula Enterprise'},
        'offers': {
            '@type': 'Offer',
            'url': product_url,
            'price': str(product.display_price),
            'priceCurrency': 'MWK',
            'availability': (
                'https://schema.org/InStock'
                if product.in_stock
                else 'https://schema.org/OutOfStock'
            ),
        },
    }
    in_wishlist = False
    if request.user.is_authenticated:
        in_wishlist = WishlistItem.objects.filter(
            user=request.user,
            product=product,
        ).exists()

    return render(request, 'store/product_detail.html', {
        'product': product,
        'related_products': related_products,
        'reviews': reviews,
        'review_stats': review_stats,
        'review_form': ProductReviewForm(),
        'can_review': _customer_can_review(request.user, product),
        'in_wishlist': in_wishlist,
        'in_compare': product.pk in _compare_ids(request),
        'share_url': product_url,
        'og_image_url': request.build_absolute_uri(image_path),
        'product_schema': product_schema,
    })


@require_POST
def product_review(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    if not request.user.is_authenticated:
        messages.info(request, 'Log in to review products you have purchased.')
        return redirect(f"{reverse('store:login')}?next={product.get_absolute_url()}")
    if not _customer_can_review(request.user, product):
        messages.error(
            request,
            'Reviews can only be submitted for products from a delivered order.',
        )
        return redirect(product.get_absolute_url())
    form = ProductReviewForm(request.POST)
    if form.is_valid():
        review, created = ProductReview.objects.update_or_create(
            user=request.user,
            product=product,
            defaults={
                'rating': form.cleaned_data['rating'],
                'title': form.cleaned_data['title'],
                'body': form.cleaned_data['body'],
                'is_approved': False,
            },
        )
        message = (
            'Thank you. Your review has been submitted for approval.'
            if created
            else 'Thank you. Your review has been updated and awaits approval.'
        )
        messages.success(request, message)
    else:
        messages.error(request, 'Please check your review and try again.')
    return redirect(product.get_absolute_url())


def cart_detail(request):
    cart = Cart(request)
    return render(request, 'store/cart.html', {'cart': cart})


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, is_active=True)
    buy_now = request.POST.get('buy_now') == '1'
    fallback = reverse('store:checkout') if buy_now else reverse('store:cart')
    next_url = fallback if buy_now else _safe_next(request, fallback)

    quantity = request.POST.get('quantity', 1)
    override = request.POST.get('override') == 'true'

    if cart.add(product, quantity=quantity, override=override):
        messages.success(request, f'“{product.name}” was added to your cart.')
    else:
        messages.error(request, 'Sorry, this product is currently out of stock.')

    if buy_now and len(cart) == 0:
        return redirect('store:cart')

    return redirect(next_url)


@require_POST
def cart_update(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, is_active=True)
    quantity = request.POST.get('quantity', 1)

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        quantity = 1

    if quantity <= 0:
        cart.remove(product)
        messages.info(request, f'“{product.name}” was removed from your cart.')
    else:
        cart.add(product, quantity=quantity, override=True)
        messages.success(request, 'Your cart was updated.')

    return redirect('store:cart')


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    product = Product.objects.filter(id=product_id).first()
    cart.remove(product_id)
    if product:
        messages.info(request, f'“{product.name}” was removed from your cart.')
    return redirect('store:cart')


def checkout(request):
    cart = Cart(request)
    if len(cart) == 0:
        messages.info(request, 'Your cart is empty. Add a product before checking out.')
        return redirect('store:shop')

    delivery_areas = DeliveryArea.objects.filter(is_active=True)
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            area = form.cleaned_data['delivery_area']
            product_ids = [str(item['product'].pk) for item in cart]
            try:
                with transaction.atomic():
                    products = list(
                        Product.objects.select_for_update().filter(
                            pk__in=product_ids,
                            is_active=True,
                        )
                    )
                    products_by_id = {str(product.pk): product for product in products}
                    quantities = {
                        str(item['product'].pk): int(item['quantity']) for item in cart
                    }
                    if len(products_by_id) != len(quantities):
                        raise ValidationError(
                            'One of the products is no longer available. Please review your cart.'
                        )
                    for product_id, quantity in quantities.items():
                        if products_by_id[product_id].stock < quantity:
                            raise ValidationError(
                                f'Only {products_by_id[product_id].stock} of '
                                f'{products_by_id[product_id].name} remain in stock.'
                            )

                    attach_pricing(products)
                    subtotal = sum(
                        (products_by_id[pid].display_price * quantity)
                        for pid, quantity in quantities.items()
                    )
                    delivery_fee = area.fee
                    order = form.save(commit=False)
                    order.user = request.user if request.user.is_authenticated else None
                    order.location = area.name
                    order.delivery_area = area
                    order.delivery_address = form.cleaned_data['delivery_address']
                    order.delivery_instructions = form.cleaned_data['delivery_instructions']
                    order.subtotal = subtotal
                    order.delivery_fee = delivery_fee
                    order.total = subtotal + delivery_fee
                    if area.estimated_days:
                        order.estimated_delivery = timezone.now() + timedelta(
                            days=area.estimated_days
                        )
                    order.save()

                    for product_id, quantity in quantities.items():
                        product = products_by_id[product_id]
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            unit_price=product.display_price,
                            quantity=quantity,
                        )
                        Product.objects.filter(pk=product.pk).update(
                            stock=F('stock') - quantity
                        )
                    cart.clear()
            except ValidationError as error:
                messages.error(request, error.messages[0])
        else:
            messages.error(request, 'Please check the highlighted fields.')
        if 'order' in locals() and order.pk and not cart.cart:
            request.session['last_order_reference'] = order.reference
            messages.success(request, 'Thank you! Your order has been received.')
            return redirect('store:order_success')
    else:
        initial = {}
        if request.user.is_authenticated:
            profile = getattr(request.user, 'profile', None)
            initial = {
                'full_name': request.user.get_full_name() or request.user.get_username(),
                'email': request.user.email,
                'phone': profile.phone if profile else '',
                'delivery_area': profile.default_delivery_area if profile else None,
            }
        form = CheckoutForm(initial=initial)

    area_data = {
        str(area.pk): {
            'fee': str(area.fee),
            'days': area.estimated_days or 0,
            'instructions': area.instructions,
        }
        for area in delivery_areas
    }
    return render(request, 'store/checkout.html', {
        'form': form,
        'cart': cart,
        'delivery_areas': delivery_areas,
        'delivery_area_data': area_data,
    })


def order_success(request):
    reference = request.session.get('last_order_reference')
    order = None
    if reference:
        order = Order.objects.filter(reference=reference).prefetch_related('items').first()

    if not order:
        messages.info(request, 'Place an order to see your order confirmation here.')
        return redirect('store:shop')

    return render(request, 'store/order_success.html', {'order': order})


def track_order(request):
    form = OrderTrackingForm(request.POST or None)
    result = None
    if request.method == 'POST' and form.is_valid():
        reference = form.cleaned_data['reference']
        phone = _normalise_phone(form.cleaned_data['phone'])
        order = Order.objects.filter(reference__iexact=reference).prefetch_related(
            'items'
        ).first()
        if order and _normalise_phone(order.phone) == phone:
            result = order
        else:
            messages.error(
                request,
                'No order matched those details. Check the order number and phone number.',
            )
    return render(request, 'store/track_order.html', {
        'form': form,
        'result': result,
    })


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items')
    page_obj = Paginator(orders, 10).get_page(request.GET.get('page'))
    return render(request, 'store/order_history.html', {'page_obj': page_obj})


@login_required
def order_detail(request, reference):
    order = get_object_or_404(
        Order.objects.prefetch_related('items'),
        reference__iexact=reference,
        user=request.user,
    )
    return render(request, 'store/order_detail.html', {'order': order})


def register(request):
    if request.user.is_authenticated:
        return redirect('store:profile')
    if request.method == 'POST':
        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Welcome! Your account has been created.')
            return redirect(_safe_next(request, reverse('store:profile')))
    else:
        form = CustomerRegistrationForm()
    return render(request, 'store/register.html', {'form': form})


def customer_login(request):
    next_url = request.POST.get('next') or request.GET.get('next')
    wants_admin = bool(next_url) and next_url.startswith('/admin')

    if request.method == 'POST':
        form = CustomerLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_username()}.')
            if next_url:
                fallback = (
                    reverse('admin:index') if user.is_staff
                    else reverse('store:profile')
                )
                return redirect(_safe_next(request, fallback))
            return redirect('admin:index' if user.is_staff else 'store:profile')
    else:
        if request.user.is_authenticated:
            if request.user.is_staff:
                return redirect(_safe_next(request, reverse('admin:index')))
            if not wants_admin:
                return redirect('store:profile')
            # A customer account is already signed in but the visitor is trying
            # to open the admin dashboard. Show the login form so they can sign
            # in with an administrator account instead of bouncing to /account/.
            messages.info(
                request,
                'You are signed in as a customer account. Sign in with an '
                'administrator account below to open the admin dashboard.',
            )
        form = CustomerLoginForm(request)
    return render(request, 'store/login.html', {'form': form})


@require_POST
def customer_logout(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('store:home')


@login_required
def profile(request):
    addresses = request.user.addresses.select_related('delivery_area')
    notifications = request.user.notifications.select_related('order')[:8]
    orders = Order.objects.filter(user=request.user).prefetch_related('items')[:5]
    if request.method == 'POST':
        form = CustomerProfileForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('store:profile')
    else:
        form = CustomerProfileForm(request.user)
    return render(request, 'store/profile.html', {
        'form': form,
        'addresses': addresses,
        'notifications': notifications,
        'orders': orders,
    })


@login_required
def change_password(request):
    if request.method == 'POST':
        form = CustomerPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Your password has been changed.')
            return redirect('store:profile')
    else:
        form = CustomerPasswordChangeForm(request.user)
    return render(request, 'store/change_password.html', {'form': form})


@login_required
def address_create(request):
    if request.method == 'POST':
        form = AddressForm(request.POST)
        if form.is_valid():
            address = form.save(commit=False)
            address.user = request.user
            address.save()
            messages.success(request, 'Delivery address saved.')
            return redirect('store:profile')
    else:
        form = AddressForm()
    return render(request, 'store/address_form.html', {
        'form': form,
        'title': 'Add a delivery address',
    })


@login_required
def address_update(request, address_id):
    address = get_object_or_404(Address, id=address_id, user=request.user)
    if request.method == 'POST':
        form = AddressForm(request.POST, instance=address)
        if form.is_valid():
            form.save()
            messages.success(request, 'Delivery address updated.')
            return redirect('store:profile')
    else:
        form = AddressForm(instance=address)
    return render(request, 'store/address_form.html', {
        'form': form,
        'address': address,
        'title': 'Edit delivery address',
    })


@login_required
@require_POST
def address_delete(request, address_id):
    address = get_object_or_404(Address, id=address_id, user=request.user)
    address.delete()
    messages.info(request, 'Delivery address removed.')
    return redirect('store:profile')


@login_required
def wishlist(request):
    items = WishlistItem.objects.filter(user=request.user).select_related(
        'product', 'product__category'
    )
    attach_pricing([item.product for item in items])
    return render(request, 'store/wishlist.html', {'items': items})


@login_required
@require_POST
def wishlist_add(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    WishlistItem.objects.get_or_create(user=request.user, product=product)
    messages.success(request, f'“{product.name}” was saved to your wishlist.')
    return redirect(_safe_next(request, product.get_absolute_url()))


@login_required
@require_POST
def wishlist_remove(request, product_id):
    WishlistItem.objects.filter(user=request.user, product_id=product_id).delete()
    messages.info(request, 'Product removed from your wishlist.')
    return redirect(_safe_next(request, reverse('store:wishlist')))


@login_required
@require_POST
def wishlist_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    cart = Cart(request)
    if cart.add(product):
        WishlistItem.objects.filter(user=request.user, product=product).delete()
        messages.success(request, f'“{product.name}” was moved to your cart.')
    else:
        messages.error(request, 'Sorry, this product is currently out of stock.')
    return redirect(_safe_next(request, reverse('store:cart')))


@require_POST
def compare_add(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    ids = _compare_ids(request)
    if product.pk not in ids:
        if len(ids) >= MAX_COMPARE_ITEMS:
            messages.info(request, f'You can compare up to {MAX_COMPARE_ITEMS} products.')
        else:
            ids.append(product.pk)
            _save_compare_ids(request, ids)
            messages.success(request, f'“{product.name}” was added to comparison.')
    return redirect(_safe_next(request, reverse('store:compare')))


@require_POST
def compare_remove(request, product_id):
    ids = [item for item in _compare_ids(request) if item != int(product_id)]
    _save_compare_ids(request, ids)
    messages.info(request, 'Product removed from comparison.')
    return redirect(_safe_next(request, reverse('store:compare')))


@require_POST
def compare_clear(request):
    _save_compare_ids(request, [])
    messages.info(request, 'Comparison cleared.')
    return redirect('store:compare')


def compare(request):
    ids = _compare_ids(request)
    products = []
    if ids:
        by_id = {
            product.pk: product
            for product in Product.objects.filter(
                id__in=ids,
                is_active=True,
            ).select_related('category')
        }
        products = attach_pricing([by_id[pid] for pid in ids if pid in by_id])
    return render(request, 'store/compare.html', {'products': products})


def bulk_enquiry(request):
    if request.method == 'POST':
        form = BulkEnquiryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Your bulk supply request has been saved. Our team will follow up.',
            )
            return redirect('store:bulk_enquiry')
    else:
        form = BulkEnquiryForm()
    return render(request, 'store/bulk_enquiry.html', {
        'form': form,
        'business': _business_info(),
    })


def delivery_info(request):
    areas = DeliveryArea.objects.filter(is_active=True)
    return render(request, 'store/delivery_info.html', {
        'areas': areas,
        'business': _business_info(),
    })


def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            order = None
            reference = form.cleaned_data.get('order_reference', '').strip().upper()
            if reference:
                order = Order.objects.filter(reference__iexact=reference).first()
                if order and (
                    _normalise_phone(order.phone)
                    != _normalise_phone(form.cleaned_data.get('phone', ''))
                    or order.full_name.strip().lower()
                    != form.cleaned_data['name'].strip().lower()
                ):
                    order = None
            ContactMessage.objects.create(
                name=form.cleaned_data['name'],
                phone=form.cleaned_data['phone'],
                email=form.cleaned_data['email'],
                enquiry_type=form.cleaned_data['enquiry_type'],
                subject=form.cleaned_data['subject'],
                message=form.cleaned_data['message'],
                product=form.cleaned_data['product'],
                order=order,
            )
            messages.success(
                request,
                'Thank you for your message. We will get back to you as soon as possible.',
            )
            return redirect('store:contact')
    else:
        initial = {}
        if request.GET.get('product'):
            initial['product'] = request.GET['product']
            initial['enquiry_type'] = 'product'
        if request.GET.get('order'):
            initial['order_reference'] = request.GET['order']
            initial['enquiry_type'] = 'order'
        form = ContactForm(initial=initial)

    return render(request, 'store/contact.html', {
        'form': form,
        'faqs': FAQ.objects.filter(is_published=True)[:6],
        'business': _business_info(),
    })


@require_POST
def newsletter_subscribe(request):
    form = NewsletterForm(request.POST)
    if form.is_valid():
        email = form.cleaned_data['email']
        subscriber, created = NewsletterSubscriber.objects.get_or_create(email=email)
        if not subscriber.is_active:
            subscriber.is_active = True
            subscriber.unsubscribed_at = None
            subscriber.save(update_fields=['is_active', 'unsubscribed_at'])
        subscriber.source = 'website'
        subscriber.save(update_fields=['source'])
        messages.success(request, 'You are subscribed to business updates.')
    else:
        messages.error(request, 'Enter a valid email address to subscribe.')
    return redirect(_safe_next(request, reverse('store:home')))


def newsletter_list(request):
    messages_qs = NewsletterMessage.objects.filter(status='published')
    page_obj = Paginator(messages_qs, 8).get_page(request.GET.get('page'))
    return render(request, 'store/newsletter_list.html', {'page_obj': page_obj})


def newsletter_detail(request, slug):
    message = get_object_or_404(
        NewsletterMessage,
        slug=slug,
        status='published',
    )
    return render(request, 'store/newsletter_detail.html', {'update': message})


@login_required
def notifications(request):
    items = Paginator(
        request.user.notifications.select_related('order'),
        15,
    ).get_page(request.GET.get('page'))
    return render(request, 'store/notifications.html', {'page_obj': items})


@login_required
@require_POST
def notification_read(request, notification_id):
    notification = get_object_or_404(
        CustomerNotification,
        id=notification_id,
        user=request.user,
    )
    notification.mark_read()
    return redirect(_safe_next(request, reverse('store:notifications')))


def about(request):
    return render(request, 'store/about.html', {
        'business': _business_info(),
        'testimonials': Testimonial.approved.filter(is_featured=True)[:6],
    })


def services(request):
    return render(request, 'store/services.html', {
        'business': _business_info(),
    })
