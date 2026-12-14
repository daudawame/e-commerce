"""Forms for booking a training session and checking a booking."""

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.utils import timezone

from .models import (
    BOOKING_ACTIVE_STATUSES,
    SESSION_OPEN_STATUSES,
    LearningSettings,
    TrainingBooking,
    TrainingProgramme,
    TrainingSession,
    find_recent_duplicate,
    normalize_phone,
)


class TrainingBookingForm(forms.ModelForm):
    """Guest booking form; no customer account is required."""

    programme = forms.ModelChoiceField(
        queryset=TrainingProgramme.available.all(),
        label='Training programme',
        empty_label='Choose a training programme',
        widget=forms.Select(attrs={'class': 'form-select', 'data-programme-select': ''}),
        help_text='Choose the programme you would like to train in.',
    )
    session = forms.ModelChoiceField(
        queryset=TrainingSession.objects.none(),
        label='Available session',
        empty_label='Choose an available session',
        widget=forms.Select(attrs={'class': 'form-select', 'data-session-select': ''}),
        help_text='Dates are set by Malandula Enterprise. Choose the session that suits you.',
    )
    preferred_date = forms.DateField(
        label='Preferred session date',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        help_text='Filled automatically from the session you select.',
    )
    preferred_time = forms.TimeField(
        label='Preferred session time',
        widget=forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
        help_text='Filled automatically from the session you select.',
    )

    class Meta:
        model = TrainingBooking
        fields = (
            'full_name', 'phone', 'email', 'programme', 'session',
            'preferred_date', 'preferred_time', 'participants',
            'training_type', 'location', 'additional_information',
        )
        labels = {
            'full_name': 'Full name',
            'phone': 'Phone number',
            'email': 'Email address (optional)',
            'participants': 'Number of participants',
            'training_type': 'Training type',
            'location': 'Preferred location',
            'additional_information': 'Additional information',
        }
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'form-control', 'autocomplete': 'name',
                'placeholder': 'Your full name',
            }),
            'phone': forms.TelInput(attrs={
                'class': 'form-control', 'autocomplete': 'tel',
                'placeholder': 'e.g. 0999 324 743', 'inputmode': 'tel',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control', 'autocomplete': 'email',
                'placeholder': 'you@example.com (optional)',
            }),
            'participants': forms.NumberInput(attrs={
                'class': 'form-control', 'min': 1, 'max': 50, 'value': 1,
            }),
            'training_type': forms.Select(attrs={'class': 'form-select'}),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Where should the training take place?',
            }),
            'additional_information': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 3,
                'placeholder': 'Anything else we should know?',
            }),
        }

    def __init__(self, *args, programme=None, **kwargs):
        super().__init__(*args, **kwargs)
        sessions = TrainingSession.objects.select_related('programme').filter(
            status__in=SESSION_OPEN_STATUSES,
            date__gte=timezone.localdate(),
            programme__is_published=True,
            programme__is_available=True,
        )
        if programme is not None:
            sessions = sessions.filter(programme=programme)
            self.fields['programme'].initial = programme
        self.fields['session'].queryset = sessions.order_by('date', 'start_time')

        if self.data.get('programme'):
            try:
                selected_programme = TrainingProgramme.objects.get(
                    pk=self.data['programme'], is_published=True, is_available=True,
                )
            except (TrainingProgramme.DoesNotExist, ValueError, TypeError):
                selected_programme = None
            if selected_programme:
                self.fields['session'].queryset = sessions.filter(
                    programme=selected_programme
                )
                if not self.initial.get('training_type'):
                    self.initial['training_type'] = selected_programme.training_type
                if not self.initial.get('location'):
                    self.initial['location'] = selected_programme.location

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data.get('phone'))
        if not phone:
            raise ValidationError('Please enter a phone number so we can contact you.')
        return phone

    def clean_participants(self):
        participants = self.cleaned_data.get('participants')
        if participants and participants < 1:
            raise ValidationError('At least one participant is required.')
        return participants

    def clean(self):
        cleaned_data = super().clean()
        session = cleaned_data.get('session')
        programme = cleaned_data.get('programme')
        preferred_date = cleaned_data.get('preferred_date')
        preferred_time = cleaned_data.get('preferred_time')
        participants = cleaned_data.get('participants') or 1

        if session:
            if not session.is_bookable:
                self.add_error(
                    'session',
                    'This session is not open for booking. Please choose another one.',
                )
            elif programme and session.programme_id != programme.pk:
                self.add_error('session', 'Choose a session for the selected programme.')
            elif preferred_date and preferred_date != session.date:
                self.add_error(
                    'preferred_date',
                    'Use the date shown for the selected session.',
                )
            elif preferred_time and preferred_time != session.start_time:
                self.add_error(
                    'preferred_time',
                    'Use the start time shown for the selected session.',
                )

            taken = TrainingBooking.objects.filter(
                session=session,
                status__in=BOOKING_ACTIVE_STATUSES,
            ).aggregate(total=Sum('participants'))['total'] or 0
            if taken + participants > session.max_participants:
                self.add_error(
                    'participants',
                    'There are not enough places left in this session.',
                )

        if cleaned_data.get('phone') and session:
            if find_recent_duplicate(session, cleaned_data['phone']):
                self.add_error(
                    'phone',
                    'A booking for this session was just submitted with this number. '
                    'Please check your reference or contact us.',
                )
        return cleaned_data


class BookingLookupForm(forms.Form):
    """Look up a booking without exposing other customers' information."""

    reference = forms.CharField(
        max_length=24,
        label='Booking reference',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'MLD-20260101-ABC123',
            'autocomplete': 'off',
        }),
    )
    phone = forms.CharField(
        max_length=30,
        label='Phone number used for the booking',
        widget=forms.TelInput(attrs={
            'class': 'form-control', 'inputmode': 'tel',
            'placeholder': 'e.g. 0999 324 743',
        }),
    )

    def clean_reference(self):
        return str(self.cleaned_data['reference']).strip().upper()

    def clean_phone(self):
        return normalize_phone(self.cleaned_data['phone'])


def initial_status():
    """New bookings wait for approval when the administrator requires it."""
    from .models import BookingStatus

    if LearningSettings.current().require_booking_approval:
        return BookingStatus.PENDING
    return BookingStatus.CONFIRMED
