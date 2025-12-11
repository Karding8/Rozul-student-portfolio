import os
from app import app, db, User

# Ensure this script is in the same directory as app.py

with app.app_context():
    # 1. Delete old database file for a clean start
    if os.path.exists('portfolio.db'):
        os.remove('portfolio.db')
        print("Existing database deleted for clean start.")
        
    # 2. Create all missing tables (User, Project)
    db.create_all()
    print("Database tables created.")
    
    # 3. Ensure the main user (ID 1) exists for the portfolio app to function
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

print("Database setup complete. You can now run 'python app.py'")