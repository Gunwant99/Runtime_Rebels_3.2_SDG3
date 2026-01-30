import os
import random
import pickle
import pandas as pd
from datetime import datetime, timedelta, date
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
from database import db, User, Patient, Prediction, Village, Intervention, Camp

app = Flask(__name__)
app.config['SECRET_KEY'] = 'govt-secret-key-secure'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'

db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id): return User.query.get(int(user_id))

# --- 1. CHILD TRAJECTORY FINGERPRINT ENGINE ---
def calculate_child_fingerprint(patient):
    """Updates Velocity, Trend, and Recovery Probability."""
    history = sorted(patient.predictions, key=lambda x: x.date)
    if len(history) < 2:
        patient.growth_velocity = "Stable"
        patient.risk_trend = "Flat"
        return

    curr, prev = history[-1], history[-2]
    
    # Velocity
    weight_diff = curr.weight - prev.weight
    if weight_diff > 0.1: patient.growth_velocity = "Improving 🟢"
    elif weight_diff < -0.1: patient.growth_velocity = "Declining 🔴"
    else: patient.growth_velocity = "Stable 🟡"

    # Risk Trend
    if curr.muac < prev.muac or patient.anemia_level in ['Moderate', 'Severe']:
        patient.risk_trend = "Rising 📈"
    else:
        patient.risk_trend = "Flat"
        
    # Recovery Probability (Rule-Based)
    prob = 50.0
    if patient.meal_attendance > 0.9: prob += 20
    if patient.growth_velocity == "Improving 🟢": prob += 15
    if patient.anemia_level == "Severe": prob -= 25
    patient.recovery_prob = max(min(prob, 99.0), 1.0)
    
    db.session.commit()

# --- 2. EARLY-WARNING PREDICTION ENGINE (30-90 DAYS) ---
def predict_village_risk(village, days_ahead=30):
    # A. Current Clinical State
    total_kids = len(village.patients)
    if total_kids == 0: return {"score": int(village.base_risk), "reason": "Baseline"}
    
    risk_sum = 0
    for p in village.patients:
        p_score = 0
        if p.predictions and 'Severe' in p.predictions[-1].risk_level: p_score = 100
        elif p.predictions and 'Moderate' in p.predictions[-1].risk_level: p_score = 50
        
        # Add Fingerprint Modifiers
        if p.risk_trend == "Rising 📈": p_score += 15
        if p.meal_attendance < 0.5: p_score += 10
        risk_sum += p_score
        
    clinical_risk = risk_sum / total_kids

    # B. Seasonal Shock Forecast
    future_date = datetime.now() + timedelta(days=days_ahead)
    shock_score = 0
    reason = "Stable Season"
    
    if future_date.month in [6, 7, 8]: shock_score = 25; reason = "Future Monsoon"
    elif future_date.month in [4, 5]: shock_score = 20; reason = "Summer Lean Season"
    
    if village.sanitation_score < 50: shock_score += 10
    
    # C. Time Decay Trend (Risk compounds over time)
    trend_factor = (days_ahead / 30) * 5 

    final_risk = clinical_risk + shock_score + trend_factor
    return {"score": int(max(min(final_risk, 99), 5)), "reason": reason}

# --- ROUTES ---
@app.route('/')
def root(): return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username')).first()
        if user:
            login_user(user)
            if user.role == 'School': return redirect(url_for('school_entry'))
            if user.role == 'Anganwadi': return redirect(url_for('anganwadi_entry'))
            return redirect(url_for('dashboard'))
        flash("Login Failed", "danger")
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    villages = Village.query.all()
    
    map_data = []
    forecasts = [] # For Tiles
    
    for v in villages:
        # Generate 30, 60, 90 day predictions
        p30 = predict_village_risk(v, 30)
        p60 = predict_village_risk(v, 60)
        p90 = predict_village_risk(v, 90)
        
        # Data for Map
        map_data.append({
            "id": v.id, "name": v.name, "lat": v.lat, "long": v.long, "pop": v.population,
            "risk_30": p30['score'], "reason_30": p30['reason'],
            "risk_60": p60['score'], "risk_90": p90['score']
        })
        
        # Data for Tile Grid
        forecasts.append({
            "id": v.id, "name": v.name, "type": v.region_type,
            "risk_now": p30['score'], "risk_30": p60['score'],
            "reason_now": p30['reason']
        })

    tasks = Intervention.query.filter_by(status='Pending').all()
    camps = Camp.query.order_by(Camp.date_scheduled.desc()).all()
    
    stats = {
        'total': Patient.query.count(),
        'critical': Patient.query.join(Prediction).filter(Prediction.risk_level.like('%Severe%')).count(),
        'high_risk_future': sum(1 for m in map_data if m['risk_90'] > 75)
    }

    return render_template('dashboard.html', stats=stats, map_data=map_data, forecasts=forecasts, tasks=tasks, camps=camps, villages=villages)

@app.route('/api/village_details/<int:v_id>')
@login_required
def village_details(v_id):
    v = Village.query.get(v_id)
    pred = predict_village_risk(v, 30)
    
    # Get Kids with Fingerprints
    critical_kids = []
    for p in v.patients:
        if 'Severe' in (p.predictions[-1].risk_level if p.predictions else '') or p.risk_trend == "Rising 📈":
            critical_kids.append({
                "name": p.name, "velocity": p.growth_velocity, 
                "trend": p.risk_trend, "recovery": int(p.recovery_prob)
            })
            
    return jsonify({
        "name": v.name, "risk_score": pred['score'],
        "explanation": [pred['reason'], "High Clinical Aggregate"],
        "critical_children": critical_kids
    })

@app.route('/schedule_camp', methods=['POST'])
@login_required
def schedule_camp():
    v = Village.query.get(request.form.get('village_id'))
    db.session.add(Camp(village_id=v.id, date_scheduled=datetime.strptime(request.form.get('date'), '%Y-%m-%d').date(), pre_camp_risk=predict_village_risk(v, 0)['score']))
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/complete_camp/<int:camp_id>')
@login_required
def complete_camp(camp_id):
    c = Camp.query.get(camp_id)
    c.status = 'Completed'; c.screened_count=100; c.post_camp_risk = c.pre_camp_risk * 0.7
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/resolve_task/<int:task_id>')
@login_required
def resolve_task(task_id):
    t = Intervention.query.get(task_id); t.status="Resolved"; db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/data_management', methods=['GET', 'POST'])
@login_required
def data_management():
    if request.method == 'POST':
        db.session.add(Village(name=request.form['name'], population=int(request.form['population']), region_type=request.form['type'], base_risk=float(request.form['risk'])))
        db.session.commit()
        return redirect(url_for('data_management'))
    return render_template('manage_data.html', villages=Village.query.all())

@app.route('/anganwadi_entry', methods=['GET', 'POST'])
@login_required
def anganwadi_entry():
    if request.method == 'POST':
        p = Patient.query.filter_by(name=request.form['name'], village_id=request.form['village_id']).first()
        if not p:
            p = Patient(name=request.form['name'], age=int(request.form['age']), sex=request.form['sex'], village_id=request.form['village_id'])
            db.session.add(p); db.session.commit()
        
        muac = float(request.form['muac'])
        risk = "Severe Acute Malnutrition (SAM)" if muac < 11.5 else "Moderate Malnutrition (MAM)" if muac < 12.5 else "Normal"
        db.session.add(Prediction(patient_id=p.id, source='Anganwadi', muac=muac, risk_level=risk, probability=90.0, height=0, weight=0))
        
        # Fingerprint Update
        p.meal_attendance = float(request.form.get('meals', 0.8))
        calculate_child_fingerprint(p)
        db.session.commit()
        
        return redirect(url_for('view_report', pred_id=p.predictions[-1].id))
    return render_template('patient_form.html', villages=Village.query.all())

@app.route('/school_entry', methods=['GET', 'POST'])
@login_required
def school_entry(): return render_template('school_dashboard.html', result=None, villages=Village.query.all())

@app.route('/selection')
@login_required
def selection_page(): return render_template('selection.html')

@app.route('/report/<int:pred_id>')
@login_required
def view_report(pred_id): 
    pred = Prediction.query.get(pred_id)
    return render_template('report.html', report=pred, p=pred.patient, history=pred.patient.predictions)

@app.route('/logout')
def logout(): logout_user(); return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)