from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.loginPage, name='login'),
    path('register/', views.registerPage, name='register'),
    path('logout/', views.logoutUser, name='logout'),

    # Password change & reset
    path(
        'password-change/',
        auth_views.PasswordChangeView.as_view(template_name='base/password_change.html'),
        name='password_change',
    ),
    path(
        'password-change/done/',
        auth_views.PasswordChangeDoneView.as_view(template_name='base/password_change_done.html'),
        name='password_change_done',
    ),
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(template_name='base/password_reset.html'),
        name='password_reset',
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(template_name='base/password_reset_done.html'),
        name='password_reset_done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(template_name='base/password_reset_confirm.html'),
        name='password_reset_confirm',
    ),
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(template_name='base/password_reset_complete.html'),
        name='password_reset_complete',
    ),

    # Core app
    path('', views.home, name='home'),
    path('room/<int:pk>/', views.room, name='room'),
    path('room/<int:pk>/join/', views.joinRoom, name='join-room'),
    path('room/<int:pk>/leave/', views.leaveRoom, name='leave-room'),
    path('user-profile/<int:pk>/', views.userProfile, name='user-profile'),
    path('create-room/', views.createRoom, name='create-room'),
    path('update-room/<int:pk>/', views.updateRoom, name='update-room'),
    path('delete-room/<int:pk>/', views.deleteRoom, name='delete-room'),
    path('edit-message/<int:pk>/', views.editMessage, name='edit-message'),
    path('delete-message/<int:pk>/', views.deleteMessage, name='delete-message'),
    path('update-user/', views.updateUser, name='update-user'),
    path('topics/', views.topicsPage, name='topics'),
    path('activity/', views.activityPage, name='activity'),

    # Courses
    path('courses/', views.coursesPage, name='courses'),
    path('courses/create/', views.createCourse, name='create-course'),
    path('courses/<int:pk>/', views.courseDetail, name='course-detail'),
    path('courses/<int:pk>/edit/', views.updateCourse, name='update-course'),
    path('courses/<int:pk>/delete/', views.deleteCourse, name='delete-course'),
    path('courses/<int:pk>/enroll/', views.enrollCourse, name='enroll-course'),
    path('courses/<int:pk>/unenroll/', views.unenrollCourse, name='unenroll-course'),
    path('courses/<int:pk>/lessons/add/', views.addLesson, name='add-lesson'),
    path('lessons/<int:pk>/delete/', views.deleteLesson, name='delete-lesson'),
]
