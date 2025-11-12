from database import db
from datetime import datetime

# ---------- User Table ----------
class User(db.Model):
    __tablename__ = 'users_info'

    user_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email_id = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    created_on = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<User {self.full_name}>"

# ---------- Doctor Table ----------
class Doctor(db.Model):
    __tablename__ = 'doctors_data'

    doctor_id = db.Column(db.Integer, primary_key=True)
    doctor_name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(100))  # can be updated later, so nullable=True
    user_id = db.Column(db.Integer, db.ForeignKey('users_info.user_id'))  # linking to main user table
    joined_on = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Doctor {self.doctor_name}>"

