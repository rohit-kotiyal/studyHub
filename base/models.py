from django.contrib.auth.models import AbstractUser
from django.db import models
from django.templatetags.static import static


class User(AbstractUser):
    name = models.CharField(max_length=200, null=True, blank=True)
    email = models.EmailField(unique=True, null=True)
    bio = models.TextField(null=True, blank=True, default='')
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    @property
    def display_name(self):
        return self.name or self.username

    @property
    def avatar_url(self):
        if self.avatar and self.avatar.name and self.avatar.name != 'avatar.svg':
            try:
                if self.avatar.storage.exists(self.avatar.name):
                    return self.avatar.url
            except ValueError:
                pass
        return static('images/avatar.svg')

    def __str__(self):
        return self.username


class Topic(models.Model):
    name = models.CharField(max_length=100, db_index=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Room(models.Model):
    host = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='hosted_rooms')
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True)
    name = models.CharField(max_length=200, db_index=True)
    description = models.TextField(null=True, blank=True)
    participants = models.ManyToManyField(User, related_name='joined_rooms', blank=True)
    updated = models.DateTimeField(auto_now=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-updated', '-created']

    def __str__(self):
        return self.name


class Message(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    message = models.TextField()
    updated = models.DateTimeField(auto_now=True)
    created = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['created']

    def __str__(self):
        return self.message[:50]


class Course(models.Model):
    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]

    ACCENT_CHOICES = [
        ('cyan', 'Cyan'),
        ('indigo', 'Indigo'),
        ('emerald', 'Emerald'),
        ('amber', 'Amber'),
        ('rose', 'Rose'),
        ('violet', 'Violet'),
    ]

    creator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_courses')
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, related_name='courses')
    title = models.CharField(max_length=200, db_index=True)
    description = models.TextField()
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='beginner')
    estimated_hours = models.PositiveSmallIntegerField(default=4)
    accent_color = models.CharField(max_length=20, choices=ACCENT_CHOICES, default='cyan')
    thumbnail = models.ImageField(upload_to='courses/', null=True, blank=True)
    enrolled_users = models.ManyToManyField(User, related_name='enrolled_courses', blank=True)
    study_rooms = models.ManyToManyField(Room, related_name='courses', blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created']

    @property
    def thumbnail_url(self):
        if self.thumbnail and self.thumbnail.name:
            try:
                if self.thumbnail.storage.exists(self.thumbnail.name):
                    return self.thumbnail.url
            except ValueError:
                pass
        return ''

    def __str__(self):
        return self.title


class CourseLesson(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=200)
    summary = models.TextField(blank=True, default='')
    resource_url = models.URLField(blank=True, default='')
    order = models.PositiveIntegerField(default=1)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created']

    def __str__(self):
        return f'{self.order}. {self.title}'
