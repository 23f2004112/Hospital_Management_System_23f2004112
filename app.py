from flask import Flask, render_template, request, redirect, url_for
from flask import session
from models import User, Doctor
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
    # if it's a POST request, means user clicked on the login button
    if request.method == 'POST':
        # grabbing login details from the form
        email_id = request.form.get('email_id')
        password = request.form.get('password')

        # checking if user with given credentials exists
        user = User.query.filter_by(email_id=email_id, password=password).first()

        if user:
            # storing login info in session for further access
            session['user_id'] = user.user_id
            session['role'] = user.role

            # redirecting based on user role
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'doctor':
                return redirect(url_for('doctor_dashboard'))
            else:
                return redirect(url_for('patient_dashboard'))
        else:
            # if credentials are wrong, show same page with an error
            return render_template('login.html', error="Invalid email or password!")

    # if it's just a normal GET request, show the login page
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
        role = request.form.get('role')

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
@app.route('/dashboard/admin')
def admin_dashboard():
    return render_template('admin_dashboard.html')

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
@app.route('/patients/history')
def patient_history():
    return render_template('patient_history.html')

@app.route('/doctors/availability')
def doctor_availability():
    return render_template('doctor_availability.html')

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

@app.route('/admin/doctors')
def admin_doctors():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    # fetch all doctors with their linked user (so we can show names, emails)
    doctors = Doctor.query.all()

    return render_template('admin_doctors.html', doctors=doctors)


# ---------- Initialize Tables ----------
with app.app_context():
    db.create_all()
    print("Database initialized successfully!")

if __name__ == '__main__':
    app.run(debug=True)