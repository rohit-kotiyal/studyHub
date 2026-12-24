from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

from .models import Course, CourseLesson, Message, Room, User

MAX_AVATAR_SIZE_MB = 5


def _validate_avatar_file(avatar):
    if avatar and hasattr(avatar, 'size'):
        if avatar.size > MAX_AVATAR_SIZE_MB * 1024 * 1024:
            raise ValidationError(f'Avatar image must be smaller than {MAX_AVATAR_SIZE_MB} MB.')
    return avatar


class MyUserCreationForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'placeholder': 'you@example.com', 'autocomplete': 'email'}),
    )

    class Meta:
        model = User
        fields = ['name', 'username', 'email', 'avatar', 'bio', 'password1', 'password2']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Your full name'}),
            'username': forms.TextInput(attrs={'placeholder': 'e.g. alex_codes', 'autocomplete': 'username'}),
            'bio': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Tell others what you are studying...'}),
            'avatar': forms.ClearableFileInput(attrs={'id': 'avatar', 'accept': 'image/*'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].required = False
        self.fields['bio'].required = False
        self.fields['avatar'].required = False
        self.fields['password1'].widget.attrs.update({'placeholder': 'Create a strong password'})
        self.fields['password2'].widget.attrs.update({'placeholder': 'Confirm your password'})

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('An account with this email address already exists.')
        return email

    def clean_username(self):
        username = self.cleaned_data['username'].strip().lower()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('This username is already taken.')
        return username

    def clean_avatar(self):
        return _validate_avatar_file(self.cleaned_data.get('avatar'))


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'id': 'room_name', 'placeholder': 'e.g. Django REST API Study Group'}),
            'description': forms.Textarea(
                attrs={'id': 'room_description', 'rows': 4, 'placeholder': 'What will this room focus on?'}
            ),
        }

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if not name:
            raise ValidationError('Please provide a room name.')
        return name


class UserForm(forms.ModelForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'placeholder': 'you@example.com'}),
    )

    class Meta:
        model = User
        fields = ['avatar', 'name', 'username', 'email', 'bio']
        widgets = {
            'avatar': forms.ClearableFileInput(attrs={'id': 'avatar', 'accept': 'image/*'}),
            'name': forms.TextInput(attrs={'placeholder': 'Your full name'}),
            'username': forms.TextInput(attrs={'placeholder': 'Username'}),
            'bio': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Share your learning goals and interests...'}),
        }

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('Another account already uses this email address.')
        return email

    def clean_username(self):
        username = self.cleaned_data['username'].strip().lower()
        qs = User.objects.filter(username__iexact=username)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('This username is already taken.')
        return username

    def clean_avatar(self):
        return _validate_avatar_file(self.cleaned_data.get('avatar'))


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['message']
        widgets = {
            'message': forms.Textarea(
                attrs={
                    'rows': 1,
                    'placeholder': 'Write your message here... (Enter to send, Shift+Enter for new line)',
                }
            ),
        }

    def clean_message(self):
        body = self.cleaned_data.get('message', '').strip()
        if not body:
            raise ValidationError('Message cannot be empty.')
        return body


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['title', 'description', 'difficulty', 'estimated_hours', 'accent_color', 'thumbnail', 'study_rooms']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Python Fundamentals for Beginners'}),
            'description': forms.Textarea(
                attrs={'rows': 4, 'placeholder': 'What will learners build and understand in this course?'}
            ),
            'estimated_hours': forms.NumberInput(attrs={'min': 1, 'max': 500}),
            'thumbnail': forms.ClearableFileInput(attrs={'accept': 'image/*'}),
            'study_rooms': forms.SelectMultiple(attrs={'size': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['thumbnail'].required = False
        self.fields['study_rooms'].required = False

    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()
        if not title:
            raise ValidationError('Please provide a course title.')
        return title

    def clean_thumbnail(self):
        return _validate_avatar_file(self.cleaned_data.get('thumbnail'))


class CourseLessonForm(forms.ModelForm):
    class Meta:
        model = CourseLesson
        fields = ['order', 'title', 'summary', 'resource_url']
        widgets = {
            'order': forms.NumberInput(attrs={'min': 1}),
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Variables, Data Types & Control Flow'}),
            'summary': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Brief notes or key takeaways for this lesson...'}),
            'resource_url': forms.URLInput(attrs={'placeholder': 'https://docs.python.org/3/tutorial/'}),
        }

    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()
        if not title:
            raise ValidationError('Please provide a lesson title.')
        return title
