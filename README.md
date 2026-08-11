# Digital Planner

A personal daily planner web app with a Dark Academia design, precise minute-based
scheduling, an uploadable cassette-tape music player, and a month/year archive.

**Live demo:** https://digital-planner-55oe.onrender.com

## Features

- **Login system** — Flask-Login with hashed passwords
- **Schedule** — add entries with exact start/end times (e.g. 4:15 PM – 5:30 PM)
- **Notes** — separate from the schedule, for anything without a fixed time
- **Top Priorities** — a daily checklist
- **Reminders** — quick due-date reminders
- **Cassette music player** — upload your own audio files (mp3/wav/ogg/m4a/flac/aac),
  each becomes a clickable "cassette"
- **Friends & Plans** — shared plans with free-text names for who's involved
- **College schedule upload** — attach a PDF/image of your class schedule
- **Calendar** — full month view, browse and add entries on any past or future date
- **Archive** — browse past months/years of entries at a glance

## Tech stack

- **Backend:** Flask, Flask-SQLAlchemy, Flask-Login
- **Database:** SQLite
- **Frontend:** HTML, Jinja2 templates, hand-written CSS (Playfair Display /
  EB Garamond / Nunito via Google Fonts)
- **Deployment:** gunicorn + Render (or PythonAnywhere)

## Running locally

```bash
git clone <your-repo-url>
cd planner-app
pip install -r requirements.txt
python app.py
```

On first run this creates `planner.db` and a default login:

- **Username:** `admin`
- **Password:** `changeme`

Change the password by editing it directly in `init_db()` in `app.py` before first run. 
Change Username and Change Password features are not built yet.

## Project structure

```
planner-app/
├── app.py                 # routes and app setup
├── models.py               # database models
├── requirements.txt
├── Procfile                 # for deployment (gunicorn)
├── static/
│   ├── css/style.css
│   ├── audio/uploads/       # uploaded cassette audio files
│   └── uploads/schedules/   # uploaded college schedule files
└── templates/
    ├── login.html
    ├── planner.html          # main dashboard
    ├── entry_form.html
    ├── calendar.html
    ├── day.html
    ├── archive.html
    └── archive_month.html
```

## Notes on scope

This is a single-user app by design — the `Entry`, `Task`, `Reminder`, `Song`,
and `Plan` models all key off a `user_id` foreign key, so extending it to
support real multi-user signups later is a small addition, not a rewrite.
"Friends" in Friends & Plans are currently free-text names rather than real
linked accounts, for the same reason.
