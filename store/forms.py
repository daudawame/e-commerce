import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    UserCreationForm,
)

from .models import (
    Address,
    BulkEnquiry,
    ContactMessage,
    DeliveryArea,
    NewsletterSubscriber,
    Order,
    Product,
    ProductReview,
    Profile,
)


PHONE_PATTERN = re.compile(r'^[+\d][\d\s-]{6,}$')


def _control(placeholder='', **extra):
    attrs = {'class': 'form-control'}
    if placeholder:
        attrs['placeholder'] = placeholder
    attrs.update(extra)
    return attrs


class CheckoutForm(forms.ModelForm):
    delivery_area = forms.ModelChoiceField(
        queryset=DeliveryArea.objects.filter(is_active=True),
        empty_label='Select a delivery area',
        widget=forms.Select(attrs=_control()),
        help_text='Delivery charges are set by Malandula Enterprise.',
    )
    delivery_address = forms.CharField(
        widget=forms.Textarea(attrs=_control(
            'Street, village, landmark and town',
            rows=3,
            autocomplete='street-address',
        )),
        help_text='Include a landmark so we can find you quickly.',
    )
    delivery_instructions = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs=_control(
            'Optional delivery instructions',
            rows=2,
        )),
    )

    class Meta:
        model = Order
        fields = [
            'full_name', 'phone', 'email', 'delivery_area', 'delivery_address',
            'delivery_instructions', 'payment_method', 'notes',
        ]
        widgets = {
            'full_name': forms.TextInput(attrs=_control('Your full name', autocomplete='name')),
            'phone': forms.TextInput(attrs=_control('e.g. 0999 324 743', autocomplete='tel')),
            'email': forms.EmailInput(attrs=_control('you@example.com (optional)', autocomplete='email')),
            'payment_method': forms.RadioSelect(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs=_control(
                'Anything we should know about your order? (optional)',
                rows=3,
            )),
        }
        labels = {
            'full_name': 'Full name',
            'phone': 'Phone number',
            'email': 'Email address',
            'delivery_area': 'Delivery location',
            'delivery_address': 'Delivery address',
            'delivery_instructions': 'Delivery instructions',
            'payment_method': 'Preferred payment method',
            'notes': 'Order notes',
        }

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        if not PHONE_PATTERN.match(phone):
            raise forms.ValidationError('Enter a valid phone number.')
        return phone


class ContactForm(forms.Form):
    ENQUIRY_CHOICES = ContactMessage.ENQUIRY_CHOICES

    name = forms.CharField(
        max_length=160,
        widget=forms.TextInput(attrs=_control('Your name', autocomplete='name')),
    )
    phone = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs=_control('Phone number (optional)', autocomplete='tel')),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs=_control('Email address (optional)', autocomplete='email')),
    )
    enquiry_type = forms.ChoiceField(
        choices=ENQUIRY_CHOICES,
        widget=forms.Select(attrs=_control()),
    )
    product = forms.ModelChoiceField(
        queryset=Product.objects.filter(is_active=True),
        required=False,
        empty_label='Select a product (optional)',
        widget=forms.Select(attrs=_control()),
    )
    order_reference = forms.CharField(
        max_length=24,
        required=False,
        widget=forms.TextInput(attrs=_control('Order number, e.g. MAL-20260101-ABCD')),
    )
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs=_control('How can we help?')),
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs=_control(
            'Tell us a little about what you need...',
            rows=5,
        )),
    )


class CustomerLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update(_control('Username or email'))
        self.fields['password'].widget.attrs.update(_control('Password'))


class CustomerRegistrationForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs=_control('you@example.com', autocomplete='email')),
    )
    phone = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs=_control('e.g. 0999 324 743', autocomplete='tel')),
    )

    class Meta:
        model = get_user_model()
        fields = ('username', 'email', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs=_control('Choose a username', autocomplete='username')),
        }

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        User = get_user_model()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            Profile.objects.update_or_create(
                user=user,
                defaults={'phone': self.cleaned_data.get('phone', '')},
            )
        return user


class CustomerProfileForm(forms.Form):
    first_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs=_control('First name', autocomplete='given-name')),
    )
    last_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs=_control('Last name', autocomplete='family-name')),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs=_control('Email address', autocomplete='email')),
    )
    phone = forms.CharField(
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs=_control('Phone number', autocomplete='tel')),
    )
    default_delivery_area = forms.ModelChoiceField(
        queryset=DeliveryArea.objects.filter(is_active=True),
        required=False,
        empty_label='No default area selected',
        widget=forms.Select(attrs=_control()),
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        profile, _ = Profile.objects.get_or_create(user=user)
        self.fields['first_name'].initial = user.first_name
        self.fields['last_name'].initial = user.last_name
        self.fields['email'].initial = user.email
        self.fields['phone'].initial = profile.phone
        self.fields['default_delivery_area'].initial = profile.default_delivery_area

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        User = get_user_model()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError('That email address is already in use.')
        return email

    def save(self):
        self.user.first_name = self.cleaned_data['first_name']
        self.user.last_name = self.cleaned_data['last_name']
        self.user.email = self.cleaned_data['email']
        self.user.save(update_fields=['first_name', 'last_name', 'email'])
        profile, _ = Profile.objects.get_or_create(user=self.user)
        profile.phone = self.cleaned_data['phone']
        profile.default_delivery_area = self.cleaned_data['default_delivery_area']
        profile.save()
        return self.user


class CustomerPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update(_control())


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = [
            'label', 'recipient_name', 'phone', 'delivery_area',
            'address_line', 'delivery_instructions', 'is_default',
        ]
        widgets = {
            'label': forms.Select(attrs=_control()),
            'recipient_name': forms.TextInput(attrs=_control('Recipient name')),
            'phone': forms.TextInput(attrs=_control('Phone number', autocomplete='tel')),
            'delivery_area': forms.Select(attrs=_control()),
            'address_line': forms.Textarea(attrs=_control('Full delivery address', rows=3)),
            'delivery_instructions': forms.Textarea(attrs=_control('Optional instructions', rows=2)),
            'is_default': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class OrderTrackingForm(forms.Form):
    reference = forms.CharField(
        max_length=24,
        label='Order number',
        widget=forms.TextInput(attrs=_control('e.g. MAL-20260101-ABCD')),
    )
    phone = forms.CharField(
        max_length=30,
        label='Phone number',
        widget=forms.TextInput(attrs=_control('Phone used when ordering', autocomplete='tel')),
    )

    def clean_reference(self):
        return self.cleaned_data['reference'].strip().upper()

    def clean_phone(self):
        return self.cleaned_data['phone'].strip()


class ProductReviewForm(forms.ModelForm):
    class Meta:
        model = ProductReview
        fields = ('rating', 'title', 'body')
        widgets = {
            'rating': forms.Select(attrs=_control()),
            'title': forms.TextInput(attrs=_control('Short summary (optional)')),
            'body': forms.Textarea(attrs=_control('Tell others about the product', rows=4)),
        }


class BulkEnquiryForm(forms.ModelForm):
    class Meta:
        model = BulkEnquiry
        fields = [
            'business_name', 'contact_person', 'phone', 'email', 'product',
            'product_requested', 'quantity', 'delivery_location',
            'additional_information',
        ]
        widgets = {
            'business_name': forms.TextInput(attrs=_control('Business or organisation name')),
            'contact_person': forms.TextInput(attrs=_control('Contact person')),
            'phone': forms.TextInput(attrs=_control('Phone number', autocomplete='tel')),
            'email': forms.EmailInput(attrs=_control('Email address (optional)', autocomplete='email')),
            'product': forms.Select(attrs=_control()),
            'product_requested': forms.TextInput(attrs=_control('Product and size/type required')),
            'quantity': forms.NumberInput(attrs=_control('Quantity required', min=1)),
            'delivery_location': forms.TextInput(attrs=_control('Town or delivery location')),
            'additional_information': forms.Textarea(attrs=_control('Anything else we should know', rows=4)),
        }

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        if not PHONE_PATTERN.match(phone):
            raise forms.ValidationError('Enter a valid phone number.')
        return phone

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get('product') and not cleaned_data.get('product_requested'):
            self.add_error(
                'product_requested',
                'Choose a product or type the product you need.',
            )
        return cleaned_data


class NewsletterForm(forms.ModelForm):
    class Meta:
        model = NewsletterSubscriber
        fields = ('email',)
        widgets = {
            'email': forms.EmailInput(attrs=_control('Your email address', autocomplete='email')),
        }

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()
