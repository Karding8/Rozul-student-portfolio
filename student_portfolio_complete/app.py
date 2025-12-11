import os
from io import BytesIO
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, request, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
 
# -----------------------
# App Configuration
# -----------------------
 
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///portfolio.db'
app.config['SECRET_KEY'] = 'replace_with_your_secret_key'
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024 # 2 MB max upload
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
 
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
 
# Initialize extensions
db = SQLAlchemy(app)

# Hardcode the ID of the main user (must be the ID of the user you created previously)
MAIN_USER_ID = 1
 
# -----------------------
# Database Models
# -----------------------
 
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), nullable=False, unique=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    course = db.Column(db.String(100))
    bio = db.Column(db.Text)
    is_admin = db.Column(db.Boolean, default=False)

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    image_file = db.Column(db.String(255))
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    
# Helper for uploads
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
 
# Helper to get the single user for the portfolio
def get_main_user():
    # This retrieves the hardcoded user for portfolio management
    return User.query.get(MAIN_USER_ID)
 
# -----------------------
# Routes
# -----------------------
 
@app.route('/')
def home():
    return render_template('home.html')
 
@app.route('/dashboard')
def dashboard():
    # Connects the 'Dashboard' button
    user = get_main_user()
    projects = Project.query.filter_by(user_id=user.id).all()
    # Passing user as 'current_user' for template compatibility
    return render_template('dashboard.html', projects=projects, current_user=user) 
 
@app.route('/profile', methods=['GET','POST'])
def profile():
    # Connects the 'Profile' button
    user = get_main_user()
    if request.method == 'POST':
        user.username = request.form['username']
        user.course = request.form['course']
        user.bio = request.form['bio']
        db.session.commit()
        flash('Profile updated.', 'success')
        return redirect(url_for('profile'))
    return render_template('profile.html', current_user=user)
    
@app.route('/projects', methods=['GET','POST'])
def projects():
    # Connects the 'Projects' button
    user = get_main_user()
    if request.method == 'POST':
        title = request.form['title']
        desc = request.form['description']
        file = request.files['image']
        filename = None
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        project = Project(title=title, description=desc, image_file=filename, user_id=user.id)
        db.session.add(project)
        db.session.commit()
        flash('Project added.', 'success')
        return redirect(url_for('projects'))
    projects = Project.query.filter_by(user_id=user.id).all()
    return render_template('projects.html', projects=projects)
 
@app.route('/projects/edit/<int:id>', methods=['GET','POST'])
def edit_project(id):
    user = get_main_user()
    project = Project.query.get_or_404(id)
    if project.user_id != user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('projects'))
    if request.method == 'POST':
        project.title = request.form['title']
        project.description = request.form['description']
        db.session.commit()
        flash('Project updated.', 'success')
        return redirect(url_for('projects'))
    return render_template('edit_project.html', project=project)
    
@app.route('/projects/delete/<int:id>')
def delete_project(id):
    user = get_main_user()
    project = Project.query.get_or_404(id)
    if project.user_id != user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('projects'))
    db.session.delete(project)
    db.session.commit()
    flash('Project deleted.', 'info')
    return redirect(url_for('projects'))
@app.route('/contact')
def contact():
    # Renders the contact.html page
    return render_template('contact.html')
@app.route('/admin')
def admin_dashboard():
    # Connects the 'Admin' button
    users = User.query.all()
    projects = Project.query.all()
    return render_template('admin_dashboard.html', users=users, projects=projects)
 
@app.route('/portfolio/<username>')
def public_portfolio(username):
    user = User.query.filter_by(username=username).first()
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('home'))
    projects = Project.query.filter_by(user_id=user.id).all()
    return render_template('public_portfolio.html', user=user, projects=projects)
 
@app.route('/download_portfolio/<username>')
def download_portfolio(username):
    user = User.query.filter_by(username=username).first()
    projects = Project.query.filter_by(user_id=user.id).all()
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []
    elements.append(Paragraph(f"{user.username}'s Portfolio", styles['Title']))
    elements.append(Spacer(1,12))
    for p in projects:
        elements.append(Paragraph(f"<b>{p.title}</b>", styles['Heading3']))
        elements.append(Paragraph(p.description or '', styles['Normal']))
        elements.append(Spacer(1,12))
    doc.build(elements)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True,
download_name=f"{user.username}_portfolio.pdf")
 
if __name__ == '__main__':
    
    # === TEMPORARY DATABASE SETUP BLOCK: RUNS ON STARTUP TO FIX MISSING TABLES ===
    with app.app_context():
        # 1. DELETE the old database file for a clean start
        if os.path.exists('portfolio.db'):
            os.remove('portfolio.db')
            print("Existing database deleted for clean start.")
            
        # 2. CREATE the User and Project tables
        db.create_all()
        print("Database tables created.")
        
        # 3. ADD the single user required for the portfolio site
        if User.query.get(1) is None:
            default_user = User(
                id=1,
                username='ByronPortfolio',
                email='portfolio@user.com',
                password='REMOVED', 
                is_admin=True,
                course='IT2208',
                bio='This is the main portfolio user profile.'
            )
            db.session.add(default_user)
            db.session.commit()
            print("Default portfolio user (ID 1) created.")
        else:
            print("Default user already exists.")
            
    print("Database setup complete. Starting application...")
    # === END TEMPORARY DATABASE SETUP BLOCK ===
    
    app.run(debug=True)