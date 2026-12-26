from flask import Flask, render_template, request, redirect, url_for, flash
from flask import session
from models import User, Doctor, Appointment,Treatment,DoctorAvailability
from database import db
from datetime import datetime

#setting up the name and configurations
app = Flask(__name__)
app.secret_key='the_secret_key'
app.config['SQLALCHEMY_DATABASE_URI']='sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# initializing the db instance with flask app
db.init_app(app)

@app.route('/')
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email_id = request.form.get('email_id')
        password = request.form.get('password')

        user = User.query.filter_by(email_id=email_id, password=password).first()

        #  BLACKLIST CHECK 
        if user and not user.is_active:
            return render_template('login.html', error="Your account is blacklisted.")

        if user:
            session['user_id'] = user.user_id
            session['role'] = user.role

            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'doctor':
                return redirect(url_for('doctor_dashboard'))
            else:
                return redirect(url_for('patient_dashboard'))
        else:
            return render_template('login.html', error="Invalid email or password!")

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    # same route handles both showing the form and saving the data
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email_id = request.form.get('email')
        password = request.form.get('password')
        role = 'patient'

        existing_user = User.query.filter_by(email_id=email_id).first()
        if existing_user:
            return render_template('registration.html', error="Email already registered!")

        #user entry first
        new_user = User(full_name=full_name, email_id=email_id, password=password, role=role)
        db.session.add(new_user)
        db.session.commit()    

        return redirect(url_for('login'))

    # GET request
    return render_template('registration.html')

# ROUTES FOR PATIENT

@app.route('/dashboard/patient')
def patient_dashboard():
    if "user_id" not in session or session.get("role") != "patient":
        return redirect(url_for("login"))

    patient = User.query.get(session["user_id"])

    # Upcoming appointments
    upcoming = Appointment.query.filter(
        Appointment.patient_id == patient.user_id,
        Appointment.status == "Booked"
    ).all()

    # Past appointments (the missing part)
    past = Appointment.query.filter(
        Appointment.patient_id == patient.user_id,
        Appointment.status == "Completed"
    ).all()

    return render_template(
        'patient_dashboard.html',
        patient=patient,
        upcoming=upcoming,
        past=past
    )


#Patient's booking appointments
@app.route('/book_appointment/<int:doctor_id>', methods=['GET', 'POST'])
def book_appointment(doctor_id):
    # Only patients can book appointments
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)

    # Fetch all available slots for this doctor
    slots = DoctorAvailability.query.filter_by(
        doctor_id=doctor_id
    ).order_by(
        DoctorAvailability.date,
        DoctorAvailability.time_slot
    ).all()

    if request.method == 'POST':
        slot_id = request.form.get('slot_id')

        # Validate the selected slot
        selected_slot = DoctorAvailability.query.filter_by(
            id=slot_id,
            doctor_id=doctor_id
        ).first()

        if not selected_slot:
            flash("The selected slot is no longer available.", "danger")
            return redirect(url_for('book_appointment', doctor_id=doctor_id))

        # Convert date string to a proper date object
        date_obj = datetime.strptime(selected_slot.date, "%Y-%m-%d").date()

        # Create the appointment
        new_appt = Appointment(
            doctor_id=doctor_id,
            patient_id=session['user_id'],
            date=date_obj,
            time=selected_slot.time_slot,
            status="Booked"
        )

        db.session.add(new_appt)

        # Remove the availability slot (ensures it can't be booked again)
        db.session.delete(selected_slot)

        db.session.commit()

        flash("Appointment booked successfully.", "success")
        return redirect(url_for('patient_dashboard'))

    return render_template(
        'book_appointment.html',
        doctor=doctor,
        slots=slots
    )


# patient cancel appointment    

@app.route('/patient/cancel/<int:appt_id>')
def cancel_appointment(appt_id):
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))

    appt = Appointment.query.get_or_404(appt_id)

    # ensure patient owns this appointment
    if appt.patient_id != session['user_id']:
        return redirect(url_for('patient_dashboard'))

    # only booked appointments can be cancelled
    if appt.status != "Booked":
        flash("Only booked appointments can be cancelled.", "danger")
        return redirect(url_for('patient_dashboard'))

    # update status and let others book the slot
    appt.status = "Cancelled"
    reopen_slot(appt)
    db.session.commit()

    return redirect(url_for('patient_dashboard'))

# put an appointment's slot back in the doctor's availability
def reopen_slot(appt):
    if appt.date < datetime.now().date():
        return

    date_str = appt.date.strftime("%Y-%m-%d")
    existing = DoctorAvailability.query.filter_by(
        doctor_id=appt.doctor_id,
        date=date_str,
        time_slot=appt.time
    ).first()

    if not existing:
        db.session.add(DoctorAvailability(
            doctor_id=appt.doctor_id,
            date=date_str,
            time_slot=appt.time
        ))


# reschedule appointments

@app.route('/patient/reschedule/<int:appt_id>', methods=['GET', 'POST'])
def reschedule_appointment(appt_id):
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))

    appt = Appointment.query.get_or_404(appt_id)

    # Ensure patient owns the appointment
    if appt.patient_id != session['user_id']:
        return redirect(url_for('patient_dashboard'))

    # Only booked appointments can be moved
    if appt.status != "Booked":
        flash("Only booked appointments can be rescheduled.", "danger")
        return redirect(url_for('patient_dashboard'))

    # Open slots of the same doctor
    slots = DoctorAvailability.query.filter_by(
        doctor_id=appt.doctor_id
    ).order_by(
        DoctorAvailability.date,
        DoctorAvailability.time_slot
    ).all()

    if request.method == 'POST':
        selected_slot = DoctorAvailability.query.filter_by(
            id=request.form.get('slot_id'),
            doctor_id=appt.doctor_id
        ).first()

        if not selected_slot:
            flash("The selected slot is no longer available.", "danger")
            return redirect(url_for('reschedule_appointment', appt_id=appt_id))

        # give the old slot back, then take the new one
        reopen_slot(appt)
        appt.date = datetime.strptime(selected_slot.date, "%Y-%m-%d").date()
        appt.time = selected_slot.time_slot
        db.session.delete(selected_slot)
        db.session.commit()

        flash("Appointment rescheduled successfully.", "success")
        return redirect(url_for('patient_dashboard'))

    return render_template(
        "reschedule_appointment.html",
        appt=appt,
        slots=slots
    )

@app.route("/patient/<int:patient_id>/history")
def patient_history(patient_id):

    # Allow admin, doctor, and patient
    if 'user_id' not in session:
        return redirect(url_for('login'))

    role = session.get('role')

    # patient can view only their own history
    if role == "patient" and session['user_id'] != patient_id:
        return "Unauthorized", 403

    # admin and doctors have access always
    # so no extra restriction needed

    patient = User.query.get(patient_id)
    history = Appointment.query.filter_by(patient_id=patient_id).order_by(Appointment.date.desc()).all()

    return render_template("patient_history.html", patient=patient, history=history)


# Patient Profile
@app.route('/patient/profile', methods=['GET', 'POST'])
def patient_profile():

    if 'user_id' not in session or session.get('role') != 'patient':
        flash("Please log in as a patient to access your profile.", "warning")
        return redirect(url_for('login'))

    user = User.query.get(session['user_id'])

    if request.method == 'POST':
        
        user.full_name = request.form['full_name']
        user.email_id = request.form['email_id']

        # If password field is not empty, update it
        new_password = request.form['password'].strip()
        if new_password:
            user.password = new_password

        # Save changes
        try:
            db.session.commit()
            flash("Profile updated successfully.", "success")
        except:
            db.session.rollback()
            flash("Error occurred while updating profile.", "danger")

        return redirect(url_for('patient_profile'))

    return render_template('patient_profile.html', user=user)


#Patient viewing all the doctors

@app.route('/patient/doctors')
def patient_doctors():
    # Access control
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))

    # Get search query
    search = request.args.get('search', '').strip()

    # Base query
    query = Doctor.query

    # Apply search if not empty
    if search:
        query = query.filter(
            (Doctor.doctor_name.ilike(f"%{search}%")) |
            (Doctor.specialization.ilike(f"%{search}%"))
        )

    doctors = query.all()

    return render_template('patient_doctors.html', doctors=doctors, search=search)




# ROUTES FOR DOCTORS -----------------------
 
@app.route('/dashboard/doctor')
def doctor_dashboard():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()

    return render_template('doctor_dashboard.html', doctor=doctor)


@app.route("/doctor/availability", methods=["GET", "POST"])
def doctor_availability():
    # Ensure logged-in user is a doctor
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    # Get the actual doctor object using user_id
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()

    if not doctor:
        return "Doctor profile not found", 404

    if request.method == "POST":
        date = request.form["date"]
        time_slot = request.form["time_slot"]

        new_slot = DoctorAvailability(
            doctor_id=doctor.doctor_id,  # REAL doctor_id
            date=date,
            time_slot=time_slot
        )

        db.session.add(new_slot)
        db.session.commit()

        return redirect(url_for("doctor_availability"))

    # Fetch availability for the correct doctor
    slots = DoctorAvailability.query.filter_by(doctor_id=doctor.doctor_id).all()

    return render_template("doctor_availability.html", slots=slots)



@app.route('/doctor/mark_done/<int:id>')
def mark_done(id):
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    appt = Appointment.query.get(id)
    appt.status = "done"
    db.session.commit()

    return redirect(url_for('doctor_appointments'))


@app.route('/doctor/update_specialization', methods=['GET', 'POST'])
def update_specialization():
    # only logged in doctors can update their specialization
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()

    if request.method == 'POST':
        # getting new specialization from the form
        new_specialization = request.form.get('specialization')
        doctor.specialization = new_specialization
        db.session.commit()
        return redirect(url_for('doctor_dashboard'))

    return render_template('update_specialization.html', doctor=doctor)

#doctor can view all the appointments
@app.route('/doctor/appointments')
def doctor_appointments():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    appointments = Appointment.query.filter_by(doctor_id=doctor.doctor_id).all()

    return render_template('doctor_appointments.html', appointments=appointments)



@app.route("/add_treatment/<int:appointment_id>", methods=["GET", "POST"])
def add_treatment(appointment_id):
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    appointment = Appointment.query.get_or_404(appointment_id)

    # Ensure doctor owns the appointment
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    if appointment.doctor_id != doctor.doctor_id:
        return "Unauthorized", 403

    if request.method == "POST":
        diagnosis = request.form.get("diagnosis")
        prescription = request.form.get("prescription")
        notes = request.form.get("notes")

        new_treat = Treatment(
            appointment_id=appointment_id,
            doctor_id=appointment.doctor_id,         
            patient_id=appointment.patient_id,       
            diagnosis=diagnosis,                    
            prescription=prescription,               
            notes=notes
        )

        db.session.add(new_treat)

        # Mark appointment completed
        appointment.status = "Completed"

        db.session.commit()

        return redirect(url_for("doctor_dashboard"))

    return render_template("add_treatment.html", appointment=appointment)



@app.route("/doctor/patient_history/<int:patient_id>")
def patient_history_doctor(patient_id):
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    # fetching patient info
    patient = User.query.get_or_404(patient_id)

    # fetching all appointments + treatments
    history = Treatment.query.filter_by(patient_id=patient_id).order_by(Treatment.date_given.desc()).all()

    return render_template("doctor_patient_history.html",
                           patient=patient,
                           history=history)

@app.route('/departments')
def departments():
    return render_template('departments.html')

@app.route('/departments/<dept>')
def department_details(dept):

    departments = {
        "cardiology": {
            "name": "Cardiology",
            "desc": "Diagnosis and treatment of heart conditions."
        },
        "oncology": {
            "name": "Oncology",
            "desc": "Diagnosis and treatment of cancer."
        },
        "orthopedics": {
            "name": "Orthopedics",
            "desc": "Treatment of bones, joints, and muscles."
        },
        "neurology": {
            "name": "Neurology",
            "desc": "Diagnosis and treatment of brain, nerve, and spinal disorders."
        }
    }

    if dept not in departments:
        return "Invalid department", 404

    return render_template(
        "department_details.html",
        department=departments[dept]
    )

@app.route("/doctor/cancel/<int:appointment_id>")
def cancel_appointment_doctor(appointment_id):
    if "user_id" not in session or session.get("role") != "doctor":
        return redirect(url_for("login"))

    appt = Appointment.query.get_or_404(appointment_id)

    # Ensure doctor owns the appointment
    doctor = Doctor.query.filter_by(user_id=session["user_id"]).first()
    if appt.doctor_id != doctor.doctor_id:
        flash("Unauthorized action!", "danger")
        return redirect(url_for("doctor_dashboard"))

    appt.status = "Cancelled"
    db.session.commit()

    flash("Appointment cancelled successfully!", "success")
    return redirect(url_for("doctor_dashboard"))





# ---------------------- ADMIN ROUTES ----------------------

# ADMIN DASHBOARD
@app.route('/dashboard/admin')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    doctors = Doctor.query.all()
    patients = User.query.filter_by(role='patient').all()
    appointments = Appointment.query.order_by(Appointment.date).all()

    return render_template(
        'admin_dashboard.html',
        doctors=doctors,
        patients=patients,
        appointments=appointments
    )


# VIEW ALL DOCTORS
@app.route('/admin/doctors')
def admin_doctors():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    q = request.args.get('q', '')

    if q:
        doctors = Doctor.query.filter(
            (Doctor.doctor_name.ilike(f"%{q}%")) |
            (Doctor.specialization.ilike(f"%{q}%"))
        ).all()
    else:
        doctors = Doctor.query.all()

    return render_template("admin_doctors.html", doctors=doctors, q=q)



# ADD DOCTOR
@app.route('/admin/add_doctor', methods=['GET', 'POST'])
def add_doctor():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email_id = request.form.get('email_id')
        password = request.form.get('password')
        specialization = request.form.get('specialization')

        # Create user entry
        new_user = User(
            full_name=full_name,
            email_id=email_id,
            password=password,
            role="doctor"
        )
        db.session.add(new_user)
        db.session.commit()

        # Create doctor profile
        new_doc = Doctor(
            doctor_name=full_name,
            specialization=specialization,
            user_id=new_user.user_id
        )
        db.session.add(new_doc)
        db.session.commit()

        return redirect(url_for('admin_doctors'))

    return render_template('admin_add_doctor.html')

#DELETE DOCTOR
@app.route('/admin/delete_doctor/<int:doctor_id>')
def delete_doctor(doctor_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)
    user = doctor.user   

    # appointments and treatments are patient records, so keep them
    has_records = (
        Appointment.query.filter_by(doctor_id=doctor_id).first() or
        Treatment.query.filter_by(doctor_id=doctor_id).first()
    )
    if has_records:
        flash("This doctor has appointment records and can't be deleted. Blacklist the doctor instead.", "danger")
        return redirect(url_for('admin_dashboard'))

    # delete the doctor's open slots
    DoctorAvailability.query.filter_by(doctor_id=doctor_id).delete()

    # delete doctor profile
    db.session.delete(doctor)

    # delete the linked user account too
    db.session.delete(user)

    db.session.commit()

    return redirect(url_for('admin_dashboard'))    

#DELETE PATIENTS
@app.route('/admin/delete_patient/<int:user_id>')
def delete_patient(user_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    user = User.query.get_or_404(user_id)

    # safety check: only delete real patients
    if user.role != 'patient':
        return "Invalid action", 400

    # delete all appointments linked to this patient
    Appointment.query.filter_by(patient_id=user.user_id).delete()

    # delete user account
    db.session.delete(user)
    db.session.commit()

    return redirect(url_for('admin_dashboard'))
 

# VIEW ALL PATIENTS
@app.route('/admin/patients')
def admin_patients():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    q = request.args.get('q', '').strip()

    # No search - show all
    if not q:
        patients = User.query.filter_by(role='patient').all()
        return render_template('admin_patients.html', patients=patients, q=q)

    # Case 1: Pure numeric search - ID only
    if q.isdigit():
        patients = User.query.filter_by(
            user_id=int(q),
            role='patient'
        ).all()
        return render_template('admin_patients.html', patients=patients, q=q)

    # Case 2: NON-numeric search - name + email search
    patients = User.query.filter(
        (User.role == 'patient') &
        (
            User.full_name.ilike(f"%{q}%") |
            User.email_id.ilike(f"%{q}%")
        )
    ).all()

    return render_template('admin_patients.html', patients=patients, q=q)



@app.route('/admin/edit_doctor/<int:doctor_id>', methods=['GET', 'POST'])
def edit_doctor(doctor_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)
    user = doctor.user   # linked user (email + name)

    if request.method == 'POST':
        # update user info
        user.full_name = request.form.get('full_name')
        user.email_id = request.form.get('email_id')

        # update doctor info
        doctor.doctor_name = request.form.get('full_name')
        doctor.specialization = request.form.get('specialization')

        db.session.commit()
        return redirect(url_for('admin_doctors'))

    return render_template('admin_edit_doctor.html', doctor=doctor, user=user)


@app.route('/admin/appointments')
def admin_appointments():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    upcoming = Appointment.query.filter(Appointment.date >= db.func.current_date()).all()
    past = Appointment.query.filter(Appointment.date < db.func.current_date()).all()

    return render_template(
        'admin_appointments.html',
        upcoming=upcoming,
        past=past
    )
@app.route('/admin/blacklist_doctor/<int:doctor_id>')
def blacklist_doctor(doctor_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)
    user = doctor.user
    user.is_active = False

    db.session.commit()
    return redirect(url_for('admin_doctors'))

@app.route('/admin/blacklist_patient/<int:patient_id>')
def blacklist_patient(patient_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    user = User.query.get_or_404(patient_id)
    user.is_active = False

    db.session.commit()
    return redirect(url_for('admin_patients'))



#Create tables
with app.app_context():
    db.create_all()
    print("Database initialized successfully!")

# Inserting default admin
# with app.app_context():
#     admin = User.query.filter_by(role="admin").first()
#     if not admin:
#         new_admin = User(
#             full_name="Admin",
#             email_id="admin@hms.com",
#             password="admin123",
#             role="admin"
#         )
#         db.session.add(new_admin)
#         db.session.commit()
#         print("Default admin created!")
#     else:
#         print("Admin already exists.")


# Print all users (for debug)
with app.app_context():
    print(User.query.all())

     

if __name__ == '__main__':
    app.run(debug=True)