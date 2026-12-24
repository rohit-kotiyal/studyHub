# 📚 StudyHub

StudyHub is a collaborative learning platform built with Django. Learners can create topic-based study rooms, join discussions, share knowledge, and manage their profiles in a clean, responsive interface.

---

## 🚀 Features

- 🔐 Email-based authentication (Login, Register, Logout, Password Change & Reset)
- 💬 Create, edit, delete, join, and leave study rooms
- 🧵 Chronological room chat with message editing, host moderation, and live link sharing
- 🧠 Topic browsing with case-insensitive deduplication and accurate room counts
- 🔍 Search by room, topic, description, or host with sorting (`Recent`, `Popular`, `Most Active`) and pagination
- 👤 User profiles with avatar upload/preview, bio, stats, and Hosted/Joined room tabs
- 🔔 Toast notifications and custom `403`, `404`, and `500` error pages
- 🛠️ Customized Django Admin (`UserAdmin`, rooms, topics, messages)
- ✅ Automated test suite covering core flows and permissions

---

## 🛠️ Tech Stack

- **Backend:** Django 5.2, Pillow
- **Frontend:** HTML, CSS, Vanilla JavaScript, Django Templates
- **Database:** SQLite (development)

---

## ⚙️ Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/rohit-kotiyal/studyHub.git
cd studyHub
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables (optional for local dev)

Copy `.env.example` to `.env` when deploying to production and set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, and `DJANGO_ALLOWED_HOSTS`.

### 5. Run migrations and start the server

```bash
python manage.py migrate
python manage.py createsuperuser  # optional, for /admin/
python manage.py runserver
```

Visit **http://127.0.0.1:8000/**.

---

## 🧪 Running Tests

```bash
python manage.py test
```

---

## 📂 Project Structure

```text
studyHub/
├── base/               # Main Django app (models, views, forms, admin, tests, templates)
├── studyhub/           # Project settings, URLs, WSGI/ASGI
├── templates/          # Global layout, navbar, and error templates
├── static/             # CSS, JavaScript, icons, default avatar, favicon
├── media/              # User-uploaded avatars (gitignored)
├── manage.py
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## ✨ Author

**Rohit Kotiyal** — https://github.com/rohit-kotiyal
