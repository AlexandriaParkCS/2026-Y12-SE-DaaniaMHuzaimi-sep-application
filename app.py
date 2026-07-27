from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import date
import os

# Import our helper functions from utlis.py
from utils import calculate_level, get_personal_records, get_chart_data

# app setup
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'gymtracker-123')

# SQLite database file stored locally
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gymtracker.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# db models
class User(db.Model):
    id        =db.Column(db.Integer, primary_key=True)
    username  =db.Column(db.String(80), unique=True, nullable=False)
    email     =db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)

    workouts = db.relationship('WorkoutLog', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


class WorkoutLog(db.Model):
    id              =db.Column(db.Integer, primary_key=True)
    user_id         =db.Column(db. Integer, db.ForeignKey('user.id'), nullable=False)
    exercise_name   =db.Column(db.String(100), nullable=False)
    sets            =db.Column(db.Integer, nullable=False)
    reps            =db.Column(db.Integer, nullable=False)
    weight_kg       =db.Column(db.Float, nullable=False)
    date            =db.Column(db.String(20), nullable=False) # e.g. "2026-05-01"
    notes           =db.Column(db.String(300), default='')

    def to_dict(self):
        return {
            'id':             self.id,
            'exercise_name':  self.exercise_name,
            'sets':           self.sets,
            'reps':           self.reps,
            'weight_kg':      self.weight_kg,
            'date':           self.date,
            'notes':          self.notes
        }

    @classmethod
    def get_by_user(cls, user_id):
        """Return all workouts for a user, newest first."""
        return cls.query.filter_by(user_id=user_id)\
                        .order_by(cls.date.desc()).all()
    
    def __repr__(self):
        return f'<WorkoutLog {self.exercise_name} on {self.date}>'



def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


EXERCISES = [ 
    'Bench Press', 'Squat', 'Deadlift', 'Overhead Press',
    'Barbell Row', 'Pull Up', 'Push Up', 'Dumbbell Curl',
    'Tricep Dip', 'Leg Press', 'Lunges', 'Plank',
    'Cable Row', 'Lat Pulldown', 'Hip Thrust', 'Other'
]

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():

    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        error = None
        if not username or not email or not password:
            error = 'All fields are required.'
        elif len(username) < 3:
            error = 'Username must be at least 3 characters.'
        elif len(password) < 8:
            error = 'Password must be at least 8 characters.'
        elif password != confirm:
            error = 'Passwords do not match.'
        elif User.query.filter_by(email=email).first():
            error = 'An account with that email already exists.'
        elif User.query.filter_by(username=username).first():
            error = 'That username is already taken.'

        if error:
            flash(error, 'danger')
            return render_template('register.html')

        new_user = User(username=username, email=email)
        new_user.set_password(password) # hashes the password
        db.session.add(new_user)
        db.session.commit()

        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')
    

@app.route('/login', methods=['GET', 'POST'])
def login():

    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    if request.method == "POST":
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()

        if user is None or not user.check_password(password):
            flash('Invalid email or password.', 'danger')
            return render_template('login.html')

        session.clear()
        session['user_id'] = user.id
        session['username' ] = user.username

        flash(f'Welcome back, {user.username}!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    user     = db.session.get(User, session['user_id'])
    workouts = WorkoutLog.get_by_user(user.id)  # uses new classmethod
    # added progression 
    level_info = calculate_level(len(workouts))
    return render_template('dashboard.html', user=user, 
                           workouts=workouts, level_info=level_info)



@app.route('/log', methods=['GET', 'POST'])
@login_required
def log_workout():
    """
    GET  - Show the log workout form.
    POST - Validate inputs and save the workout to the database.
    """
    if request.method == 'POST':
        exercise = request.form.get('exercise_name', '').strip()
        sets_str = request.form.get('sets', '').strip()
        reps_str = request.form.get('reps', '').strip()
        weight_str = request.form.get('weight_kg', '').strip()
        log_date = request.form.get('date', '').strip()
        notes = request.form.get('notes', '').strip()
    
        # --Server-side validation ---------------------------------------
        error = None
        if not exercise or not sets_str or not reps_str or not weight_str or not log_date:
            error = 'Please fill in all required fields.'
        else:
            # Make sure sets, reps, weight are valid numbers
            try:
                sets = int(sets_str)
                reps = int(reps_str)
                weight = float(weight_str)
            except ValueError:
                error = 'Sets and reps must be whole numbers; weight must be a number.'
            else:
                if sets <= 0 or reps <= 0:
                    error = 'Sets and reps must be greater than zero.'
                elif weight < 0: 
                    error = 'Weight cannot be negative.'
        
        if error:
            flash(error, 'danger')
            # Pass today's date and exercises back so form keeps its values 
            return render_template('log_workout.html',
                                   exercises=EXERCISES,
                                   today=date.today().isoformat())
        
        # Save to db
        workout = WorkoutLog(
            user_id         = session['user_id'],
            exercise_name   = exercise, 
            sets            = sets,
            reps            = reps,
            weight_kg       = weight,
            date            = log_date, 
            notes           = notes
        )
        db.session.add(workout)
        db.session.commit()

        flash(f'Workout logged: {exercise} - {sets}x{reps} at {weight}kg', 'success')
        return redirect(url_for('dashboard'))

    # GET request - show empty form with today's date pre-filled 
    return render_template('log_workout.html',
                            exercises=EXERCISES,
                            today=date.today().isoformat())
@app.route('/delete/<int:workout_id>', methods=['POST'])
@login_required
def delete_workout(workout_id):
    """
    Delete a workout entry.
    We check it belongs to the current user before deleting - security!
    """
    workout = db.session.get(WorkoutLog, workout_id)

    # Make sure the workout exists AND belongs to this user
    if workout is None or workout.user_id != session['user_id']:
        flash('Workout not found.', 'danger')
        return redirect(url_for('dashboard'))

    db.session.delete(workout)
    db.session.commit()
    flash('Workout deleted.', 'info')
    return redirect(url_for('dashboard'))



#progress pagge 

@app.route('/progress')
@login_required
def progress():
    """Show personal records and Chart.js line chart per exercise."""
    workouts         = WorkoutLog.get_by_user(session['user_id'])
    records          = get_personal_records (workouts)
    logged_exercises = sorted(set(w.exercise_name for w in workouts))

    default_exercise = records[0]['exercise'] if records else ''
    selected         = request.args.get('exercise', default_exercise)
    dates, weights   = get_chart_data(workouts, selected)

    return render_template(
        'progress.html',
        records=records,
        logged_exercises=logged_exercises,
        selected_exercise=selected,
        chart_dates=dates,
        chart_weights=weights,
    )

# charts


@app.route('/api/chart-data')
@login_required
def chart_data():
    """
    Returns JSON data for Chart.js when user switches exercise in the dropdown.
    This is a mini API - it returns data, not a web page.
    """
    exercise        = request.args.get('exercise', '')
    workouts        = WorkoutLog.get_by_user(session['user_id'])
    dates, weights  = get_chart_data(workouts, exercise)
    return jsonify({'dates': dates, 'weights': weights})

#privacy policy 
@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/edit/<int:workout_id>', methods=['GET', 'POST'])
@login_required 
def edit_workout(workout_id):
    """
    GET - Show the edit form pre-filled with the existing workout data.
    POST - Validate and save the updated values.
    Security: check the workout belongs to the logged-in user before doing anything.
    """

    workout = db.session.get(WorkoutLog, workout_id)

    # Security check - must exist AND belong to this user
    if workout is None or workout.user_id != session['user_id']:
        flash('Workout not found.', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        exercise = request.form.get('exercise_name', '').strip()
        sets_str = request.form.get('sets', '').strip()
        reps_str = request. form.get('reps', '').strip()
        weight_str = request.form.get('weight_kg','').strip()
        log_date = request.form.get('date', '').strip()
        notes = request.form.get('notes', '').strip()

    # Server-side validation (same rules as log workout)
        error = None
        if not exercise or not sets_str or not reps_str or not weight_str or not log_date:
            error = 'Please fill in all required fields.'
        else:
            try:
                sets    = int(sets_str)
                reps    = int(reps_str)
                weight  = float(weight_str)
            except ValueError:
                error = 'Sets and reps must be whole numbers; weight must be a number.'
            else: 
                if sets <= 0 or reps <= 0:
                    error = 'Sets and reps must be greater than zero.'
                elif weight < 0:
                    error = 'Weight cannot be negative.'

            if error:
                flash(error, 'danger')
                return render_template('edit_workout.html',
                                        workout=workout, exercises=EXERCISES)

            # Update the existing row in the database
            workout.exercise_name  = exercise
            workout.sets            = sets
            workout.reps            = reps
            workout.weight_kg       = weight
            workout.date            = log_date
            workout.notes           = notes
            db.session.commit()

            flash(f'Workout updated: {exercise} - {sets}x{reps} at {weight}kg', 'success')
            return redirect(url_for('dashboard'))

    # GET - show form pre-filled with current values
    return render_template('edit_workout.html',
                           workout=workout, exercises=EXERCISES)

# offline fallback
@app.route('/offline')
def offline():
    """Shown by the service worker when the user is offline. """
    return render_template('offline.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("Database tables created.")
    app.run(debug=True)



