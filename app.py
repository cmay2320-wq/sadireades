from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
app = Flask(__name__)

app.config["SECRET_KEY"] = "sadireads-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///sadireads.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    questionnaire_complete = db.Column(db.Boolean, default=False)

class Questionnaire(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    genres = db.Column(db.String(300), nullable=False)
    mood = db.Column(db.String(200), nullable=False)
    goal = db.Column(db.String(200), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    print("LOGIN ROUTE OPENED")

    if request.method == "POST":
        print("LOGIN BUTTON PRESSED")

        email = request.form.get("email")
        password = request.form.get("password")

        print("EMAIL:", email)
        print("PASSWORD:", password)

        user = User.query.filter_by(email=email).first()

        if user:
            print("USER FOUND")
        else:
            print("NO USER FOUND")

        if user and check_password_hash(user.password, password):
            print("LOGIN SUCCESS")
            login_user(user)
            if current_user.questionnaire_complete:
                return redirect(url_for("dashboard"))
            else:
                return redirect(url_for("questionnaire"))

        print("LOGIN FAILED")
        flash("Incorrect email or password")
        return redirect(url_for("login"))

    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        fullname = request.form.get("fullname")
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")

        existing_user = User.query.filter(
            (User.email == email) | (User.username == username)
        ).first()

        if existing_user:
            flash("Email or username already exists")
            return redirect(url_for("signup"))

        hashed_password = generate_password_hash(password)

        new_user = User(
            fullname=fullname,
            username=username,
            email=email,
            password=hashed_password
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Account created successfully. You can now login.")
        return redirect(url_for("login"))

    return render_template("signup.html")

@app.route("/dashboard")
@login_required
def dashboard():
    answers = Questionnaire.query.filter_by(user_id=current_user.id).first()

    recommendations = []

    if answers:
        recommendations = [
            f"A {answers.genres} book with a {answers.mood} feeling",
            f"A book that helps you {answers.goal}",
            f"Something exciting based on your love for {answers.genres}"
        ]

    return render_template(
        "dashboard.html",
        answers=answers,
        recommendations=recommendations
    )

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))

@app.route("/questionnaire", methods=["GET", "POST"])
@login_required
def questionnaire():
    if request.method == "POST":
        genres = request.form.get("genres")
        mood = request.form.get("mood")
        goal = request.form.get("goal")

        answers = Questionnaire(
            user_id=current_user.id,
            genres=genres,
            mood=mood,
            goal=goal
        )

        current_user.questionnaire_complete = True

        db.session.add(answers)
        db.session.commit()

        return redirect(url_for("dashboard"))

    return render_template("questionnaire.html")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)