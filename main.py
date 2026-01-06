import os
import json
import secrets
from datetime import datetime, timedelta
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Plan, ProgressLog, Team, TeamMembership, Achievement, ACHIEVEMENT_DEFINITIONS
from forms import RegistrationForm, LoginForm, ProfileForm, GeneratePlanForm, ProgressLogForm, CreateTeamForm, JoinTeamForm
from usmc_pft_standards import (
    calculate_pullup_score, calculate_plank_score, calculate_run_score,
    calculate_total_pft_score, get_pft_class, format_time, get_age_group, USMC_PFT_STANDARDS
)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', secrets.token_hex(32))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///spagfit.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.after_request
def add_header(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

with app.app_context():
    db.create_all()

MOTIVATIONAL_QUOTES = [
    "Pain is weakness leaving the body.",
    "The only easy day was yesterday.",
    "Sweat now, shine later.",
    "Every workout counts. Every rep matters.",
    "Your body can stand almost anything. It's your mind you have to convince.",
    "The harder you work, the harder it is to surrender.",
    "Fitness is not about being better than someone else. It's about being better than you used to be.",
    "Push yourself because no one else is going to do it for you.",
    "Success starts with self-discipline.",
    "One day or day one. You decide."
]

def get_random_quote():
    import random
    return random.choice(MOTIVATIONAL_QUOTES)

def check_and_award_achievements(user, log=None):
    existing = [a.name for a in user.achievements]
    new_achievements = []
    
    logs = ProgressLog.query.filter_by(user_id=user.id).all()
    
    if len(logs) >= 1 and 'First Workout' not in existing:
        new_achievements.append({'name': 'First Workout', 'description': 'Logged your first workout', 'icon': 'bi-star-fill'})
    
    max_pullups = max([l.pullups or 0 for l in logs], default=0)
    if max_pullups >= 10 and 'First 10 Pull-ups' not in existing:
        new_achievements.append({'name': 'First 10 Pull-ups', 'description': 'Achieved 10 pull-ups in a session', 'icon': 'bi-trophy-fill'})
    if max_pullups >= 20 and 'First 20 Pull-ups' not in existing:
        new_achievements.append({'name': 'First 20 Pull-ups', 'description': 'Achieved 20 pull-ups in a session', 'icon': 'bi-trophy-fill'})
    
    min_run = min([l.run_seconds for l in logs if l.run_seconds and l.run_seconds > 0], default=9999)
    if min_run <= 1620 and 'Sub-27:00 3-Mile' not in existing:
        new_achievements.append({'name': 'Sub-27:00 3-Mile', 'description': 'Ran 3 miles in under 27 minutes', 'icon': 'bi-stopwatch-fill'})
    if min_run <= 1440 and 'Sub-24:00 3-Mile' not in existing:
        new_achievements.append({'name': 'Sub-24:00 3-Mile', 'description': 'Ran 3 miles in under 24 minutes', 'icon': 'bi-stopwatch-fill'})
    if min_run <= 1260 and 'Sub-21:00 3-Mile' not in existing:
        new_achievements.append({'name': 'Sub-21:00 3-Mile', 'description': 'Ran 3 miles in under 21 minutes', 'icon': 'bi-lightning-fill'})
    
    max_plank = max([l.plank_seconds or 0 for l in logs], default=0)
    if max_plank >= 180 and '3-Minute Plank' not in existing:
        new_achievements.append({'name': '3-Minute Plank', 'description': 'Held a plank for 3 minutes', 'icon': 'bi-shield-fill'})
    if max_plank >= 240 and '4-Minute Plank' not in existing:
        new_achievements.append({'name': '4-Minute Plank', 'description': 'Held a plank for 4 minutes', 'icon': 'bi-shield-fill'})
    
    for log in logs:
        if log.pullups and log.plank_seconds and log.run_seconds:
            score = calculate_total_pft_score(log.pullups, log.plank_seconds, log.run_seconds, user.gender or 'male', user.age or 25)
            if score >= 235 and 'First-Class PFT' not in existing:
                new_achievements.append({'name': 'First-Class PFT', 'description': 'Achieved a first-class PFT score (235+)', 'icon': 'bi-award-fill'})
            if score >= 300 and 'Perfect Score' not in existing:
                new_achievements.append({'name': 'Perfect Score', 'description': 'Achieved a perfect 300 PFT score', 'icon': 'bi-gem'})
    
    streak = user.get_streak()
    if streak >= 7 and '7-Day Streak' not in existing:
        new_achievements.append({'name': '7-Day Streak', 'description': 'Logged workouts 7 days in a row', 'icon': 'bi-fire'})
    if streak >= 30 and '30-Day Streak' not in existing:
        new_achievements.append({'name': '30-Day Streak', 'description': 'Logged workouts 30 days in a row', 'icon': 'bi-fire'})
    
    if user.team_memberships and 'Team Player' not in existing:
        new_achievements.append({'name': 'Team Player', 'description': 'Joined a team', 'icon': 'bi-people-fill'})
    
    for ach in new_achievements:
        achievement = Achievement(user_id=user.id, name=ach['name'], description=ach['description'], icon=ach['icon'])
        db.session.add(achievement)
    
    db.session.commit()
    return new_achievements

def generate_training_plan(user, weeks):
    plan_data = []
    gender = user.gender or 'male'
    age = user.age or 25
    
    current_pullups = user.current_pullups or 0
    current_plank = user.current_plank_seconds or 60
    current_run = user.current_run_seconds or 1800
    
    age_group = get_age_group(age)
    standards = USMC_PFT_STANDARDS[gender][age_group]
    target_pullups = standards['pullups']['max_reps']
    target_plank = standards['plank']['max_seconds']
    target_run = standards['run']['max_seconds']
    
    pullup_increment = max(1, (target_pullups - current_pullups) / weeks) if current_pullups < target_pullups else 0
    plank_increment = max(5, (target_plank - current_plank) / weeks) if current_plank < target_plank else 0
    run_decrement = max(10, (current_run - target_run) / weeks) if current_run > target_run else 0
    
    workout_templates = {
        'Monday': {'focus': 'Upper Body', 'type': 'strength'},
        'Tuesday': {'focus': 'Running', 'type': 'cardio'},
        'Wednesday': {'focus': 'Core & Plank', 'type': 'core'},
        'Thursday': {'focus': 'Running', 'type': 'cardio'},
        'Friday': {'focus': 'Full Body', 'type': 'mixed'},
        'Saturday': {'focus': 'Long Run', 'type': 'endurance'},
        'Sunday': {'focus': 'Rest/Active Recovery', 'type': 'rest'}
    }
    
    for week in range(1, weeks + 1):
        week_pullups = min(target_pullups, int(current_pullups + pullup_increment * week))
        week_plank = min(target_plank, int(current_plank + plank_increment * week))
        week_run = max(target_run, int(current_run - run_decrement * week))
        
        week_data = {
            'week': week,
            'pullup_goal': week_pullups,
            'plank_goal': week_plank,
            'run_goal': week_run,
            'days': []
        }
        
        for day, template in workout_templates.items():
            if template['type'] == 'strength':
                workout = {
                    'day': day,
                    'focus': template['focus'],
                    'exercises': [
                        f"Pull-ups: {max(1, week_pullups - 3)} x 4 sets",
                        f"Push-ups: {20 + week * 2} x 3 sets",
                        "Dips: 10-15 reps x 3 sets",
                        "Rows: 12 reps x 3 sets"
                    ]
                }
            elif template['type'] == 'cardio':
                pace = week_run // 3
                workout = {
                    'day': day,
                    'focus': template['focus'],
                    'exercises': [
                        f"Interval Run: 6 x 400m at {format_time(pace // 4)} pace",
                        "Recovery jog between intervals",
                        "Cool down: 10 min easy jog"
                    ]
                }
            elif template['type'] == 'core':
                workout = {
                    'day': day,
                    'focus': template['focus'],
                    'exercises': [
                        f"Plank: Hold for {week_plank // 60}:{week_plank % 60:02d}",
                        "Side Planks: 45 sec each side",
                        "Leg Raises: 15 reps x 3 sets",
                        "Mountain Climbers: 30 sec x 3 sets"
                    ]
                }
            elif template['type'] == 'mixed':
                workout = {
                    'day': day,
                    'focus': template['focus'],
                    'exercises': [
                        f"Pull-ups: {max(1, week_pullups - 5)} x 3 sets",
                        f"Plank: {max(30, week_plank - 30)} seconds x 2",
                        "Burpees: 10 reps x 3 sets",
                        "1.5 mile run at moderate pace"
                    ]
                }
            elif template['type'] == 'endurance':
                workout = {
                    'day': day,
                    'focus': template['focus'],
                    'exercises': [
                        f"3-mile run at target pace: {format_time(week_run)}",
                        "Focus on maintaining steady pace",
                        "Cool down: 5 min walk"
                    ]
                }
            else:
                workout = {
                    'day': day,
                    'focus': template['focus'],
                    'exercises': [
                        "Light stretching: 15 minutes",
                        "Foam rolling",
                        "Optional: 20 min easy walk or swim"
                    ]
                }
            
            week_data['days'].append(workout)
        
        plan_data.append(week_data)
    
    return json.dumps(plan_data)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            flash('Logged in successfully!', 'success')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')
    
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    quote = get_random_quote()
    streak = current_user.get_streak()
    
    latest_log = ProgressLog.query.filter_by(user_id=current_user.id).order_by(ProgressLog.date.desc()).first()
    
    current_score = 0
    pft_class = "Not Yet Tested"
    if latest_log and latest_log.pullups and latest_log.plank_seconds and latest_log.run_seconds:
        current_score = calculate_total_pft_score(
            latest_log.pullups, latest_log.plank_seconds, latest_log.run_seconds,
            current_user.gender or 'male', current_user.age or 25
        )
        pft_class = get_pft_class(current_score)
    
    active_plan = Plan.query.filter_by(user_id=current_user.id).order_by(Plan.created_at.desc()).first()
    current_week = None
    today_workout = None
    
    if active_plan and active_plan.plan_data:
        plan_data = json.loads(active_plan.plan_data)
        days_since_start = (datetime.utcnow() - active_plan.start_date).days
        week_number = min(len(plan_data), max(1, days_since_start // 7 + 1))
        current_week = plan_data[week_number - 1] if plan_data else None
        
        day_of_week = datetime.utcnow().strftime('%A')
        if current_week:
            for day in current_week['days']:
                if day['day'] == day_of_week:
                    today_workout = day
                    break
    
    achievements = Achievement.query.filter_by(user_id=current_user.id).order_by(Achievement.earned_at.desc()).limit(5).all()
    
    return render_template('dashboard.html', 
                          quote=quote, streak=streak, 
                          current_score=current_score, pft_class=pft_class,
                          active_plan=active_plan, current_week=current_week,
                          today_workout=today_workout, achievements=achievements,
                          format_time=format_time)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm()
    
    if form.validate_on_submit():
        current_user.age = form.age.data
        current_user.gender = form.gender.data
        current_user.current_pullups = form.current_pullups.data or 0
        current_user.current_pushups = form.current_pushups.data or 0
        current_user.current_plank_seconds = (form.current_plank_minutes.data or 0) * 60 + (form.current_plank_seconds.data or 0)
        current_user.current_run_seconds = (form.current_run_minutes.data or 0) * 60 + (form.current_run_seconds.data or 0)
        current_user.selected_standard = form.selected_standard.data
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    form.age.data = current_user.age
    form.gender.data = current_user.gender
    form.current_pullups.data = current_user.current_pullups
    form.current_pushups.data = current_user.current_pushups
    form.current_plank_minutes.data = current_user.current_plank_seconds // 60 if current_user.current_plank_seconds else 0
    form.current_plank_seconds.data = current_user.current_plank_seconds % 60 if current_user.current_plank_seconds else 0
    form.current_run_minutes.data = current_user.current_run_seconds // 60 if current_user.current_run_seconds else 0
    form.current_run_seconds.data = current_user.current_run_seconds % 60 if current_user.current_run_seconds else 0
    form.selected_standard.data = current_user.selected_standard
    
    return render_template('profile.html', form=form)

@app.route('/plan', methods=['GET', 'POST'])
@login_required
def plan():
    form = GeneratePlanForm()
    
    if form.validate_on_submit():
        weeks = int(form.weeks.data)
        plan_data = generate_training_plan(current_user, weeks)
        
        new_plan = Plan(
            user_id=current_user.id,
            name=f"{current_user.selected_standard or 'USMC PFT'} - {weeks} Week Plan",
            standard_type=current_user.selected_standard or 'USMC PFT',
            weeks=weeks,
            plan_data=plan_data,
            start_date=datetime.utcnow()
        )
        db.session.add(new_plan)
        db.session.commit()
        flash(f'{weeks}-week training plan generated!', 'success')
        return redirect(url_for('plan'))
    
    active_plan = Plan.query.filter_by(user_id=current_user.id).order_by(Plan.created_at.desc()).first()
    plan_data = None
    current_week_num = 1
    
    if active_plan and active_plan.plan_data:
        plan_data = json.loads(active_plan.plan_data)
        days_since_start = (datetime.utcnow() - active_plan.start_date).days
        current_week_num = min(len(plan_data), max(1, days_since_start // 7 + 1))
    
    return render_template('plan.html', form=form, active_plan=active_plan, 
                          plan_data=plan_data, current_week_num=current_week_num,
                          format_time=format_time)

@app.route('/progress', methods=['GET', 'POST'])
@login_required
def progress():
    form = ProgressLogForm()
    form.date.data = datetime.utcnow().date()
    
    if form.validate_on_submit():
        plank_seconds = (form.plank_minutes.data or 0) * 60 + (form.plank_seconds.data or 0)
        run_seconds = (form.run_minutes.data or 0) * 60 + (form.run_seconds.data or 0)
        
        log = ProgressLog(
            user_id=current_user.id,
            date=form.date.data,
            pullups=form.pullups.data,
            pushups=form.pushups.data,
            plank_seconds=plank_seconds if plank_seconds > 0 else None,
            run_seconds=run_seconds if run_seconds > 0 else None,
            workout_type=form.workout_type.data,
            notes=form.notes.data
        )
        db.session.add(log)
        db.session.commit()
        
        new_achievements = check_and_award_achievements(current_user, log)
        if new_achievements:
            for ach in new_achievements:
                flash(f'Achievement Unlocked: {ach["name"]}!', 'success')
        else:
            flash('Workout logged successfully!', 'success')
        
        return redirect(url_for('progress'))
    
    logs = ProgressLog.query.filter_by(user_id=current_user.id).order_by(ProgressLog.date.desc()).limit(50).all()
    
    chart_data = {
        'labels': [],
        'pullups': [],
        'plank': [],
        'run': [],
        'scores': []
    }
    
    for log in reversed(logs):
        chart_data['labels'].append(log.date.strftime('%m/%d'))
        chart_data['pullups'].append(log.pullups or 0)
        chart_data['plank'].append((log.plank_seconds or 0) // 60)
        chart_data['run'].append((log.run_seconds or 0) // 60 if log.run_seconds else 0)
        
        if log.pullups and log.plank_seconds and log.run_seconds:
            score = calculate_total_pft_score(
                log.pullups, log.plank_seconds, log.run_seconds,
                current_user.gender or 'male', current_user.age or 25
            )
            chart_data['scores'].append(score)
        else:
            chart_data['scores'].append(None)
    
    latest_log = logs[0] if logs else None
    projected_score = 0
    pft_class = "Not Yet Tested"
    score_breakdown = {'pullup': 0, 'plank': 0, 'run': 0}
    
    if latest_log and latest_log.pullups and latest_log.plank_seconds and latest_log.run_seconds:
        score_breakdown['pullup'] = calculate_pullup_score(latest_log.pullups, current_user.gender or 'male', current_user.age or 25)
        score_breakdown['plank'] = calculate_plank_score(latest_log.plank_seconds, current_user.gender or 'male', current_user.age or 25)
        score_breakdown['run'] = calculate_run_score(latest_log.run_seconds, current_user.gender or 'male', current_user.age or 25)
        projected_score = sum(score_breakdown.values())
        pft_class = get_pft_class(projected_score)
    
    return render_template('progress.html', form=form, logs=logs, 
                          chart_data=json.dumps(chart_data),
                          projected_score=projected_score, pft_class=pft_class,
                          score_breakdown=score_breakdown, format_time=format_time)

@app.route('/teams', methods=['GET', 'POST'])
@login_required
def teams():
    create_form = CreateTeamForm()
    join_form = JoinTeamForm()
    
    if create_form.validate_on_submit() and 'create_submit' in request.form:
        join_code = secrets.token_urlsafe(6)
        team = Team(
            name=create_form.name.data,
            description=create_form.description.data,
            created_by=current_user.id,
            join_code=join_code
        )
        db.session.add(team)
        db.session.commit()
        
        membership = TeamMembership(user_id=current_user.id, team_id=team.id, role='admin')
        db.session.add(membership)
        db.session.commit()
        
        check_and_award_achievements(current_user)
        flash(f'Team "{team.name}" created! Join code: {join_code}', 'success')
        return redirect(url_for('teams'))
    
    if join_form.validate_on_submit() and 'join_submit' in request.form:
        team = Team.query.filter_by(join_code=join_form.join_code.data).first()
        if team:
            existing = TeamMembership.query.filter_by(user_id=current_user.id, team_id=team.id).first()
            if existing:
                flash('You are already a member of this team.', 'warning')
            else:
                membership = TeamMembership(user_id=current_user.id, team_id=team.id)
                db.session.add(membership)
                db.session.commit()
                check_and_award_achievements(current_user)
                flash(f'Joined team "{team.name}"!', 'success')
        else:
            flash('Invalid join code.', 'danger')
        return redirect(url_for('teams'))
    
    my_teams = []
    for membership in current_user.team_memberships:
        team = membership.team
        members_data = []
        for m in team.memberships:
            user = m.user
            latest_log = ProgressLog.query.filter_by(user_id=user.id).order_by(ProgressLog.date.desc()).first()
            score = 0
            if latest_log and latest_log.pullups and latest_log.plank_seconds and latest_log.run_seconds:
                score = calculate_total_pft_score(
                    latest_log.pullups, latest_log.plank_seconds, latest_log.run_seconds,
                    user.gender or 'male', user.age or 25
                )
            members_data.append({
                'username': user.username,
                'score': score,
                'streak': user.get_streak(),
                'role': m.role
            })
        
        members_data.sort(key=lambda x: x['score'], reverse=True)
        total_points = sum(m['score'] for m in members_data)
        
        my_teams.append({
            'team': team,
            'members': members_data,
            'total_points': total_points,
            'role': membership.role
        })
    
    return render_template('teams.html', create_form=create_form, join_form=join_form, my_teams=my_teams)

@app.route('/team/<int:team_id>/leave')
@login_required
def leave_team(team_id):
    membership = TeamMembership.query.filter_by(user_id=current_user.id, team_id=team_id).first()
    if membership:
        db.session.delete(membership)
        db.session.commit()
        flash('You have left the team.', 'info')
    return redirect(url_for('teams'))

@app.route('/leaderboard')
@login_required
def leaderboard():
    users = User.query.all()
    leaderboard_data = []
    
    for user in users:
        latest_log = ProgressLog.query.filter_by(user_id=user.id).order_by(ProgressLog.date.desc()).first()
        score = 0
        if latest_log and latest_log.pullups and latest_log.plank_seconds and latest_log.run_seconds:
            score = calculate_total_pft_score(
                latest_log.pullups, latest_log.plank_seconds, latest_log.run_seconds,
                user.gender or 'male', user.age or 25
            )
        
        if score > 0:
            leaderboard_data.append({
                'username': user.username,
                'score': score,
                'pft_class': get_pft_class(score),
                'age_group': get_age_group(user.age),
                'gender': user.gender or 'male',
                'streak': user.get_streak(),
                'achievements': len(user.achievements)
            })
    
    leaderboard_data.sort(key=lambda x: x['score'], reverse=True)
    
    for i, entry in enumerate(leaderboard_data):
        entry['rank'] = i + 1
    
    age_groups = {}
    for entry in leaderboard_data:
        key = f"{entry['gender'].title()} {entry['age_group']}"
        if key not in age_groups:
            age_groups[key] = []
        age_groups[key].append(entry)
    
    team_leaderboard = []
    teams = Team.query.all()
    for team in teams:
        total_score = 0
        member_count = 0
        for membership in team.memberships:
            user = membership.user
            latest_log = ProgressLog.query.filter_by(user_id=user.id).order_by(ProgressLog.date.desc()).first()
            if latest_log and latest_log.pullups and latest_log.plank_seconds and latest_log.run_seconds:
                score = calculate_total_pft_score(
                    latest_log.pullups, latest_log.plank_seconds, latest_log.run_seconds,
                    user.gender or 'male', user.age or 25
                )
                total_score += score
                member_count += 1
        
        if member_count > 0:
            team_leaderboard.append({
                'name': team.name,
                'total_score': total_score,
                'member_count': member_count,
                'avg_score': total_score // member_count
            })
    
    team_leaderboard.sort(key=lambda x: x['total_score'], reverse=True)
    
    return render_template('leaderboard.html', 
                          leaderboard=leaderboard_data[:50],
                          age_groups=age_groups,
                          team_leaderboard=team_leaderboard)

@app.route('/achievements')
@login_required
def achievements():
    earned = Achievement.query.filter_by(user_id=current_user.id).all()
    earned_names = [a.name for a in earned]
    
    all_achievements = []
    for ach_def in ACHIEVEMENT_DEFINITIONS:
        all_achievements.append({
            'name': ach_def['name'],
            'description': ach_def['description'],
            'icon': ach_def['icon'],
            'earned': ach_def['name'] in earned_names,
            'earned_at': next((a.earned_at for a in earned if a.name == ach_def['name']), None)
        })
    
    return render_template('achievements.html', achievements=all_achievements)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
