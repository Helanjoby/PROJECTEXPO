from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, current_user, logout_user, login_required
import os

# ----------------------------------------------------------------------
# 1. APP CONFIGURATION & EXTENSION INITIALIZATION
# ----------------------------------------------------------------------
app = Flask(__name__)

# Security Configuration
app.config['SECRET_KEY'] = 'your_secret_key_should_be_complex_and_long' # CHANGE THIS IN PRODUCTION
basedir = os.path.abspath(os.path.dirname(__file__))

# Database Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'site.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app) # Password hashing tool
login_manager = LoginManager(app) # Session manager
login_manager.login_view = 'index' # The view function (route) for the login page
login_manager.login_message_category = 'info'


@login_manager.user_loader
def load_user(user_id):
    """Required function for Flask-Login to load a user from the database."""
    return User.query.get(int(user_id))

# ----------------------------------------------------------------------
# 2. DATABASE MODELS (DEFINING TABLES)
# ----------------------------------------------------------------------

# UserMixin gives your User model the necessary methods for Flask-Login
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    # Password field now stores the hash (60 characters is standard for Bcrypt)
    password = db.Column(db.String(60), nullable=False) 

    def __repr__(self):
        return f"User('{self.email}')"

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    company = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(20), nullable=False) 

    def __repr__(self):
        return f"Job('{self.title}', '{self.company}', '{self.location}')"


# ----------------------------------------------------------------------
# 3. HELPER FUNCTION TO POPULATE DATA
# ----------------------------------------------------------------------

def add_initial_jobs():
    """Adds sample job data to the database if the Job table is empty."""
    if Job.query.count() == 0:
        sample_jobs = [
            Job(title='Senior Backend Developer', company='InnovateTech', location='Bangalore', description='Build and maintain scalable APIs using Python/Flask.', type='Full-Time'),
            Job(title='Frontend React Developer', company='WebSolutions', location='Remote', description='Develop user interfaces with React and modern JavaScript.', type='Full-Time'),
            Job(title='Data Analyst Internship', company='DataGenius', location='Hyderabad', description='Analyze large datasets and present findings to the team.', type='Internship'),
            Job(title='Marketing Specialist', company='GrowthCo', location='Delhi', description='Manage social media campaigns and content strategy.', type='Full-Time'),
            Job(title='Junior Python Engineer', company='TechStart', location='Bangalore', description='Entry-level role in web application development.', type='Full-Time'),
        ]
        for job in sample_jobs:
            db.session.add(job)
        db.session.commit()
        print("--- 5 Sample Job Listings Added to Database ---")


# ----------------------------------------------------------------------
# 4. ROUTES AND LOGIC
# ----------------------------------------------------------------------

# ----------------------------------
# AUTHENTICATION ROUTES
# ----------------------------------

# Login Page (Index) - Accessible when logged out
@app.route('/')
@app.route('/index.html')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    return render_template('index.html')


# Sign Up Page
@app.route('/signup.html')
def signup_page():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    return render_template('signup.html')


# Handle Sign Up FORM SUBMISSION (Now hashes the password)
@app.route('/signup', methods=['POST'])
def handle_signup():
    full_name = request.form.get('full_name')
    email = request.form.get('email_address')
    password = request.form.get('password') 
    
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        # We can't use 'flash' messages yet without template support, so we redirect.
        print(f"ERROR: Email {email} already registered!")
        return redirect(url_for('signup_page')) 
    
    # HASH THE PASSWORD before storing it in the database
    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
    
    new_user = User(full_name=full_name, email=email, password=hashed_password) 
    db.session.add(new_user)
    db.session.commit()
    
    print(f"SUCCESS: New User Registered: {email}")
    return redirect(url_for('index')) 


# Handle Login FORM SUBMISSION (Now verifies the password)
@app.route('/login', methods=['POST'])
def handle_login():
    email = request.form.get('email')
    password = request.form.get('password')
    
    user = User.query.filter_by(email=email).first()
    
    # Check if user exists AND if the provided password matches the stored hash
    if user and bcrypt.check_password_hash(user.password, password):
        login_user(user)
        print(f"SUCCESS: User {email} logged in.")
        return redirect(url_for('home'))
    else:
        # Redirect back to login on failure (with an error message in a real app)
        print(f"ERROR: Invalid login attempt for {email}.")
        return redirect(url_for('index'))


# Logout Route
@app.route('/logout')
def logout():
    logout_user()
    print("User logged out.")
    return redirect(url_for('index'))


# ----------------------------------
# MAIN APP ROUTES (NOW PROTECTED)
# ----------------------------------

# @login_required forces a user to log in before accessing this page
@app.route('/home.html') 
@login_required 
def home():
    # You can now access current_user.full_name, current_user.email, etc.
    return render_template('home.html') 

@app.route('/search', methods=['GET'])
@login_required 
def search_jobs():
    category = request.args.get('category')
    location = request.args.get('location')
    
    # ... (rest of search logic remains the same) ...
    query = Job.query
    if location and location != 'All':
        query = query.filter_by(location=location)
    
    if category and category != 'All':
        if category == 'Software Development' or category == 'Web Development':
            query = query.filter(Job.title.ilike('%developer%') | Job.title.ilike('%engineer%'))
        elif category == 'Data Science':
            query = query.filter(Job.title.ilike('%data%') | Job.title.ilike('%analyst%'))
        elif category == 'Marketing':
            query = query.filter(Job.title.ilike('%marketing%') | Job.title.ilike('%specialist%'))

    search_results = query.all()
    
    return render_template('jobs.html', 
                           jobs=search_results, 
                           job_type="Search Results", 
                           query_info=f"Filtered by {category} in {location}")


@app.route('/jobs.html')
@login_required 
def jobs():
    job_listings = Job.query.filter(Job.type != 'Internship').all()
    return render_template('jobs.html', jobs=job_listings, job_type="Jobs")

@app.route('/internships.html')
@login_required 
def internships():
    internship_listings = Job.query.filter_by(type='Internship').all()
    return render_template('internships.html', jobs=internship_listings, job_type="Internships")

@app.route('/profile.html')
@login_required 
def profile():
    # You can pass the current user object to the template:
    return render_template('profile.html', user=current_user)


# ----------------------------------------------------------------------
# 5. RUN SERVER AND INITIALIZE DB
# ----------------------------------------------------------------------

if __name__ == '__main__':
    with app.app_context():
        # WARNING: If you run this after users have registered, you must delete 
        # the old 'site.db' file first because the 'password' column size changed 
        # and you need to re-create the tables!
        db.create_all() 
        add_initial_jobs() 
    
    app.run(debug=True)