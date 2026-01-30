from app import app, db, User, Village
from flask_bcrypt import Bcrypt

# Initialize Bcrypt to create secure passwords
bcrypt = Bcrypt(app)

with app.app_context():
    print("⚠️   DELETING OLD DATABASE (Resetting System)...")
    db.drop_all()  # Removes old tables without 'trajectory' column
    
    print("🛠️   CREATING NEW DATABASE (With Trajectory & Shock Engines)...")
    db.create_all()  # Creates fresh tables with all new columns
    
    print("👤   CREATING DEFAULT USERS...")
    # Create Admin
    admin_pw = bcrypt.generate_password_hash('admin').decode('utf-8')
    db.session.add(User(username='admin', password=admin_pw, role='Admin'))
    
    # Create Staff
    db.session.add(User(username='school', password=admin_pw, role='School'))
    db.session.add(User(username='anganwadi', password=admin_pw, role='Anganwadi'))

    print("🏠   CREATING VILLAGES...")
    # Create Villages with Shock Tags
    v1 = Village(name="Rampur", population=1200, region_type="Rural", base_risk=65.0, shock_tags="Monsoon")
    v2 = Village(name="Sonpur", population=850, region_type="Tribal", base_risk=85.0, shock_tags="Drought")
    v3 = Village(name="Digha", population=2000, region_type="Urban", base_risk=20.0, shock_tags="None")
    db.session.add_all([v1, v2, v3])
    
    db.session.commit()
    print("✅   SYSTEM READY! You can now run 'python app.py'")