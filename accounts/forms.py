from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

ALLOWED_DISPLAY_PUNCTUATION = " -'.’"


class SignupForm(UserCreationForm):
    display_name = forms.CharField(
        max_length=150,
        label='Display name',
        help_text=(
            'The name other players see. Letters, spaces, hyphens, apostrophes '
            'and periods are allowed.'
        ),
    )
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('display_name', 'username', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop('password2', None)
        self.fields['username'].help_text = 'Letters, numbers and @/./+/-/_ only.'

    def clean_display_name(self):
        name = ' '.join(self.cleaned_data['display_name'].split())
        if not name:
            raise ValidationError('Enter a display name.')
        for character in name:
            if character.isalnum() or character in ALLOWED_DISPLAY_PUNCTUATION:
                continue
            raise ValidationError(
                'Use letters, numbers, spaces, hyphens, apostrophes and periods only.',
            )
        return name

    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('This email is already registered.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        display_name = self.cleaned_data['display_name']
        first, _, last = display_name.partition(' ')
        user.first_name = first
        user.last_name = last
        if commit:
            user.save()
        return user


class ProfileForm(forms.Form):
    display_name = forms.CharField(max_length=150, label='Display name')

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if user is not None and not self.is_bound:
            self.initial['display_name'] = user.get_full_name() or user.username

    def clean_display_name(self):
        name = ' '.join(self.cleaned_data['display_name'].split())
        if not name:
            raise ValidationError('Enter a display name.')
        for character in name:
            if character.isalnum() or character in ALLOWED_DISPLAY_PUNCTUATION:
                continue
            raise ValidationError(
                'Use letters, numbers, spaces, hyphens, apostrophes and periods only.',
            )
        return name
