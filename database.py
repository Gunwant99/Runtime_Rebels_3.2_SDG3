from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), default='Admin')

class Village(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    population = db.Column(db.Integer, default=100)
    region_type = db.Column(db.String(50), default='Rural') 
    base_risk = db.Column(db.Float, default=10.0) 
    
    # Contextual Factors for Early Warning
    shock_tags = db.Column(db.String(200), default='') 
    sanitation_score = db.Column(db.Float, default=70.0) # 0-100
    clean_water_access = db.Column(db.Boolean, default=True)

    # Geospatial
    lat = db.Column(db.Float, default=21.1458) 
    long = db.Column(db.Float, default=79.0882)
    
    patients = db.relationship('Patient', backref='village', lazy=True)
    interventions = db.relationship('Intervention', backref='village', lazy=True)
    camps = db.relationship('Camp', backref='village', lazy=True)

class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    sex = db.Column(db.String(10), nullable=False)
    village_id = db.Column(db.Integer, db.ForeignKey('village.id'), nullable=False)
    predictions = db.relationship('Prediction', backref='patient', lazy=True)
    
    # --- CHILD FINGERPRINT METRICS ---
    growth_velocity = db.Column(db.String(50), default='Stable') # Improving, Stable, Declining
    risk_trend = db.Column(db.String(50), default='Flat') # Rising, Falling
    recovery_prob = db.Column(db.Float, default=50.0) # 0-100%
    
    # Health Indicators
    anemia_level = db.Column(db.String(20), default='Normal') 
    meal_attendance = db.Column(db.Float, default=0.8) 
    immunization_status = db.Column(db.String(20), default='Complete')

class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    source = db.Column(db.String(50)) 
    height = db.Column(db.Float)
    weight = db.Column(db.Float)
    muac = db.Column(db.Float)
    risk_level = db.Column(db.String(50)) 
    probability = db.Column(db.Float)
    notes = db.Column(db.Text)

class Intervention(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    village_id = db.Column(db.Integer, db.ForeignKey('village.id'))
    title = db.Column(db.String(200))
    status = db.Column(db.String(50), default='Pending')
    priority = db.Column(db.String(50), default='Medium')
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

class Camp(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    village_id = db.Column(db.Integer, db.ForeignKey('village.id'))
    date_scheduled = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(50), default='Scheduled')
    screened_count = db.Column(db.Integer, default=0)
    sam_identified = db.Column(db.Integer, default=0)
    pre_camp_risk = db.Column(db.Float, default=0.0)
    post_camp_risk = db.Column(db.Float, default=0.0)