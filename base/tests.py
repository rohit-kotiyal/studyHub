from django.test import TestCase
from django.urls import reverse

from .models import Course, CourseLesson, Message, Room, Topic, User


class StudyHubTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            name='Alice Dev',
            password='StrongPassword123!',
        )
        self.other_user = User.objects.create_user(
            username='bob',
            email='bob@example.com',
            name='Bob Learner',
            password='StrongPassword456!',
        )
        self.topic = Topic.objects.create(name='Python')
        self.room = Room.objects.create(
            host=self.user,
            topic=self.topic,
            name='Django Deep Dive',
            description='Learning models, views, and templates.',
        )
        self.room.participants.add(self.user)

    def test_avatar_url_falls_back_to_static_default(self):
        self.assertIn('avatar.svg', self.user.avatar_url)

    def test_home_page_renders_and_shows_true_topic_count(self):
        for i in range(6):
            Topic.objects.create(name=f'Topic {i}')
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_topics_count'], 7)
        self.assertContains(response, 'Django Deep Dive')
        self.assertContains(response, 'StudyHub')

    def test_home_search_and_sort(self):
        other_room = Room.objects.create(host=self.other_user, topic=self.topic, name='React Hooks')
        other_room.participants.add(self.user, self.other_user)

        res = self.client.get(reverse('home'), {'q': 'React'})
        self.assertContains(res, 'React Hooks')
        self.assertNotContains(res, 'Django Deep Dive')

        popular = self.client.get(reverse('home'), {'sort': 'popular'})
        self.assertEqual(list(popular.context['rooms'])[0], other_room)

    def test_login_invalid_shows_single_error_and_valid_redirects(self):
        bad = self.client.post(reverse('login'), {'email': 'nobody@example.com', 'password': 'wrong'})
        messages_list = list(bad.context['messages'])
        self.assertEqual(len(messages_list), 1)

        missing = self.client.post(reverse('login'), {})
        self.assertEqual(missing.status_code, 200)

        ok = self.client.post(reverse('login'), {'email': 'ALICE@example.com', 'password': 'StrongPassword123!'})
        self.assertRedirects(ok, reverse('home'))

    def test_register_normalizes_and_logs_in(self):
        res = self.client.post(
            reverse('register'),
            {
                'name': 'Charlie',
                'username': 'Charlie_Dev',
                'email': 'CHARLIE@example.com',
                'bio': 'Studying algorithms',
                'password1': 'ComplexPass987!',
                'password2': 'ComplexPass987!',
            },
        )
        self.assertRedirects(res, reverse('home'))
        user = User.objects.get(email='charlie@example.com')
        self.assertEqual(user.username, 'charlie_dev')

    def test_room_post_requires_login(self):
        res = self.client.post(reverse('room', args=[self.room.id]), {'message': 'Hello world'})
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse('login'), res.url)
        self.assertEqual(Message.objects.count(), 0)

    def test_room_messaging_and_chronological_order(self):
        self.client.force_login(self.other_user)
        self.client.post(reverse('room', args=[self.room.id]), {'message': 'First message'})
        self.client.post(reverse('room', args=[self.room.id]), {'message': 'Second message'})
        self.assertTrue(self.room.participants.filter(id=self.other_user.id).exists())

        res = self.client.get(reverse('room', args=[self.room.id]))
        msgs = list(res.context['room_messages'])
        self.assertEqual([m.message for m in msgs], ['First message', 'Second message'])
        self.assertContains(res, self.room.description)

    def test_empty_message_rejected(self):
        self.client.force_login(self.user)
        self.client.post(reverse('room', args=[self.room.id]), {'message': '   '})
        self.assertEqual(Message.objects.count(), 0)

    def test_create_room_deduplicates_topic_case_insensitively(self):
        self.client.force_login(self.user)
        res = self.client.post(
            reverse('create-room'),
            {'topic': 'python', 'name': 'Asyncio Lab', 'description': 'Testing event loops'},
        )
        self.assertEqual(Topic.objects.count(), 1)
        new_room = Room.objects.get(name='Asyncio Lab')
        self.assertEqual(new_room.topic, self.topic)
        self.assertRedirects(res, reverse('room', args=[new_room.id]))

    def test_update_room_saves_changes_and_blocks_non_host(self):
        self.client.force_login(self.other_user)
        forbidden = self.client.post(
            reverse('update-room', args=[self.room.id]),
            {'topic': 'Python', 'name': 'Hacked Name', 'description': 'Nope'},
        )
        self.assertEqual(forbidden.status_code, 403)

        self.client.force_login(self.user)
        res = self.client.post(
            reverse('update-room', args=[self.room.id]),
            {'topic': 'Django', 'name': 'Django Mastery', 'description': 'Updated desc'},
        )
        self.assertRedirects(res, reverse('room', args=[self.room.id]))
        self.room.refresh_from_db()
        self.assertEqual(self.room.name, 'Django Mastery')
        self.assertEqual(self.room.description, 'Updated desc')
        self.assertEqual(self.room.topic.name, 'Django')

    def test_edit_and_delete_message_permissions_and_redirect(self):
        msg = Message.objects.create(user=self.other_user, room=self.room, message='Original')

        # Author can edit
        self.client.force_login(self.other_user)
        res = self.client.post(reverse('edit-message', args=[msg.id]), {'message': 'Edited!'})
        self.assertRedirects(res, reverse('room', args=[self.room.id]))
        msg.refresh_from_db()
        self.assertEqual(msg.message, 'Edited!')

        # Host cannot edit someone else's message, but CAN delete it (moderation)
        self.client.force_login(self.user)
        edit_forbidden = self.client.post(reverse('edit-message', args=[msg.id]), {'message': 'Hijacked'})
        self.assertEqual(edit_forbidden.status_code, 403)

        delete_res = self.client.post(reverse('delete-message', args=[msg.id]))
        self.assertRedirects(delete_res, reverse('room', args=[self.room.id]))
        self.assertFalse(Message.objects.filter(id=msg.id).exists())

    def test_join_and_leave_room(self):
        self.client.force_login(self.other_user)
        join_res = self.client.post(reverse('join-room', args=[self.room.id]))
        self.assertRedirects(join_res, reverse('room', args=[self.room.id]))
        self.assertTrue(self.room.participants.filter(id=self.other_user.id).exists())

        leave_res = self.client.post(reverse('leave-room', args=[self.room.id]))
        self.assertRedirects(leave_res, reverse('room', args=[self.room.id]))
        self.assertFalse(self.room.participants.filter(id=self.other_user.id).exists())

    def test_profile_tabs_and_404_handling(self):
        other_room = Room.objects.create(host=self.other_user, topic=self.topic, name='TypeScript Basics')
        other_room.participants.add(self.user)

        hosted = self.client.get(reverse('user-profile', args=[self.user.id]), {'tab': 'hosted'})
        self.assertContains(hosted, 'Django Deep Dive')
        self.assertNotContains(hosted, 'TypeScript Basics')

        joined = self.client.get(reverse('user-profile', args=[self.user.id]), {'tab': 'joined'})
        self.assertContains(joined, 'TypeScript Basics')

        self.assertEqual(self.client.get(reverse('room', args=[999999])).status_code, 404)
        self.assertEqual(self.client.get(reverse('user-profile', args=[999999])).status_code, 404)

    def test_deleted_host_renders_safely(self):
        temp_host = User.objects.create_user(username='temp', email='temp@example.com', password='TempPassword123!')
        Room.objects.create(host=temp_host, topic=self.topic, name='Orphan Room')
        temp_host.delete()

        res = self.client.get(reverse('home'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Orphan Room')
        self.assertContains(res, 'Former member')

    def test_password_reset_page_loads(self):
        res = self.client.get(reverse('password_reset'))
        self.assertEqual(res.status_code, 200)

    def test_course_crud_enroll_and_lessons(self):
        # Create course
        self.client.force_login(self.user)
        res = self.client.post(
            reverse('create-course'),
            {
                'topic': 'Python',
                'title': 'Python Crash Course',
                'description': 'Fast-paced intro to Python.',
                'difficulty': 'beginner',
                'estimated_hours': 6,
                'accent_color': 'cyan',
                'study_rooms': [self.room.id],
            },
        )
        course = Course.objects.get(title='Python Crash Course')
        self.assertRedirects(res, reverse('course-detail', args=[course.id]))
        self.assertEqual(course.topic, self.topic)
        self.assertTrue(course.study_rooms.filter(id=self.room.id).exists())

        # List & filter courses
        listing = self.client.get(reverse('courses'), {'difficulty': 'beginner', 'topic': 'Python'})
        self.assertContains(listing, 'Python Crash Course')

        # Add lesson (creator allowed)
        lesson_res = self.client.post(
            reverse('add-lesson', args=[course.id]),
            {
                'order': 1,
                'title': 'Variables and Types',
                'summary': 'Basics of ints, strings, lists.',
                'resource_url': 'https://docs.python.org/3/',
            },
        )
        self.assertRedirects(lesson_res, reverse('course-detail', args=[course.id]))
        self.assertEqual(CourseLesson.objects.filter(course=course).count(), 1)

        # Other user cannot edit/add lessons, CAN enroll/unenroll
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(reverse('update-course', args=[course.id])).status_code, 403)
        self.assertEqual(self.client.get(reverse('add-lesson', args=[course.id])).status_code, 403)

        self.client.post(reverse('enroll-course', args=[course.id]))
        self.assertTrue(course.enrolled_users.filter(id=self.other_user.id).exists())

        self.client.post(reverse('unenroll-course', args=[course.id]))
        self.assertFalse(course.enrolled_users.filter(id=self.other_user.id).exists())

        # Delete course (creator allowed)
        self.client.force_login(self.user)
        del_res = self.client.post(reverse('delete-course', args=[course.id]))
        self.assertRedirects(del_res, reverse('courses'))
        self.assertFalse(Course.objects.filter(id=course.id).exists())

    def test_seed_studyhub_command_is_idempotent(self):
        from django.core.management import call_command

        call_command('seed_studyhub')
        first_count = Course.objects.count()
        self.assertGreaterEqual(first_count, 7)

        call_command('seed_studyhub')
        self.assertEqual(Course.objects.count(), first_count)

    def test_favicon_redirects_to_static(self):
        res = self.client.get('/favicon.ico')
        self.assertEqual(res.status_code, 301)
        self.assertEqual(res['Location'], '/static/images/favicon.ico')
