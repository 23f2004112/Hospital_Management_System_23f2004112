from flask import Flask, render_template, request, redirect, url_for
from flask import session
from models import User, Doctor, Appointment,Treatment
from database import db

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



# ---------------- Registration Route ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    # same route handles both showing the form and saving the data
    if request.method == 'POST':
        # pulling the values from the form
        full_name = request.form.get('full_name')
        email_id = request.form.get('email')
        password = request.form.get('password')
        role = 'patient'

        # checking if someone already registered with this email
        existing_user = User.query.filter_by(email_id=email_id).first()
        if existing_user:
            return render_template('registration.html', error="Email already registered!")

        # creating a basic user entry first
        new_user = User(full_name=full_name, email_id=email_id, password=password, role=role)
        db.session.add(new_user)
        db.session.commit()     # commit so user_id gets generated

        # if the person registered as a doctor, create a doctor record too
        if role == 'doctor':
            # specialization can stay empty for now, doctor can update it later
            new_doctor = Doctor(
                doctor_name=full_name,
                specialization=None,
                user_id=new_user.user_id
            )
            db.session.add(new_doctor)
            db.session.commit()

        # after everything is saved, send them to login page
        return redirect(url_for('login'))

    # GET request → show blank registration page
    return render_template('registration.html')

# DASHBOARDS
# @app.route('/dashboard/admin')
# def admin_dashboard():
#     doctors = Doctor.query.all()
#     patients = User.query.filter_by(role='patient').all()
#     appointments = Appointment.query.order_by(Appointment.date).all()

#     return render_template(
#         'admin_dashboard.html',
#         doctors=doctors,
#         patients=patients,
#         appointments=appointments
#     )

@app.route('/dashboard/doctor')
def doctor_dashboard():
    # making sure only logged-in doctors can access this page
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    # fetching the doctor entry that matches this logged-in user
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()

    return render_template('doctor_dashboard.html', doctor=doctor)


@app.route('/dashboard/patient')
def patient_dashboard():
    return render_template('patient_dashboard.html')


# ---------- Detail / utility pages (UI only) ----------
@app.route('/patient/history')
def patient_history():
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))

    history = Appointment.query.filter_by(patient_id=session['user_id']).all()

    return render_template('patient_history.html', history=history)


#Patient's book ing appointments
@app.route('/patient/book_appointment', methods=['GET', 'POST'])
def book_appointment():
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))

    # fetch all doctors to show in dropdown
    doctors = Doctor.query.all()

    if request.method == 'POST':
        doctor_id = request.form.get('doctor_id')
        date = request.form.get('date')
        time = request.form.get('time')

        new_appt = Appointment(
            doctor_id=doctor_id,
            patient_id=session['user_id'],
            date=date,
            time=time,
            status="booked"
        )

        db.session.add(new_appt)
        db.session.commit()

        return redirect(url_for('patient_dashboard'))

    return render_template('book_appointment.html', doctors=doctors)


@app.route('/doctors/availability')
def doctor_availability():
    return render_template('doctor_availability.html')


@app.route('/doctor/mark_done/<int:id>')
def mark_done(id):
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    appt = Appointment.query.get(id)
    appt.status = "done"
    db.session.commit()

    return redirect(url_for('doctor_appointments'))



@app.route('/departments')
def departments():
    return render_template('departments.html')

# DOCTOR SPECIFIC ROUTE

@app.route('/doctor/update_specialization', methods=['GET', 'POST'])
def update_specialization():
    # only logged in doctors can update their specialization
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()

    if request.method == 'POST':
        # get new specialization from the form
        new_specialization = request.form.get('specialization')
        doctor.specialization = new_specialization
        db.session.commit()
        return redirect(url_for('doctor_dashboard'))

    # GET → show the form with current specialization
    return render_template('update_specialization.html', doctor=doctor)

#doctor can view all the appointments
@app.route('/doctor/appointments')
def doctor_appointments():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    appointments = Appointment.query.filter_by(doctor_id=doctor.doctor_id).all()

    return render_template('doctor_appointments.html', appointments=appointments)


    return render_template('admin_doctors.html', doctors=doctors)

# @app.route('/admin/add_doctor', methods=['GET', 'POST'])
# def add_doctor():
#     if 'role' not in session or session['role'] != 'admin':
#         return redirect(url_for('login'))

#     if request.method == 'POST':
#         full_name = request.form.get('full_name')
#         email_id = request.form.get('email_id')
#         password = request.form.get('password')
#         specialization = request.form.get('specialization')

#         # Creating user entry for doctor (role = doctor)
#         new_user = User(
#             full_name=full_name,
#             email_id=email_id,
#             password=password,
#             role="doctor"
#         )
#         db.session.add(new_user)
#         db.session.commit()

#         # Creating doctor profile linked to user table
#         new_doc = Doctor(
#             doctor_name=full_name,
#             specialization=specialization,
#             user_id=new_user.user_id
#         )
#         db.session.add(new_doc)
#         db.session.commit()

#         return redirect(url_for('admin_doctors'))

#     return render_template('admin_add_doctor.html')

# @app.route('/admin/patients')
# def admin_patients():
#     if 'user_id' not in session or session.get('role') != 'admin':
#         return redirect(url_for('login'))

#     # Fetch all users who registered as patients
#     patients = User.query.filter_by(role='patient').all()

#     return render_template('admin_patients.html', patients=patients)

# @app.route('/admin/doctors')
# def admin_doctors():
#     doctors = Doctor.query.all()
#     return render_template("admin_doctors.html", doctors=doctors)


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


# VIEW ALL PATIENTS
@app.route('/admin/patients')
def admin_patients():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    q = request.args.get('q', '')

    if q:
        patients = User.query.filter(
            (User.role == 'patient') &
            (
                User.full_name.ilike(f"%{q}%") |
                User.email_id.ilike(f"%{q}%") |
                User.user_id.cast(db.String).ilike(f"%{q}%")
            )
        ).all()
    else:
        patients = User.query.filter_by(role='patient').all()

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





# 1) Create tables
with app.app_context():
    db.create_all()
    print("Database initialized successfully!")

# 2) Insert default admin
with app.app_context():
    admin = User.query.filter_by(role="admin").first()
    if not admin:
        new_admin = User(
            full_name="Admin",
            email_id="admin@hms.com",
            password="admin123",
            role="admin"
        )
        db.session.add(new_admin)
        db.session.commit()
        print("Default admin created!")
    else:
        print("Admin already exists.")

# 3) Print all users (for debug)
with app.app_context():
    print(User.query.all())

     

if __name__ == '__main__':
    app.run(debug=True)