# from database import db
# from datetime import datetime

# # ---------- User Table ----------
# class User(db.Model):
#     __tablename__ = 'users_info'

#     user_id = db.Column(db.Integer, primary_key=True)
#     full_name = db.Column(db.String(100), nullable=False)
#     email_id = db.Column(db.String(120), unique=True, nullable=False)
#     password = db.Column(db.String(100), nullable=False)
#     role = db.Column(db.String(20), nullable=False)
#     created_on = db.Column(db.DateTime, default=datetime.utcnow)

#     def __repr__(self):
#         return f"<User {self.full_name}>"

# # ---------- Doctor Table ----------
# class Doctor(db.Model):
#     __tablename__ = 'doctors_data'

#     doctor_id = db.Column(db.Integer, primary_key=True)
#     doctor_name = db.Column(db.String(100), nullable=False)
#     specialization = db.Column(db.String(100))  # can be updated later, so nullable=True
#     user_id = db.Column(db.Integer, db.ForeignKey('users_info.user_id'))  # linking to main user table
#     joined_on = db.Column(db.DateTime, default=datetime.utcnow)

#     def __repr__(self):
#         return f"<Doctor {self.doctor_name}>"

from database import db
from datetime import datetime

class User(db.Model):
    __tablename__ = 'users_info'

    user_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100))
    email_id = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    role = db.Column(db.String(20))
    created_on = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)


    def __repr__(self):
        return f"<User {self.full_name}>"


class Doctor(db.Model):
    __tablename__ = 'doctors_data'

    doctor_id = db.Column(db.Integer, primary_key=True)
    doctor_name = db.Column(db.String(100))
    specialization = db.Column(db.String(100))
    user_id = db.Column(db.Integer, db.ForeignKey('users_info.user_id'))
    joined_on = db.Column(db.DateTime, default=datetime.utcnow)
    

    # ⭐ ADD THIS RELATIONSHIP (this fixes your error)
    user = db.relationship("User", backref="doctor_profile", lazy=True)

    def __repr__(self):
        return f"<Doctor {self.doctor_name}>"

class Appointment(db.Model):
    __tablename__ = 'appointments_data'

    appointment_id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors_data.doctor_id'))
    patient_id = db.Column(db.Integer, db.ForeignKey('users_info.user_id'))
    date = db.Column(db.String(20))       # keep simple for MAD-1
    time = db.Column(db.String(20))
    status = db.Column(db.String(20), default="booked")
    created_on = db.Column(db.DateTime, default=datetime.utcnow)
    diagnosis = db.Column(db.Text)
    prescription = db.Column(db.Text)
    treatment_notes = db.Column(db.Text)


    # relationships
    doctor = db.relationship("Doctor", backref="appointments", lazy=True)
    patient = db.relationship("User", backref="patient_appointments", lazy=True)

    def __repr__(self):
        return f"<Appointment {self.appointment_id}>"


class Treatment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    
    # Link to the appointment
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments_data.appointment_id'), nullable=False)
    
    # Link to doctor and patient (optional but useful for quick access)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors_data.doctor_id'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('users_info.user_id'), nullable=False)
    
    # Actual treatment details
    diagnosis = db.Column(db.Text, nullable=False)
    prescription = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text)
    
    date_given = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Treatment {self.id} for Appointment {self.appointment_id}>"

class DoctorAvailability(db.Model):
    __tablename__ = "doctor_availability"

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors_data.doctor_id'), nullable=False)
    date = db.Column(db.String(20), nullable=False)
    time_slot = db.Column(db.String(20), nullable=False)

    doctor = db.relationship("Doctor", backref="availability_slots")


