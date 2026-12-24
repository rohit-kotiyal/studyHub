from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CourseForm, CourseLessonForm, MessageForm, MyUserCreationForm, RoomForm, UserForm
from .models import Course, CourseLesson, Message, Room, Topic, User


def _get_or_create_topic(raw_name):
    name = (raw_name or '').strip()
    if not name:
        return None
    topic = Topic.objects.filter(name__iexact=name).first()
    if topic:
        return topic
    return Topic.objects.create(name=name[:100])


def loginPage(request):
    if request.user.is_authenticated:
        return redirect('home')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        email = (request.POST.get('email') or '').strip().lower()
        password = request.POST.get('password') or ''

        if not email or not password:
            messages.error(request, 'Please enter both your email and password.')
        else:
            user = authenticate(request, email=email, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.display_name}!')
                if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                    return redirect(next_url)
                return redirect('home')
            messages.error(request, 'Invalid email or password.')

    context = {'page': 'login', 'next': next_url}
    return render(request, 'base/login_register.html', context)


def logoutUser(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')


def registerPage(request):
    if request.user.is_authenticated:
        return redirect('home')

    form = MyUserCreationForm()

    if request.method == 'POST':
        form = MyUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            user.username = user.username.strip().lower()
            user.email = user.email.strip().lower()
            user.save()
            login(request, user)
            messages.success(request, f'Welcome to StudyHub, {user.display_name}!')
            return redirect('home')
        messages.error(request, 'Please fix the errors highlighted below.')

    context = {'form': form, 'page': 'register'}
    return render(request, 'base/login_register.html', context)


def home(request):
    q = (request.GET.get('q') or '').strip()
    sort = (request.GET.get('sort') or 'recent').strip()

    rooms_qs = (
        Room.objects.filter(
            Q(topic__name__icontains=q)
            | Q(description__icontains=q)
            | Q(name__icontains=q)
            | Q(host__username__icontains=q)
        )
        .select_related('host', 'topic')
        .annotate(
            participant_count=Count('participants', distinct=True),
            message_count=Count('message', distinct=True),
        )
    )

    if sort == 'popular':
        rooms_qs = rooms_qs.order_by('-participant_count', '-updated')
    elif sort == 'active':
        rooms_qs = rooms_qs.order_by('-message_count', '-updated')
    else:
        sort = 'recent'
        rooms_qs = rooms_qs.order_by('-updated', '-created')

    room_count = rooms_qs.count()
    paginator = Paginator(rooms_qs, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    total_topics_count = Topic.objects.count()
    topics = Topic.objects.annotate(room_count=Count('room')).order_by('-room_count', 'name')[:6]

    featured_courses = (
        Course.objects.select_related('topic', 'creator')
        .annotate(
            lesson_count=Count('lessons', distinct=True),
            enrolled_count=Count('enrolled_users', distinct=True),
        )
        .order_by('-enrolled_count', '-created')[:3]
    )
    total_courses_count = Course.objects.count()

    activity_qs = Message.objects.select_related('user', 'room', 'room__topic').order_by('-created')
    if q:
        activity_qs = activity_qs.filter(
            Q(room__topic__name__icontains=q) | Q(room__name__icontains=q)
        )
    room_messages = activity_qs[:8]

    context = {
        'rooms': page_obj,
        'page_obj': page_obj,
        'topics': topics,
        'total_topics_count': total_topics_count,
        'room_count': room_count,
        'featured_courses': featured_courses,
        'total_courses_count': total_courses_count,
        'room_messages': room_messages,
        'q': q,
        'sort': sort,
    }
    return render(request, 'base/home.html', context)


def room(request, pk):
    room_obj = get_object_or_404(Room.objects.select_related('host', 'topic'), id=pk)
    room_messages = room_obj.message_set.select_related('user').order_by('created')
    participants = room_obj.participants.all().order_by('username')
    is_participant = request.user.is_authenticated and participants.filter(id=request.user.id).exists()

    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, 'Please log in to post messages in a room.')
            return redirect(f"/login/?next={request.path}")

        form = MessageForm(request.POST)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.user = request.user
            msg.room = room_obj
            msg.save()
            room_obj.participants.add(request.user)
            return redirect('room', pk=room_obj.id)
        messages.error(request, 'Message cannot be empty.')
    else:
        form = MessageForm()

    context = {
        'room': room_obj,
        'room_messages': room_messages,
        'participants': participants,
        'is_participant': is_participant,
        'message_form': form,
    }
    return render(request, 'base/room.html', context)


@login_required
@require_POST
def joinRoom(request, pk):
    room_obj = get_object_or_404(Room, id=pk)
    room_obj.participants.add(request.user)
    messages.success(request, f'You joined "{room_obj.name}".')
    return redirect('room', pk=room_obj.id)


@login_required
@require_POST
def leaveRoom(request, pk):
    room_obj = get_object_or_404(Room, id=pk)
    room_obj.participants.remove(request.user)
    messages.info(request, f'You left "{room_obj.name}".')
    return redirect('room', pk=room_obj.id)


def userProfile(request, pk):
    profile_user = get_object_or_404(User, id=pk)
    tab = (request.GET.get('tab') or 'hosted').strip()

    hosted_qs = (
        profile_user.hosted_rooms.select_related('host', 'topic')
        .annotate(
            participant_count=Count('participants', distinct=True),
            message_count=Count('message', distinct=True),
        )
        .order_by('-updated', '-created')
    )
    joined_qs = (
        profile_user.joined_rooms.select_related('host', 'topic')
        .annotate(
            participant_count=Count('participants', distinct=True),
            message_count=Count('message', distinct=True),
        )
        .order_by('-updated', '-created')
    )

    if tab == 'joined':
        rooms = joined_qs
    else:
        tab = 'hosted'
        rooms = hosted_qs

    total_topics_count = Topic.objects.count()
    topics = Topic.objects.annotate(room_count=Count('room')).order_by('-room_count', 'name')[:5]
    room_messages = (
        profile_user.message_set.select_related('user', 'room').order_by('-created')[:10]
    )
    enrolled_courses = (
        profile_user.enrolled_courses.select_related('topic')
        .annotate(lesson_count=Count('lessons', distinct=True))
    )

    context = {
        'profile_user': profile_user,
        'user_obj': profile_user,
        'rooms': rooms,
        'tab': tab,
        'hosted_count': hosted_qs.count(),
        'joined_count': joined_qs.count(),
        'enrolled_courses': enrolled_courses,
        'enrolled_courses_count': enrolled_courses.count(),
        'message_count': profile_user.message_set.count(),
        'topics': topics,
        'total_topics_count': total_topics_count,
        'room_messages': room_messages,
    }
    return render(request, 'base/userProfile.html', context)


@login_required
def createRoom(request):
    topics = Topic.objects.all()
    if request.method == 'POST':
        form = RoomForm(request.POST)
        topic = _get_or_create_topic(request.POST.get('topic'))
        if not topic:
            messages.error(request, 'Please choose or enter a topic.')
        elif form.is_valid():
            room_obj = form.save(commit=False)
            room_obj.host = request.user
            room_obj.topic = topic
            room_obj.save()
            room_obj.participants.add(request.user)
            messages.success(request, f'Room "{room_obj.name}" created!')
            return redirect('room', pk=room_obj.id)
        else:
            messages.error(request, 'Please fix the errors in the form below.')
    else:
        form = RoomForm()

    context = {'form': form, 'topics': topics, 'is_edit': False}
    return render(request, 'base/room_form.html', context)


@login_required
def updateRoom(request, pk):
    room_obj = get_object_or_404(Room, id=pk)
    if request.user != room_obj.host:
        raise PermissionDenied('Only the room host can edit this room.')

    topics = Topic.objects.all()
    if request.method == 'POST':
        form = RoomForm(request.POST, instance=room_obj)
        topic = _get_or_create_topic(request.POST.get('topic'))
        if not topic:
            messages.error(request, 'Please choose or enter a topic.')
        elif form.is_valid():
            updated_room = form.save(commit=False)
            updated_room.topic = topic
            updated_room.save()
            messages.success(request, f'Room "{updated_room.name}" updated!')
            return redirect('room', pk=updated_room.id)
        else:
            messages.error(request, 'Please fix the errors in the form below.')
    else:
        form = RoomForm(instance=room_obj)

    context = {'form': form, 'topics': topics, 'room': room_obj, 'is_edit': True}
    return render(request, 'base/room_form.html', context)


@login_required
def deleteRoom(request, pk):
    room_obj = get_object_or_404(Room, id=pk)
    if request.user != room_obj.host:
        raise PermissionDenied('Only the room host can delete this room.')

    if request.method == 'POST':
        room_name = room_obj.name
        room_obj.delete()
        messages.success(request, f'Room "{room_name}" was deleted.')
        return redirect('home')
    return render(request, 'base/delete.html', {'obj': room_obj, 'obj_type': 'room'})


@login_required
def editMessage(request, pk):
    message_obj = get_object_or_404(Message.objects.select_related('room'), id=pk)
    if request.user != message_obj.user:
        raise PermissionDenied('You can only edit your own messages.')

    if request.method == 'POST':
        form = MessageForm(request.POST, instance=message_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Message updated.')
            return redirect('room', pk=message_obj.room.id)
        messages.error(request, 'Message cannot be empty.')
    else:
        form = MessageForm(instance=message_obj)

    context = {'form': form, 'message_obj': message_obj}
    return render(request, 'base/message_form.html', context)


@login_required
def deleteMessage(request, pk):
    message_obj = get_object_or_404(Message.objects.select_related('room', 'room__host'), id=pk)
    if request.user != message_obj.user and request.user != message_obj.room.host:
        raise PermissionDenied('Only the message author or room host can delete this message.')

    room_id = message_obj.room.id
    if request.method == 'POST':
        message_obj.delete()
        messages.success(request, 'Message deleted.')
        return redirect('room', pk=room_id)
    return render(request, 'base/delete.html', {'obj': message_obj, 'obj_type': 'message', 'room': message_obj.room})


@login_required
def updateUser(request):
    user = request.user
    if request.method == 'POST':
        form = UserForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            updated_user = form.save(commit=False)
            updated_user.username = updated_user.username.strip().lower()
            updated_user.email = updated_user.email.strip().lower()
            updated_user.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('user-profile', pk=user.id)
        messages.error(request, 'Please fix the errors highlighted below.')
    else:
        form = UserForm(instance=user)

    context = {'form': form}
    return render(request, 'base/update-user.html', context)


def topicsPage(request):
    q = (request.GET.get('q') or '').strip()
    total_topics_count = Topic.objects.count()
    topics = (
        Topic.objects.filter(name__icontains=q)
        .annotate(room_count=Count('room'))
        .order_by('-room_count', 'name')
    )
    context = {'topics': topics, 'total_topics_count': total_topics_count, 'q': q}
    return render(request, 'base/topics.html', context)


def activityPage(request):
    room_messages_qs = Message.objects.select_related('user', 'room', 'room__topic').order_by('-created')
    paginator = Paginator(room_messages_qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))
    context = {'room_messages': page_obj, 'page_obj': page_obj}
    return render(request, 'base/activity.html', context)


# ================= Courses =================

def coursesPage(request):
    q = (request.GET.get('q') or '').strip()
    difficulty = (request.GET.get('difficulty') or '').strip().lower()
    topic_filter = (request.GET.get('topic') or '').strip()

    courses_qs = (
        Course.objects.select_related('creator', 'topic')
        .annotate(
            lesson_count=Count('lessons', distinct=True),
            enrolled_count=Count('enrolled_users', distinct=True),
            room_count=Count('study_rooms', distinct=True),
        )
    )

    if q:
        courses_qs = courses_qs.filter(
            Q(title__icontains=q) | Q(description__icontains=q) | Q(topic__name__icontains=q)
        )
    if difficulty in {'beginner', 'intermediate', 'advanced'}:
        courses_qs = courses_qs.filter(difficulty=difficulty)
    else:
        difficulty = ''
    if topic_filter:
        courses_qs = courses_qs.filter(topic__name__iexact=topic_filter)

    course_count = courses_qs.count()
    courses_qs = courses_qs.order_by('-created', 'id')
    paginator = Paginator(courses_qs, 9)
    page_obj = paginator.get_page(request.GET.get('page'))
    topics = Topic.objects.annotate(course_count=Count('courses')).filter(course_count__gt=0).order_by('name')

    enrolled_ids = set()
    if request.user.is_authenticated:
        enrolled_ids = set(request.user.enrolled_courses.values_list('id', flat=True))

    context = {
        'courses': page_obj,
        'page_obj': page_obj,
        'course_count': course_count,
        'topics': topics,
        'q': q,
        'difficulty': difficulty,
        'topic_filter': topic_filter,
        'enrolled_ids': enrolled_ids,
    }
    return render(request, 'base/courses.html', context)


def courseDetail(request, pk):
    course = get_object_or_404(Course.objects.select_related('creator', 'topic'), id=pk)
    lessons = course.lessons.all()
    linked_rooms = (
        course.study_rooms.select_related('host', 'topic')
        .annotate(
            participant_count=Count('participants', distinct=True),
            message_count=Count('message', distinct=True),
        )
    )
    enrolled_count = course.enrolled_users.count()
    is_enrolled = request.user.is_authenticated and course.enrolled_users.filter(id=request.user.id).exists()
    can_manage = request.user.is_authenticated and (request.user == course.creator or request.user.is_staff)

    context = {
        'course': course,
        'lessons': lessons,
        'linked_rooms': linked_rooms,
        'enrolled_count': enrolled_count,
        'is_enrolled': is_enrolled,
        'can_manage': can_manage,
    }
    return render(request, 'base/course_detail.html', context)


@login_required
def createCourse(request):
    topics = Topic.objects.all()
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES)
        topic = _get_or_create_topic(request.POST.get('topic'))
        if not topic:
            messages.error(request, 'Please choose or enter a topic.')
        elif form.is_valid():
            course = form.save(commit=False)
            course.creator = request.user
            course.topic = topic
            course.save()
            form.save_m2m()
            course.enrolled_users.add(request.user)
            messages.success(request, f'Course "{course.title}" created!')
            return redirect('course-detail', pk=course.id)
        else:
            messages.error(request, 'Please fix the errors in the form below.')
    else:
        form = CourseForm()

    return render(request, 'base/course_form.html', {'form': form, 'topics': topics, 'is_edit': False})


@login_required
def updateCourse(request, pk):
    course = get_object_or_404(Course, id=pk)
    if request.user != course.creator and not request.user.is_staff:
        raise PermissionDenied('Only the course creator can edit this course.')

    topics = Topic.objects.all()
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES, instance=course)
        topic = _get_or_create_topic(request.POST.get('topic'))
        if not topic:
            messages.error(request, 'Please choose or enter a topic.')
        elif form.is_valid():
            updated = form.save(commit=False)
            updated.topic = topic
            updated.save()
            form.save_m2m()
            messages.success(request, f'Course "{updated.title}" updated!')
            return redirect('course-detail', pk=updated.id)
        else:
            messages.error(request, 'Please fix the errors in the form below.')
    else:
        form = CourseForm(instance=course)

    return render(
        request,
        'base/course_form.html',
        {'form': form, 'topics': topics, 'course': course, 'is_edit': True},
    )


@login_required
def deleteCourse(request, pk):
    course = get_object_or_404(Course, id=pk)
    if request.user != course.creator and not request.user.is_staff:
        raise PermissionDenied('Only the course creator can delete this course.')

    if request.method == 'POST':
        title = course.title
        course.delete()
        messages.success(request, f'Course "{title}" was deleted.')
        return redirect('courses')
    return render(request, 'base/delete.html', {'obj': course, 'obj_type': 'course', 'back_url': 'courses'})


@login_required
@require_POST
def enrollCourse(request, pk):
    course = get_object_or_404(Course, id=pk)
    course.enrolled_users.add(request.user)
    messages.success(request, f'Enrolled in "{course.title}"!')
    return redirect('course-detail', pk=course.id)


@login_required
@require_POST
def unenrollCourse(request, pk):
    course = get_object_or_404(Course, id=pk)
    course.enrolled_users.remove(request.user)
    messages.info(request, f'Unenrolled from "{course.title}".')
    return redirect('course-detail', pk=course.id)


@login_required
def addLesson(request, pk):
    course = get_object_or_404(Course, id=pk)
    if request.user != course.creator and not request.user.is_staff:
        raise PermissionDenied('Only the course creator can add lessons.')

    next_order = (course.lessons.count()) + 1
    if request.method == 'POST':
        form = CourseLessonForm(request.POST)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.course = course
            lesson.save()
            messages.success(request, f'Lesson "{lesson.title}" added.')
            return redirect('course-detail', pk=course.id)
        messages.error(request, 'Please fix the errors in the form below.')
    else:
        form = CourseLessonForm(initial={'order': next_order})

    return render(request, 'base/lesson_form.html', {'form': form, 'course': course})


@login_required
def deleteLesson(request, pk):
    lesson = get_object_or_404(CourseLesson.objects.select_related('course', 'course__creator'), id=pk)
    if request.user != lesson.course.creator and not request.user.is_staff:
        raise PermissionDenied('Only the course creator can delete lessons.')

    course_id = lesson.course.id
    if request.method == 'POST':
        lesson.delete()
        messages.success(request, 'Lesson removed.')
        return redirect('course-detail', pk=course_id)
    return render(request, 'base/delete.html', {'obj': lesson, 'obj_type': 'lesson'})
