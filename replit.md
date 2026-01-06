# SpagFit - Military Fitness Tracker

## Overview
SpagFit is a comprehensive web application for tracking military physical fitness standards. It focuses on helping users achieve first-class scores on the US Marine Corps Physical Fitness Test (PFT), with the architecture designed to easily extend to other military branches.

## Current State
- Fully functional Flask web application
- User authentication system with secure password hashing
- USMC PFT scoring tables for all age groups and genders
- Personalized training plan generation (12-24 weeks)
- Progress tracking with interactive charts
- Team competition features with leaderboards
- Achievement/badge system

## Project Architecture

### Backend (Python/Flask)
- `main.py` - Flask application setup, routes, and business logic
- `models.py` - SQLAlchemy database models (User, Plan, ProgressLog, Team, TeamMembership, Achievement)
- `forms.py` - WTForms for all user inputs
- `usmc_pft_standards.py` - USMC PFT scoring calculations and age/gender normed tables

### Frontend (Templates)
- `templates/base.html` - Base template with Bootstrap 5 and navigation
- `templates/index.html` - Landing page
- `templates/login.html`, `register.html` - Authentication pages
- `templates/dashboard.html` - User dashboard with today's workout, streak, score
- `templates/profile.html` - User profile and fitness levels
- `templates/plan.html` - Training plan generation and viewing
- `templates/progress.html` - Workout logging and progress charts
- `templates/teams.html` - Team creation, joining, and management
- `templates/leaderboard.html` - Global and team rankings
- `templates/achievements.html` - Badge/achievement display

### Static Assets
- `static/style.css` - Custom CSS styles

### Database
- SQLite database (`instance/spagfit.db`)
- Models: User, Plan, ProgressLog, Team, TeamMembership, Achievement

## Key Features

### PFT Events Tracked
1. **Pull-ups** - Max repetition dead-hang pull-ups
2. **Plank** - Forearm plank hold for time
3. **3-Mile Run** - Timed run

### Scoring System
- Each event: 0-100 points
- Total: 0-300 points
- First Class: 235+ points
- Second Class: 200-234 points
- Third Class: 150-199 points

### Training Plans
- Personalized based on current fitness levels
- Progressive weekly goals
- Daily workout breakdowns by focus area
- Adjustable timeline (12-24 weeks)

## User Preferences
(None recorded yet)

## Recent Changes
- January 6, 2026: Initial complete build of SpagFit application
  - Full user authentication system
  - USMC PFT scoring for all age/gender groups
  - Training plan generation
  - Progress tracking with Chart.js
  - Team competition features
  - Achievement system
  - Responsive Bootstrap 5 design

## Running the Application
```bash
python main.py
```
Server runs on http://0.0.0.0:5000

## Environment Variables
- `SESSION_SECRET` - Flask session secret key (auto-generated if not set)

## Future Enhancements
- Additional military standards (Army APFT, Navy PRT, Air Force PT)
- Push-up alternative scoring
- Detailed workout tutorials
- Email notifications for team challenges
- Mobile app integration
