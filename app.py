from flask import Flask, render_template, request, redirect, session, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.secret_key = "ytflux_secret_key"

COURSE_YT_LINK = "https://youtu.be/o5Ts_P3MNew?si=TDaYUfTa8WVB0Rta"

# ---------------- CONFIG ----------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "users.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

ADMIN_EMAIL = "kaziabdulaziz49@gmail.com"

# ---------------- MODEL ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    paid = db.Column(db.Boolean, default=False)
    payment_status = db.Column(db.String(20), default="none")
    # none | pending | approved | rejected

with app.app_context():
    db.create_all()

# ---------------- ROUTES ----------------

@app.route("/")
def home():
    return redirect(url_for("login"))

# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            return redirect(url_for("dashboard"))

        return render_template("login.html", error="Invalid email or password")

    return render_template("login.html")

# ---------- REGISTER ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        confirm = request.form.get("confirm")

        if password != confirm:
            return render_template("register.html", error="Passwords do not match")

        if User.query.filter_by(email=email).first():
            return render_template("register.html", error="Email already exists")

        user = User(
            email=email,
            password=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()

        return redirect(url_for("login"))

    return render_template("register.html")

# ---------- DASHBOARD ----------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])
    if not user:
        session.clear()
        return redirect(url_for("login"))

    is_admin = user.email == ADMIN_EMAIL
    pending_users = []

    if is_admin:
        pending_users = User.query.filter_by(payment_status="pending").all()

    return render_template(
        "dashboard.html",
        user=user,
        is_admin=is_admin,
        pending_users=pending_users
    )

# ---------- PAYMENT ----------
@app.route("/payment")
def payment():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])
    user.payment_status = "pending"
    db.session.commit()

    return render_template("payment.html", user=user)

# ---------- APPROVE PAYMENT (ADMIN) ----------
@app.route("/approve/<int:user_id>")
def approve(user_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    admin = User.query.get(session["user_id"])
    if admin.email != ADMIN_EMAIL:
        return "Unauthorized"

    user = User.query.get(user_id)
    user.payment_status = "approved"
    user.paid = True
    db.session.commit()

    return redirect(url_for("dashboard"))

# ---------- REJECT PAYMENT (ADMIN) ----------
@app.route("/reject/<int:user_id>")
def reject(user_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    admin = User.query.get(session["user_id"])
    if admin.email != ADMIN_EMAIL:
        return "Unauthorized"

    user = User.query.get(user_id)
    user.payment_status = "rejected"
    user.paid = False
    db.session.commit()

    return redirect(url_for("dashboard"))

# ---------- PAYMENT HISTORY ----------
@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])
    return render_template("history.html", user=user)

# ---------- COURSE ----------
@app.route("/course")
def course():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])
    if not user.paid:
        return redirect(url_for("dashboard"))

    return render_template("course.html")

# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------- WATCH ----------
@app.route("/watch")
def watch_course():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])

    if not user or not user.paid:
        return redirect(url_for("dashboard"))

    return redirect(COURSE_YT_LINK)


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)
