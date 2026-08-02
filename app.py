from flask import Flask, render_template, redirect, url_for, flash
from flask_login import current_user, login_required

from config import Config
from extensions import db, login_manager
from models import User, Trek, Booking
from routes import auth_bp
from decorators import admin_required, staff_required
from forms import ActionForm, TrekForm

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


with app.app_context():
    db.create_all()

app.register_blueprint(auth_bp)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "admin":
        return redirect(url_for("admin_dashboard"))
    if current_user.role == "staff":
        return redirect(url_for("staff_dashboard"))
    return render_template("dashboard.html")


@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():
    stats = {
        "total_users": User.query.filter_by(role="user").count(),
        "total_staff": User.query.filter_by(role="staff").count(),
        "total_treks": Trek.query.count(),
        "total_bookings": Booking.query.count(),
        "pending_staff": User.query.filter_by(role="staff", status="pending").count(),
    }
    return render_template("admin/dashboard.html", stats=stats)


@app.route("/admin/users")
@login_required
@admin_required
def admin_users():
    users = User.query.filter_by(role="user").all()
    form = ActionForm()
    return render_template("admin/users.html", users=users, form=form)


@app.route("/admin/staff")
@login_required
@admin_required
def admin_staff():
    staff = User.query.filter_by(role="staff").all()
    form = ActionForm()
    return render_template("admin/staff.html", staff=staff, form=form)


@app.route("/admin/treks")
@login_required
@admin_required
def admin_treks():
    treks = Trek.query.all()
    form = ActionForm()
    return render_template("admin/treks.html", treks=treks, form=form)


@app.route("/admin/treks/add", methods=["GET", "POST"])
@login_required
@admin_required
def add_trek():
    form = TrekForm()

    if form.validate_on_submit():
        trek = Trek(
            name=form.name.data,
            location=form.location.data,
            difficulty=form.difficulty.data,
            duration=form.duration.data,
            total_slots=form.total_slots.data,
            available_slots=form.total_slots.data,
            description=form.description.data,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            status="Pending"
        )
        db.session.add(trek)
        db.session.commit()
        flash(f"Trek '{trek.name}' created successfully.", "success")
        return redirect(url_for("admin_treks"))

    return render_template("admin/trek_form.html", form=form, title="Add Trek")


@app.route("/admin/treks/<int:trek_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    form = TrekForm(obj=trek)

    if form.validate_on_submit():
        booked_count = trek.total_slots - trek.available_slots

        trek.name = form.name.data
        trek.location = form.location.data
        trek.difficulty = form.difficulty.data
        trek.duration = form.duration.data
        trek.total_slots = form.total_slots.data
        trek.available_slots = max(form.total_slots.data - booked_count, 0)
        trek.description = form.description.data
        trek.start_date = form.start_date.data
        trek.end_date = form.end_date.data

        db.session.commit()
        flash(f"Trek '{trek.name}' updated successfully.", "success")
        return redirect(url_for("admin_treks"))

    return render_template("admin/trek_form.html", form=form, title="Edit Trek", trek=trek)


@app.route("/admin/treks/<int:trek_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_trek(trek_id):
    form = ActionForm()
    if form.validate_on_submit():
        trek = Trek.query.get_or_404(trek_id)
        db.session.delete(trek)
        db.session.commit()
        flash(f"Trek '{trek.name}' deleted.", "warning")
    return redirect(url_for("admin_treks"))


@app.route("/admin/treks/<int:trek_id>/status/<string:new_status>", methods=["POST"])
@login_required
@admin_required
def update_trek_status(trek_id, new_status):
    form = ActionForm()
    valid_statuses = ["Pending", "Approved", "Open", "Closed", "Completed"]

    if form.validate_on_submit() and new_status in valid_statuses:
        trek = Trek.query.get_or_404(trek_id)
        trek.status = new_status
        db.session.commit()
        flash(f"Trek '{trek.name}' status changed to {new_status}.", "info")

    return redirect(url_for("admin_treks"))


@app.route("/admin/bookings")
@login_required
@admin_required
def admin_bookings():
    bookings = (
        db.session.query(Booking, User, Trek)
        .join(User, Booking.user_id == User.id)
        .join(Trek, Booking.trek_id == Trek.id)
        .all()
    )
    return render_template("admin/bookings.html", bookings=bookings)


@app.route("/admin/staff/<int:user_id>/approve", methods=["POST"])
@login_required
@admin_required
def approve_staff(user_id):
    form = ActionForm()
    if form.validate_on_submit():
        staff_member = User.query.get_or_404(user_id)
        if staff_member.role != "staff":
            flash("This user is not a staff account.", "danger")
        else:
            staff_member.status = "approved"
            db.session.commit()
            flash(f"{staff_member.name} has been approved.", "success")
    return redirect(url_for("admin_staff"))


@app.route("/admin/staff/<int:user_id>/blacklist", methods=["POST"])
@login_required
@admin_required
def blacklist_staff(user_id):
    form = ActionForm()
    if form.validate_on_submit():
        staff_member = User.query.get_or_404(user_id)
        staff_member.status = "blacklisted"
        db.session.commit()
        flash(f"{staff_member.name} has been blacklisted.", "warning")
    return redirect(url_for("admin_staff"))


@app.route("/admin/users/<int:user_id>/blacklist", methods=["POST"])
@login_required
@admin_required
def blacklist_user(user_id):
    form = ActionForm()
    if form.validate_on_submit():
        user = User.query.get_or_404(user_id)
        user.status = "blacklisted"
        db.session.commit()
        flash(f"{user.name} has been blacklisted.", "warning")
    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/reactivate", methods=["POST"])
@login_required
@admin_required
def reactivate_user(user_id):
    form = ActionForm()
    if form.validate_on_submit():
        user = User.query.get_or_404(user_id)
        user.status = "active"
        db.session.commit()
        flash(f"{user.name} has been reactivated.", "success")
    return redirect(url_for("admin_users"))


@app.route("/staff")
@login_required
@staff_required
def staff_dashboard():
    return render_template("staff/dashboard.html")


if __name__ == "__main__":
    app.run(debug=True)
