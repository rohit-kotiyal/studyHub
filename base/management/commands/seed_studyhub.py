from django.core.management.base import BaseCommand

from base.models import Course, CourseLesson, Room, Topic, User


SEED_COURSES = [
    {
        'topic': 'Python',
        'title': 'Python Fundamentals',
        'description': 'Master variables, functions, loops, OOP, and file handling with hands-on exercises to build real scripts quickly.',
        'difficulty': 'beginner',
        'estimated_hours': 8,
        'accent_color': 'cyan',
        'lessons': [
            ('Setup & First Script', 'Install Python, configure your IDE, and run your first program.', 'https://docs.python.org/3/tutorial/introduction.html'),
            ('Data Types & Control Flow', 'Work with lists, dicts, tuples, loops, and conditional statements.', 'https://docs.python.org/3/tutorial/controlflow.html'),
            ('Functions & Modules', 'Write reusable functions, understand scope, and organize code cleanly.', 'https://docs.python.org/3/tutorial/modules.html'),
            ('Object-Oriented Python', 'Classes, inheritance, and dunder methods for maintainable programs.', 'https://docs.python.org/3/tutorial/classes.html'),
        ],
    },
    {
        'topic': 'C#',
        'title': 'C# & .NET Essentials',
        'description': 'Learn strongly typed programming with C#, LINQ, async/await, and object-oriented design patterns for modern apps.',
        'difficulty': 'beginner',
        'estimated_hours': 10,
        'accent_color': 'violet',
        'lessons': [
            ('C# Syntax & Type System', 'Value types, reference types, nullable annotations, and top-level statements.', 'https://learn.microsoft.com/en-us/dotnet/csharp/tour-of-csharp/'),
            ('Collections & LINQ', 'Filter, transform, and aggregate data using expressive LINQ queries.', 'https://learn.microsoft.com/en-us/dotnet/csharp/linq/'),
            ('Async / Await Basics', 'Build responsive apps with Task-based asynchronous programming.', 'https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/'),
        ],
    },
    {
        'topic': 'JavaScript',
        'title': 'Modern JavaScript (ES6+)',
        'description': 'Go from core syntax to DOM manipulation, Fetch API, Promises, and modular front-end code.',
        'difficulty': 'beginner',
        'estimated_hours': 9,
        'accent_color': 'amber',
        'lessons': [
            ('ES6 Syntax & Functions', 'let/const, arrow functions, destructuring, and template literals.', 'https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide'),
            ('DOM & Browser Events', 'Query elements, listen to events, and build interactive UI widgets.', 'https://developer.mozilla.org/en-US/docs/Web/API/Document_Object_Model'),
            ('Promises & Fetch API', 'Load JSON data asynchronously and handle errors gracefully.', 'https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch'),
        ],
    },
    {
        'topic': 'Django',
        'title': 'Full-Stack Web Apps with Django',
        'description': 'Build database-backed web applications with Django models, views, templates, authentication, and deployment basics.',
        'difficulty': 'intermediate',
        'estimated_hours': 12,
        'accent_color': 'emerald',
        'lessons': [
            ('Models, Migrations & ORM', 'Design relational schemas and query data efficiently with select_related.', 'https://docs.djangoproject.com/en/5.2/topics/db/models/'),
            ('Views, Forms & Validation', 'Handle GET/POST safely, show inline errors, and guard routes.', 'https://docs.djangoproject.com/en/5.2/topics/forms/'),
            ('Auth, Security & Testing', 'Protect views, configure env vars, and write automated TestCase suites.', 'https://docs.djangoproject.com/en/5.2/topics/testing/'),
        ],
    },
    {
        'topic': 'Algorithms',
        'title': 'Data Structures & Algorithms',
        'description': 'Sharpen problem-solving skills with Big-O notation, hash maps, trees, graphs, and classic interview patterns.',
        'difficulty': 'intermediate',
        'estimated_hours': 15,
        'accent_color': 'indigo',
        'lessons': [
            ('Complexity & Big-O Analysis', 'Analyze time and space trade-offs before writing code.', 'https://www.bigocheatsheet.com/'),
            ('Arrays, Hash Maps & Two Pointers', 'Solve lookup, sliding-window, and frequency problems in linear time.', 'https://neetcode.io/roadmap'),
            ('Trees, BFS & DFS', 'Traverse hierarchical data and graphs cleanly.', 'https://visualgo.net/en'),
        ],
    },
    {
        'topic': 'SQL',
        'title': 'SQL & Relational Databases',
        'description': 'Query, join, aggregate, and index relational data with confidence for backend services and analytics.',
        'difficulty': 'beginner',
        'estimated_hours': 6,
        'accent_color': 'rose',
        'lessons': [
            ('SELECT, WHERE & Ordering', 'Filter and sort rows clearly using readable SQL.', 'https://www.postgresqltutorial.com/'),
            ('JOINs & Aggregations', 'Combine normalized tables with INNER/LEFT JOIN and GROUP BY.', 'https://sqlbolt.com/'),
            ('Indexes & Schema Design', 'Speed up frequent queries and keep data consistent.', 'https://use-the-index-luke.com/'),
        ],
    },
    {
        'topic': 'Git',
        'title': 'Git & GitHub Workflow',
        'description': 'Collaborate smoothly using branches, pull requests, clean commit history, and proper .gitignore setup.',
        'difficulty': 'beginner',
        'estimated_hours': 4,
        'accent_color': 'cyan',
        'lessons': [
            ('Commits, Staging & .gitignore', 'Track only source files and write meaningful commit messages.', 'https://git-scm.com/book/en/v2'),
            ('Branches & Pull Requests', 'Develop features safely and review changes before merging.', 'https://docs.github.com/en/pull-requests'),
            ('Resolving Merge Conflicts', 'Recover cleanly when two branches edit the same lines.', 'https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/addressing-merge-conflicts'),
        ],
    },
]

SEED_ROOMS = [
    {
        'topic': 'Python',
        'name': 'Python Beginners Q&A',
        'description': 'Ask questions about Python syntax, functions, and everyday scripting.',
    },
    {
        'topic': 'Django',
        'name': 'Django Models, Views & Templates',
        'description': 'Collaborate on Django ORM queries, forms, authentication, and deployment.',
    },
    {
        'topic': 'Algorithms',
        'name': 'Daily DSA & Problem Solving',
        'description': 'Discuss Big-O complexity, two pointers, trees, and interview prep.',
    },
]


class Command(BaseCommand):
    help = 'Seed StudyHub with starter topics, courses, lessons, and rooms (idempotent).'

    def handle(self, *args, **options):
        creator = User.objects.filter(is_superuser=True).first() or User.objects.first()

        if creator and Room.objects.count() == 0:
            for room_item in SEED_ROOMS:
                topic = Topic.objects.filter(name__iexact=room_item['topic']).first()
                if not topic:
                    topic = Topic.objects.create(name=room_item['topic'])
                room = Room.objects.create(
                    host=creator,
                    topic=topic,
                    name=room_item['name'],
                    description=room_item['description'],
                )
                room.participants.add(creator)

        created_count = 0
        for item in SEED_COURSES:
            topic = Topic.objects.filter(name__iexact=item['topic']).first()
            if not topic:
                topic = Topic.objects.create(name=item['topic'])

            course, created = Course.objects.get_or_create(
                title=item['title'],
                defaults={
                    'creator': creator,
                    'topic': topic,
                    'description': item['description'],
                    'difficulty': item['difficulty'],
                    'estimated_hours': item['estimated_hours'],
                    'accent_color': item['accent_color'],
                },
            )
            if created:
                created_count += 1
                for idx, (lesson_title, summary, url) in enumerate(item['lessons'], start=1):
                    CourseLesson.objects.create(
                        course=course,
                        title=lesson_title,
                        summary=summary,
                        resource_url=url,
                        order=idx,
                    )
                if creator:
                    course.enrolled_users.add(creator)

                # Link any existing room with the same topic automatically
                matching_rooms = Room.objects.filter(topic=topic)
                if matching_rooms.exists():
                    course.study_rooms.add(*matching_rooms)

        self.stdout.write(self.style.SUCCESS(f'Seeded {created_count} new course(s). Total courses: {Course.objects.count()}'))
