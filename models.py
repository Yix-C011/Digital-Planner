from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    college_schedule_filename = db.Column(db.String(300), nullable=True)


class Entry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    content = db.Column(db.Text, nullable=True)
    date = db.Column(db.String(20), nullable=False)  # stored as 'YYYY-MM-DD'

    # Optional — when both are set, this entry renders as a precise
    # schedule block (e.g. 9:15 AM - 10:45 AM) instead of a plain note.
    start_time = db.Column(db.String(5), nullable=True)  # 'HH:MM', 24hr
    end_time = db.Column(db.String(5), nullable=True)    # 'HH:MM', 24hr

    # This is the key piece: every entry already belongs to a user.
    # Right now there's only ever one user, but nothing about this model
    # needs to change when you add real signups later.
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


class Task(db.Model):
    """A top priority / to-do item."""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    done = db.Column(db.Boolean, default=False)
    date = db.Column(db.String(20), nullable=False)  # 'YYYY-MM-DD' — which day this priority belongs to
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


class Reminder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    note = db.Column(db.String(300), nullable=True)
    due = db.Column(db.String(50), nullable=True)  # free text, e.g. "Aug 11, 11:59 PM"
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


class Song(db.Model):
    """An uploaded track — shown as a clickable cassette."""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    artist = db.Column(db.String(120), nullable=True)
    filename = db.Column(db.String(300), nullable=False)  # stored filename under static/audio/uploads
    last_played_at = db.Column(db.DateTime, nullable=True)  # used to build "history", newest first
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


class Plan(db.Model):
    """A shared plan — 'friends' are free-text names for now, not real accounts."""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    people = db.Column(db.String(200), nullable=True)  # e.g. "Mia, Jay"
    date = db.Column(db.String(20), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
