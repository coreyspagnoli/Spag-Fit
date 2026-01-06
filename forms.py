from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, IntegerField, SelectField, TextAreaField, DateField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, NumberRange, ValidationError
from models import User

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already taken. Please choose another.')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please use another.')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class ProfileForm(FlaskForm):
    age = IntegerField('Age', validators=[Optional(), NumberRange(min=17, max=100)])
    gender = SelectField('Gender', choices=[('male', 'Male'), ('female', 'Female')], validators=[DataRequired()])
    current_pullups = IntegerField('Current Max Pull-ups', validators=[Optional(), NumberRange(min=0, max=50)])
    current_pushups = IntegerField('Current Max Push-ups', validators=[Optional(), NumberRange(min=0, max=100)])
    current_plank_minutes = IntegerField('Current Plank (minutes)', validators=[Optional(), NumberRange(min=0, max=10)])
    current_plank_seconds = IntegerField('Current Plank (seconds)', validators=[Optional(), NumberRange(min=0, max=59)])
    current_run_minutes = IntegerField('Current 3-Mile Run (minutes)', validators=[Optional(), NumberRange(min=15, max=60)])
    current_run_seconds = IntegerField('Current 3-Mile Run (seconds)', validators=[Optional(), NumberRange(min=0, max=59)])
    selected_standard = SelectField('Fitness Standard', choices=[
        ('USMC PFT', 'US Marine Corps PFT')
    ])
    submit = SubmitField('Update Profile')

class GeneratePlanForm(FlaskForm):
    weeks = SelectField('Training Timeline', choices=[
        ('12', '12 Weeks'),
        ('16', '16 Weeks'),
        ('20', '20 Weeks'),
        ('24', '24 Weeks')
    ], default='20')
    submit = SubmitField('Generate Plan')

class ProgressLogForm(FlaskForm):
    date = DateField('Date', validators=[DataRequired()])
    pullups = IntegerField('Pull-ups', validators=[Optional(), NumberRange(min=0, max=50)])
    pushups = IntegerField('Push-ups', validators=[Optional(), NumberRange(min=0, max=100)])
    plank_minutes = IntegerField('Plank (minutes)', validators=[Optional(), NumberRange(min=0, max=10)])
    plank_seconds = IntegerField('Plank (seconds)', validators=[Optional(), NumberRange(min=0, max=59)])
    run_minutes = IntegerField('3-Mile Run (minutes)', validators=[Optional(), NumberRange(min=0, max=60)])
    run_seconds = IntegerField('3-Mile Run (seconds)', validators=[Optional(), NumberRange(min=0, max=59)])
    workout_type = SelectField('Workout Type', choices=[
        ('full_test', 'Full PFT Test'),
        ('pullups', 'Pull-ups Training'),
        ('pushups', 'Push-ups Training'),
        ('plank', 'Plank Training'),
        ('run', 'Running'),
        ('mixed', 'Mixed Workout')
    ])
    notes = TextAreaField('Notes', validators=[Optional(), Length(max=500)])
    submit = SubmitField('Log Workout')

class CreateTeamForm(FlaskForm):
    name = StringField('Team Name', validators=[DataRequired(), Length(min=3, max=100)])
    description = TextAreaField('Description', validators=[Optional(), Length(max=500)])
    submit = SubmitField('Create Team')

class JoinTeamForm(FlaskForm):
    join_code = StringField('Join Code', validators=[DataRequired(), Length(min=6, max=20)])
    submit = SubmitField('Join Team')
