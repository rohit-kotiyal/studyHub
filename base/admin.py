from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Course, CourseLesson, Message, Room, Topic, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'username', 'name', 'is_staff', 'is_active', 'date_joined')
    search_fields = ('email', 'username', 'name')
    ordering = ('-date_joined',)
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Profile', {'fields': ('name', 'bio', 'avatar')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Profile', {'fields': ('email', 'name', 'bio', 'avatar')}),
    )


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ('name', 'id')
    search_fields = ('name',)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'topic', 'host', 'created', 'updated')
    list_filter = ('topic', 'created')
    search_fields = ('name', 'description', 'host__username', 'topic__name')
    filter_horizontal = ('participants',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('short_message', 'user', 'room', 'created')
    list_filter = ('created', 'room')
    search_fields = ('message', 'user__username', 'room__name')

    @admin.display(description='Message')
    def short_message(self, obj):
        return obj.message[:60]


class CourseLessonInline(admin.TabularInline):
    model = CourseLesson
    extra = 1
    fields = ('order', 'title', 'summary', 'resource_url')


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'topic', 'difficulty', 'estimated_hours', 'creator', 'created')
    list_filter = ('difficulty', 'topic', 'created')
    search_fields = ('title', 'description', 'topic__name', 'creator__username')
    filter_horizontal = ('enrolled_users', 'study_rooms')
    inlines = [CourseLessonInline]


@admin.register(CourseLesson)
class CourseLessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'order', 'resource_url')
    list_filter = ('course',)
    search_fields = ('title', 'summary', 'course__title')
