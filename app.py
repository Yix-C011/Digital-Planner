import os
from datetime import date, datetime
from calendar import monthrange, month_name as MONTH_NAMES, Calendar

from flask import Flask, render_template, redirect, url_for, request, flash, send_from_directory
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from models import db, User, Entry, Task, Reminder, Song, Plan

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-this-later')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///planner.db'

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'audio', 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_AUDIO_EXT = {'mp3', 'wav', 'ogg', 'm4a', 'flac', 'aac'}

SCHEDULE_UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'uploads', 'schedules')
os.makedirs(SCHEDULE_UPLOAD_DIR, exist_ok=True)
ALLOWED_SCHEDULE_EXT = {'pdf', 'png', 'jpg', 'jpeg'}

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


def format_ampm(t):
    """'HH:MM' 24hr string -> '4:00 PM' style string, for display only."""
    if not t:
        return t
    h, m = map(int, t.split(':'))
    period = 'AM' if h < 12 else 'PM'
    h12 = h % 12
    if h12 == 0:
        h12 = 12
    return f"{h12}:{m:02d} {period}"


app.jinja_env.filters['ampm'] = format_ampm

QUOTES = [
    "You're doing better than you think you are — keep going.",
    "Small steps still move you forward.",
    "Done is better than perfect.",
    "You don't have to see the whole staircase, just the next step.",
    "Progress, not perfection.",
    "Rest is part of the work too.",
    "You've survived every hard day so far.",
    "One task at a time is still real progress.",
    "Be proud of how far you've already come.",
    "Today doesn't have to be perfect to be good.",
]


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def init_db():
    with app.app_context():
        db.create_all()
        if not User.query.first():
            demo_user = User(username='admin', password_hash=generate_password_hash('changeme'))
            db.session.add(demo_user)
            db.session.commit()
            print("Created default user -> username: admin / password: changeme")


def allowed_audio(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_AUDIO_EXT


def allowed_schedule_doc(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_SCHEDULE_EXT


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('planner'))
        flash('Invalid username or password')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/')
@login_required
def planner():
    today = date.today().isoformat()

    # Only entries with a time range show in Schedule
    entries = Entry.query.filter_by(user_id=current_user.id, date=today).filter(
        Entry.start_time.isnot(None)
    ).order_by(Entry.start_time).all()

    tasks = Task.query.filter_by(user_id=current_user.id, date=today).all()

    reminders = Reminder.query.filter_by(user_id=current_user.id).order_by(Reminder.id.desc()).limit(5).all()

    notes = Entry.query.filter_by(user_id=current_user.id).filter(
        Entry.start_time.is_(None)
    ).order_by(Entry.id.desc()).limit(3).all()

    songs = Song.query.filter_by(user_id=current_user.id).order_by(Song.id.desc()).all()
    history = Song.query.filter_by(user_id=current_user.id).filter(
        Song.last_played_at.isnot(None)
    ).order_by(Song.last_played_at.desc()).limit(5).all()
    now_playing = history[0] if history else None

    plans = Plan.query.filter_by(user_id=current_user.id).order_by(Plan.id.desc()).limit(5).all()

    quote = QUOTES[hash(today) % len(QUOTES)]  # same quote all day, changes daily

    college_schedule = current_user.college_schedule_filename

    return render_template(
        'planner.html',
        entries=entries, today=today, tasks=tasks, reminders=reminders,
        notes=notes, songs=songs, history=history, now_playing=now_playing,
        plans=plans, quote=quote, college_schedule=college_schedule
    )


# ---------------- Entries (schedule/notes) -----------------------------

@app.route('/entry/new', methods=['GET', 'POST'])
@login_required
def new_entry():
    if request.method == 'POST':
        entry = Entry(
            title=request.form['title'],
            content=request.form['content'],
            date=request.form['date'] or date.today().isoformat(),
            start_time=request.form.get('start_time') or None,
            end_time=request.form.get('end_time') or None,
            user_id=current_user.id
        )
        db.session.add(entry)
        db.session.commit()
        if entry.date == date.today().isoformat():
            return redirect(url_for('planner'))
        return redirect(url_for('day_view', date_str=entry.date))

    default_date = request.args.get('date') or date.today().isoformat()
    is_note = request.args.get('note') == '1'
    return render_template('entry_form.html', entry=None, default_date=default_date, is_note=is_note)


@app.route('/entry/<int:entry_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_entry(entry_id):
    entry = Entry.query.get_or_404(entry_id)
    if entry.user_id != current_user.id:
        return "Not authorized", 403
    if request.method == 'POST':
        entry.title = request.form['title']
        entry.content = request.form['content']
        entry.date = request.form['date']
        entry.start_time = request.form.get('start_time') or None
        entry.end_time = request.form.get('end_time') or None
        db.session.commit()
        return redirect(url_for('planner'))
    return render_template('entry_form.html', entry=entry, default_date=entry.date, is_note=not entry.start_time)


@app.route('/entry/<int:entry_id>/delete', methods=['POST'])
@login_required
def delete_entry(entry_id):
    entry = Entry.query.get_or_404(entry_id)
    if entry.user_id != current_user.id:
        return "Not authorized", 403
    db.session.delete(entry)
    db.session.commit()
    return redirect(url_for('planner'))


# ---------------- Tasks (top priorities) -----------------------------------

@app.route('/task/new', methods=['POST'])
@login_required
def new_task():
    title = request.form.get('title', '').strip()
    if title:
        task = Task(title=title, date=date.today().isoformat(), user_id=current_user.id)
        db.session.add(task)
        db.session.commit()
    return redirect(url_for('planner'))


@app.route('/task/<int:task_id>/toggle', methods=['POST'])
@login_required
def toggle_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id != current_user.id:
        return "Not authorized", 403
    task.done = not task.done
    db.session.commit()
    return redirect(url_for('planner'))


@app.route('/task/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    if task.user_id != current_user.id:
        return "Not authorized", 403
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for('planner'))


# ---------------- Reminders ----------------------------------

@app.route('/reminder/new', methods=['POST'])
@login_required
def new_reminder():
    title = request.form.get('title', '').strip()
    if title:
        reminder = Reminder(
            title=title,
            note=request.form.get('note', '').strip() or None,
            due=request.form.get('due', '').strip() or None,
            user_id=current_user.id
        )
        db.session.add(reminder)
        db.session.commit()
    return redirect(url_for('planner'))


@app.route('/reminder/<int:reminder_id>/delete', methods=['POST'])
@login_required
def delete_reminder(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    if reminder.user_id != current_user.id:
        return "Not authorized", 403
    db.session.delete(reminder)
    db.session.commit()
    return redirect(url_for('planner'))


# ---------------- Songs for Cassettes ---------------------------------------

@app.route('/song/new', methods=['POST'])
@login_required
def new_song():
    file = request.files.get('audio_file')
    title = request.form.get('title', '').strip()
    artist = request.form.get('artist', '').strip()

    if not title:
        flash('Please give the cassette a title.')
        return redirect(url_for('planner'))

    if not file or file.filename == '':
        flash('Please choose an audio file to upload.')
        return redirect(url_for('planner'))

    if not allowed_audio(file.filename):
        flash(f'"{file.filename}" isn\'t a supported audio type. Use mp3, wav, ogg, m4a, flac, or aac.')
        return redirect(url_for('planner'))

    try:
        safe_name = secure_filename(file.filename)
        unique_name = f"{current_user.id}_{int(datetime.utcnow().timestamp())}_{safe_name}"
        file.save(os.path.join(UPLOAD_DIR, unique_name))

        song = Song(title=title, artist=artist or None, filename=unique_name, user_id=current_user.id)
        db.session.add(song)
        db.session.commit()
        flash(f'Added "{title}" as a new cassette.')
    except Exception as e:
        flash(f'Something went wrong saving that file: {e}')

    return redirect(url_for('planner'))


@app.route('/song/<int:song_id>/play', methods=['POST'])
@login_required
def play_song(song_id):
    song = Song.query.get_or_404(song_id)
    if song.user_id != current_user.id:
        return "Not authorized", 403
    song.last_played_at = datetime.utcnow()
    db.session.commit()
    return redirect(url_for('planner'))


@app.route('/song/<int:song_id>/delete', methods=['POST'])
@login_required
def delete_song(song_id):
    song = Song.query.get_or_404(song_id)
    if song.user_id != current_user.id:
        return "Not authorized", 403
    try:
        os.remove(os.path.join(UPLOAD_DIR, song.filename))
    except OSError:
        pass
    db.session.delete(song)
    db.session.commit()
    return redirect(url_for('planner'))


@app.route('/audio/<path:filename>')
@login_required
def uploaded_audio(filename):
    return send_from_directory(UPLOAD_DIR, filename)


# ---------------- Plans (friends & plans, free-text people for now) ----------------

@app.route('/plan/new', methods=['POST'])
@login_required
def new_plan():
    title = request.form.get('title', '').strip()
    if title:
        plan = Plan(
            title=title,
            people=request.form.get('people', '').strip() or None,
            date=request.form.get('date', '').strip() or None,
            user_id=current_user.id
        )
        db.session.add(plan)
        db.session.commit()
    return redirect(url_for('planner'))


@app.route('/plan/<int:plan_id>/delete', methods=['POST'])
@login_required
def delete_plan(plan_id):
    plan = Plan.query.get_or_404(plan_id)
    if plan.user_id != current_user.id:
        return "Not authorized", 403
    db.session.delete(plan)
    db.session.commit()
    return redirect(url_for('planner'))


# ---------------- College schedule upload ----------------------------------

@app.route('/college-schedule/upload', methods=['POST'])
@login_required
def upload_college_schedule():
    file = request.files.get('schedule_file')
    if not file or file.filename == '':
        flash('Please choose a file to upload.')
        return redirect(url_for('planner'))
    if not allowed_schedule_doc(file.filename):
        flash(f'"{file.filename}" isn\'t supported. Use PDF, PNG, or JPG.')
        return redirect(url_for('planner'))

    try:
        # remove the old one, if any, so it won't pile up files
        if current_user.college_schedule_filename:
            old_path = os.path.join(SCHEDULE_UPLOAD_DIR, current_user.college_schedule_filename)
            if os.path.exists(old_path):
                os.remove(old_path)

        safe_name = secure_filename(file.filename)
        unique_name = f"{current_user.id}_{int(datetime.utcnow().timestamp())}_{safe_name}"
        file.save(os.path.join(SCHEDULE_UPLOAD_DIR, unique_name))
        current_user.college_schedule_filename = unique_name
        db.session.commit()
        flash('College schedule uploaded.')
    except Exception as e:
        flash(f'Something went wrong saving that file: {e}')

    return redirect(url_for('planner'))


@app.route('/college-schedule/view')
@login_required
def view_college_schedule():
    if not current_user.college_schedule_filename:
        return "No schedule uploaded yet", 404
    return send_from_directory(SCHEDULE_UPLOAD_DIR, current_user.college_schedule_filename)


@app.route('/college-schedule/delete', methods=['POST'])
@login_required
def delete_college_schedule():
    if current_user.college_schedule_filename:
        old_path = os.path.join(SCHEDULE_UPLOAD_DIR, current_user.college_schedule_filename)
        if os.path.exists(old_path):
            os.remove(old_path)
        current_user.college_schedule_filename = None
        db.session.commit()
        flash('College schedule removed.')
    return redirect(url_for('planner'))


# ---------------- Archive ----------------

@app.route('/archive')
@login_required
def archive():
    entries = Entry.query.filter_by(user_id=current_user.id).all()
    groups = {}
    for e in entries:
        year, month = e.date[:4], e.date[5:7]
        groups.setdefault(year, {}).setdefault(month, 0)
        groups[year][month] += 1
    sorted_years = sorted(groups.keys(), reverse=True)
    return render_template('archive.html', groups=groups, sorted_years=sorted_years)


@app.route('/archive/<year>/<month>')
@login_required
def archive_month(year, month):
    prefix = f"{year}-{month}"
    entries = Entry.query.filter(
        Entry.user_id == current_user.id,
        Entry.date.like(f"{prefix}%")
    ).order_by(Entry.date, Entry.start_time.is_(None), Entry.start_time).all()
    return render_template('archive_month.html', entries=entries, year=year, month=month)


@app.route('/calendar')
@app.route('/calendar/<int:year>/<int:month>')
@login_required
def calendar_view(year=None, month=None):
    today = date.today()
    year = year or today.year
    month = month or today.month

    cal = Calendar(firstweekday=6)  # Sunday-first
    weeks = cal.monthdayscalendar(year, month)  # 0 = day outside this month

    prefix = f"{year:04d}-{month:02d}"
    day_entries = Entry.query.filter(
        Entry.user_id == current_user.id,
        Entry.date.like(f"{prefix}%")
    ).all()
    counts = {}
    for e in day_entries:
        counts[e.date] = counts.get(e.date, 0) + 1

    prev_month, prev_year = (12, year - 1) if month == 1 else (month - 1, year)
    next_month, next_year = (1, year + 1) if month == 12 else (month + 1, year)

    return render_template(
        'calendar.html',
        year=year, month=month, month_label=MONTH_NAMES[month],
        weeks=weeks, counts=counts, today_str=today.isoformat(),
        prev_year=prev_year, prev_month=prev_month,
        next_year=next_year, next_month=next_month
    )


@app.route('/day/<date_str>')
@login_required
def day_view(date_str):
    entries = Entry.query.filter_by(user_id=current_user.id, date=date_str).filter(
        Entry.start_time.isnot(None)
    ).order_by(Entry.start_time).all()
    notes = Entry.query.filter_by(user_id=current_user.id, date=date_str).filter(
        Entry.start_time.is_(None)
    ).all()
    return render_template('day.html', entries=entries, notes=notes, date_str=date_str)


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
