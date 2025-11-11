from flask import Flask, render_template, request, redirect, url_for
from models import User, Doctor
from database import db

#setting up the name and configurations
app = Flask(__name__)
app.secret_key='the_secret key'
app.config['SQLALCHEMY_DATABASE_URI']='sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# initializing the db instance with flask app
db.init_app(app)

@app.route('/')
@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/register')
def register():
    return render_template('registration.html')

@app.route('/do_login', methods=['POST'])
def do_login():
    role = request.form.get('role', 'patient')
    if role == 'admin':
        return redirect(url_for('admin_dashboard'))
    if role == 'doctor':
        return redirect(url_for('doctor_dashboard'))
    return redirect(url_for('patient_dashboard'))

@app.route('/dashboard/admin')
def admin_dashboard():
    return render_template('admin_dashboard.html')

@app.route('/dashboard/doctor')
def doctor_dashboard():
    return render_template('doctor_dashboard.html')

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

# ---------- Initialize Tables ----------
with app.app_context():
    db.create_all()
    print("Database initialized successfully!")

if __name__ == '__main__':
    app.run(debug=True)