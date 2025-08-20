from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from models import db, User, Quiz, Score

app = Flask(__name__)
app.config['SECRET_KEY'] = 'quizsecret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Auto-create database
with app.app_context():
    if not os.path.exists("instance/app.db"):
        db.create_all()
        print("✅ Database created")

# ---------- Routes ----------

@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

# ----- Register -----
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(username=username).first():
            flash("Username already exists.", "danger")
            return redirect(url_for("register"))

        hashed_pw = generate_password_hash(password)
        user = User(username=username, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash("Registered successfully! Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

# ----- Login -----
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash(f"Welcome, {user.username}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid credentials.", "danger")
    return render_template("login.html")

# ----- Logout -----
@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.", "info")
    return redirect(url_for("login"))

# ----- Dashboard -----
@app.route("/dashboard")
@login_required
def dashboard():
    scores = Score.query.filter_by(user_id=current_user.id).order_by(Score.date.desc()).all()
    return render_template("dashboard.html", scores=scores)

# ----- Quiz -----
@app.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz():
    questions = Quiz.query.all()
    if request.method == "POST":
        correct = 0
        for q in questions:
            ans = request.form.get(f"q{q.id}")
            if ans == q.answer:
                correct += 1
        new_score = Score(user_id=current_user.id, score=correct, date=datetime.today().date())
        db.session.add(new_score)
        db.session.commit()
        flash(f"You scored {correct}/{len(questions)}!", "success")
        return redirect(url_for("results"))
    return render_template("quiz.html", questions=questions)

# ----- Results -----
@app.route("/results")
@login_required
def results():
    scores = Score.query.filter_by(user_id=current_user.id).order_by(Score.date.desc()).all()
    return render_template("results.html", scores=scores)

if __name__ == "__main__":
    app.run(debug=False)
