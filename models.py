from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    current_pullups = db.Column(db.Integer, default=0)
    current_pushups = db.Column(db.Integer, default=0)
    current_plank_seconds = db.Column(db.Integer, default=0)
    current_run_seconds = db.Column(db.Integer, default=0)
    selected_standard = db.Column(db.String(50), default='USMC PFT')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    plans = db.relationship('Plan', backref='user', lazy=True, cascade='all, delete-orphan')
    progress_logs = db.relationship('ProgressLog', backref='user', lazy=True, cascade='all, delete-orphan')
    achievements = db.relationship('Achievement', backref='user', lazy=True, cascade='all, delete-orphan')
    team_memberships = db.relationship('TeamMembership', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def get_streak(self):
        logs = ProgressLog.query.filter_by(user_id=self.id).order_by(ProgressLog.date.desc()).all()
        if not logs:
            return 0
        streak = 0
        today = datetime.utcnow().date()
        current_date = today
        for log in logs:
            log_date = log.date.date() if isinstance(log.date, datetime) else log.date
            if log_date == current_date:
                streak += 1
                current_date = current_date.replace(day=current_date.day - 1) if current_date.day > 1 else None
                if current_date is None:
                    break
            elif log_date < current_date:
                break
        return streak

class Plan(db.Model):
    __tablename__ = 'plans'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    standard_type = db.Column(db.String(50), nullable=False)
    weeks = db.Column(db.Integer, default=20)
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    plan_data = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ProgressLog(db.Model):
    __tablename__ = 'progress_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    pullups = db.Column(db.Integer, default=0)
    pushups = db.Column(db.Integer, default=0)
    plank_seconds = db.Column(db.Integer, default=0)
    run_seconds = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text)
    workout_type = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Team(db.Model):
    __tablename__ = 'teams'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    join_code = db.Column(db.String(20), unique=True)
    
    memberships = db.relationship('TeamMembership', backref='team', lazy=True, cascade='all, delete-orphan')
    creator = db.relationship('User', backref='created_teams', foreign_keys=[created_by])

class TeamMembership(db.Model):
    __tablename__ = 'team_memberships'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey('teams.id'), nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    role = db.Column(db.String(20), default='member')

class Achievement(db.Model):
    __tablename__ = 'achievements'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    icon = db.Column(db.String(50))
    earned_at = db.Column(db.DateTime, default=datetime.utcnow)

ACHIEVEMENT_DEFINITIONS = [
    {'name': 'First Workout', 'description': 'Logged your first workout', 'icon': 'bi-star-fill', 'condition': 'first_log'},
    {'name': 'First 10 Pull-ups', 'description': 'Achieved 10 pull-ups in a session', 'icon': 'bi-trophy-fill', 'condition': 'pullups_10'},
    {'name': 'First 20 Pull-ups', 'description': 'Achieved 20 pull-ups in a session', 'icon': 'bi-trophy-fill', 'condition': 'pullups_20'},
    {'name': 'Sub-27:00 3-Mile', 'description': 'Ran 3 miles in under 27 minutes', 'icon': 'bi-stopwatch-fill', 'condition': 'run_sub27'},
    {'name': 'Sub-24:00 3-Mile', 'description': 'Ran 3 miles in under 24 minutes', 'icon': 'bi-stopwatch-fill', 'condition': 'run_sub24'},
    {'name': 'Sub-21:00 3-Mile', 'description': 'Ran 3 miles in under 21 minutes', 'icon': 'bi-lightning-fill', 'condition': 'run_sub21'},
    {'name': '3-Minute Plank', 'description': 'Held a plank for 3 minutes', 'icon': 'bi-shield-fill', 'condition': 'plank_180'},
    {'name': '4-Minute Plank', 'description': 'Held a plank for 4 minutes', 'icon': 'bi-shield-fill', 'condition': 'plank_240'},
    {'name': 'First-Class PFT', 'description': 'Achieved a first-class PFT score (235+)', 'icon': 'bi-award-fill', 'condition': 'first_class'},
    {'name': 'Perfect Score', 'description': 'Achieved a perfect 300 PFT score', 'icon': 'bi-gem', 'condition': 'perfect_score'},
    {'name': '7-Day Streak', 'description': 'Logged workouts 7 days in a row', 'icon': 'bi-fire', 'condition': 'streak_7'},
    {'name': '30-Day Streak', 'description': 'Logged workouts 30 days in a row', 'icon': 'bi-fire', 'condition': 'streak_30'},
    {'name': 'Team Player', 'description': 'Joined a team', 'icon': 'bi-people-fill', 'condition': 'joined_team'},
]
