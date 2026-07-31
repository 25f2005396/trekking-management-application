from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required

from extensions import db
from forms import RegistrationForm, LoginForm
from models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()

        if user and user.check_password(form.password.data):
            if user.status == "blacklisted":
                flash("Your account has been blacklisted. Contact admin.", "danger")
                return redirect(url_for("auth.login"))

            if user.role == "staff" and user.status == "pending":
                flash("Your staff account is awaiting admin approval.", "warning")
                return redirect(url_for("auth.login"))

            login_user(user)
            flash("Login successful!", "success")
            return redirect(url_for("home"))

        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    form = RegistrationForm()

    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data).first()

        if existing_user:
            flash("Email already registered.", "danger")
            return redirect(url_for("auth.register"))

        chosen_role = request.form.get("role", "user")
        if chosen_role not in ("user", "staff"):
            chosen_role = "user"

        status = "pending" if chosen_role == "staff" else "active"

        user = User(
            name=form.name.data,
            email=form.email.data,
            contact=form.contact.data,
            role=chosen_role,
            status=status
        )
        user.set_password(form.password.data)

        db.session.add(user)
        db.session.commit()

        if chosen_role == "staff":
            flash("Registration successful! Your staff account needs admin approval before login.", "info")
        else:
            flash("Registration successful! Please login.", "success")

        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))
