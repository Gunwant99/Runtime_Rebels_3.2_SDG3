from app import app, db, User, Village, Patient, Prediction, Intervention, Camp
from flask_bcrypt import Bcrypt
import random
from datetime import datetime, timedelta

bcrypt = Bcrypt(app)

def seed_database():
    with app.app_context():
        db.drop_all(); db.create_all()

        pw = bcrypt.generate_password_hash('admin').decode('utf-8')
        db.session.add(User(username='admin', password=pw, role='Admin'))

        # Villages with Context
        v1 = Village(name="Rampur (Tribal)", population=1500, region_type="Tribal", lat=21.3967, long=79.3260, base_risk=60.0, sanitation_score=40.0, shock_tags="Water Scarcity")
        v2 = Village(name="Hingna (Urban)", population=2200, region_type="Urban", lat=21.0822, long=78.9669, base_risk=20.0, sanitation_score=85.0, shock_tags="Migration")
        v3 = Village(name="Saoner (Rural)", population=1800, region_type="Rural", lat=21.3888, long=78.9056, base_risk=40.0, sanitation_score=60.0, shock_tags="Monsoon")
        db.session.add_all([v1, v2, v3]); db.session.commit()

        # Children with Fingerprints
        for i in range(80):
            v = random.choice([v1, v2, v3])
            p = Patient(name=f"Child_{100+i}", age=random.randint(6, 60), sex='Male', village_id=v.id)
            
            # Scenario A: High Future Risk (Declining)
            if i % 4 == 0:
                p.growth_velocity="Declining 🔴"; p.risk_trend="Rising 📈"; p.recovery_prob=25.0
                p.anemia_level="Severe"; p.meal_attendance=0.4
                weights = [10.5, 10.3, 10.0]
            # Scenario B: Recovering
            elif i % 4 == 1:
                p.growth_velocity="Improving 🟢"; p.risk_trend="Falling 📉"; p.recovery_prob=85.0
                p.anemia_level="Mild"; p.meal_attendance=0.9
                weights = [9.0, 9.5, 9.8]
            else:
                p.growth_velocity="Stable 🟡"; p.risk_trend="Flat"; p.recovery_prob=60.0
                p.anemia_level="Normal"; p.meal_attendance=0.8
                weights = [12.0, 12.1, 12.2]

            db.session.add(p); db.session.commit()

            # History
            for j in range(3):
                db.session.add(Prediction(
                    patient_id=p.id, source="Seed", height=85.0, weight=weights[j], muac=12.0,
                    risk_level="Moderate" if weights[j]<10.5 else "Normal",
                    date=datetime.now() - timedelta(days=(2-j)*30)
                ))
        db.session.commit()
        print("✅ Data Seeded with Fingerprints & Trends!")

if __name__ == "__main__":
    seed_database()