import os
from flask import Flask, render_template, redirect, url_for, flash, abort, request
from flask_login import current_user, login_required, logout_user

from config import Config
from extensions import db, login_manager
from models import User, Trek, Booking
from routes import auth_bp
from decorators import admin_required, staff_required
from forms import ActionForm, TrekForm, AssignStaffForm, StaffTrekUpdateForm, EditProfileForm

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def seed_default_admin():
    """
    The assignment requires an admin to pre-exist in the database with no
    admin self-registration path. This creates one automatically on first
    run if no admin account exists yet, so the app is fully self-contained
    for a fresh clone/setup - no manual DB step needed.
    """
    admin_exists = User.query.filter_by(role="admin").first()
    if not admin_exists:
        default_admin = User(
            name="Administrator",
            email="admin@trekking.com",
            contact="9999999999",
            role="admin",
            status="approved"
        )
        default_admin.set_password("Admin@123")
        db.session.add(default_admin)
        db.session.commit()
        print("Default admin account created: admin@trekking.com / Admin@123")


with app.app_context():
    os.makedirs(app.instance_path, exist_ok=True)
    db.create_all()
    seed_default_admin()


@app.before_request
def enforce_account_status():
    if current_user.is_authenticated:
        if current_user.status == "blacklisted":
            logout_user()
            flash("Your account has been blacklisted. You have been logged out.", "danger")
            return redirect(url_for("auth.login"))


app.register_blueprint(auth_bp)


@app.route("/")
def home():
    home_stats = {
        "total_treks": Trek.query.count(),
        "total_bookings": Booking.query.filter_by(status="Booked").count(),
        "total_staff": User.query.filter_by(role="staff", status="approved").count(),
        "total_users": User.query.filter_by(role="user").count(),
    }

    featured_treks = Trek.query.filter_by(status="Open").limit(3).all()

    return render_template("index.html", home_stats=home_stats, featured_treks=featured_treks)


@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "admin":
        return redirect(url_for("admin_dashboard"))
    if current_user.role == "staff":
        return redirect(url_for("staff_dashboard"))

    booked_count = Booking.query.filter_by(user_id=current_user.id, status="Booked").count()
    available_count = Trek.query.filter_by(status="Open").count()

    next_booking = (
        db.session.query(Booking, Trek)
        .join(Trek, Booking.trek_id == Trek.id)
        .filter(Booking.user_id == current_user.id, Booking.status == "Booked")
        .order_by(Trek.start_date.asc())
        .first()
    )

    return render_template(
        "dashboard.html",
        booked_count=booked_count,
        available_count=available_count,
        next_booking=next_booking
    )


@app.route("/treks")
@login_required
def browse_treks():
    query = Trek.query.filter_by(status="Open")

    search = request.args.get("search", "").strip()
    difficulty = request.args.get("difficulty", "").strip()
    location = request.args.get("location", "").strip()

    if search:
        query = query.filter(Trek.name.ilike(f"%{search}%"))
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if location:
        query = query.filter(Trek.location.ilike(f"%{location}%"))

    treks = query.all()

    return render_template(
        "user/treks.html",
        treks=treks,
        search=search,
        difficulty=difficulty,
        location=location
    )


@app.route("/treks/<int:trek_id>")
@login_required
def trek_detail(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    form = ActionForm()

    already_booked = Booking.query.filter_by(
        user_id=current_user.id, trek_id=trek.id, status="Booked"
    ).first() is not None

    return render_template("user/trek_detail.html", trek=trek, form=form, already_booked=already_booked)


@app.route("/treks/<int:trek_id>/book", methods=["POST"])
@login_required
def book_trek(trek_id):
    form = ActionForm()
    trek = Trek.query.get_or_404(trek_id)

    if not form.validate_on_submit():
        return redirect(url_for("trek_detail", trek_id=trek.id))

    if current_user.role != "user":
        flash("Only trekkers can book treks.", "danger")
        return redirect(url_for("trek_detail", trek_id=trek.id))

    if trek.status != "Open":
        flash("This trek is not currently open for booking.", "danger")
        return redirect(url_for("trek_detail", trek_id=trek.id))

    if trek.available_slots <= 0:
        flash("Sorry, this trek is fully booked.", "danger")
        return redirect(url_for("trek_detail", trek_id=trek.id))

    existing = Booking.query.filter_by(
        user_id=current_user.id, trek_id=trek.id, status="Booked"
    ).first()
    if existing:
        flash("You have already booked this trek.", "warning")
        return redirect(url_for("trek_detail", trek_id=trek.id))

    booking = Booking(
        user_id=current_user.id,
        trek_id=trek.id,
        status="Booked"
    )
    trek.available_slots -= 1

    db.session.add(booking)
    db.session.commit()

    flash(f"Trek '{trek.name}' booked successfully!", "success")
    return redirect(url_for("my_bookings"))


@app.route("/bookings")
@login_required
def my_bookings():
    bookings = (
        db.session.query(Booking, Trek)
        .join(Trek, Booking.trek_id == Trek.id)
        .filter(Booking.user_id == current_user.id)
        .order_by(Booking.booking_date.desc())
        .all()
    )
    form = ActionForm()
    return render_template("user/bookings.html", bookings=bookings, form=form)


@app.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    form = ActionForm()
    booking = Booking.query.get_or_404(booking_id)

    if booking.user_id != current_user.id:
        abort(403)

    if not form.validate_on_submit():
        return redirect(url_for("my_bookings"))

    if booking.status != "Booked":
        flash("This booking cannot be cancelled.", "warning")
        return redirect(url_for("my_bookings"))

    trek = Trek.query.get(booking.trek_id)

    if trek and trek.status == "Completed":
        flash("This trek has already been completed and cannot be cancelled.", "danger")
        return redirect(url_for("my_bookings"))

    booking.status = "Cancelled"
    if trek and trek.available_slots < trek.total_slots:
        trek.available_slots += 1

    db.session.commit()
    flash("Booking cancelled.", "info")
    return redirect(url_for("my_bookings"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = EditProfileForm(obj=current_user)

    if form.validate_on_submit():
        current_user.name = form.name.data
        current_user.contact = form.contact.data
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("profile"))

    return render_template("user/profile.html", form=form)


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

    recent_bookings = (
        db.session.query(Booking, User, Trek)
        .join(User, Booking.user_id == User.id)
        .join(Trek, Booking.trek_id == Trek.id)
        .order_by(Booking.booking_date.desc())
        .limit(5)
        .all()
    )

    return render_template("admin/dashboard.html", stats=stats, recent_bookings=recent_bookings)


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
    staff_lookup = {s.id: s.name for s in User.query.filter_by(role="staff").all()}
    return render_template("admin/treks.html", treks=treks, form=form, staff_lookup=staff_lookup)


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

        active_bookings = Booking.query.filter_by(trek_id=trek.id, status="Booked").count()
        if active_bookings > 0:
            flash(
                f"Cannot delete '{trek.name}': it has {active_bookings} active booking(s). "
                f"Cancel or complete them first.",
                "danger"
            )
            return redirect(url_for("admin_treks"))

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


@app.route("/admin/treks/<int:trek_id>/assign", methods=["GET", "POST"])
@login_required
@admin_required
def assign_staff(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    form = AssignStaffForm()

    approved_staff = User.query.filter_by(role="staff", status="approved").all()
    form.staff_id.choices = [(s.id, s.name) for s in approved_staff]

    if not approved_staff:
        flash("No approved staff available. Approve a staff account first.", "warning")

    if form.validate_on_submit():
        trek.assigned_staff_id = form.staff_id.data
        db.session.commit()
        staff_member = User.query.get(form.staff_id.data)
        flash(f"{staff_member.name} assigned to '{trek.name}'.", "success")
        return redirect(url_for("admin_treks"))

    if trek.assigned_staff_id:
        form.staff_id.data = trek.assigned_staff_id

    return render_template("admin/assign_staff.html", form=form, trek=trek)


@app.route("/admin/treks/<int:trek_id>/unassign", methods=["POST"])
@login_required
@admin_required
def unassign_staff(trek_id):
    form = ActionForm()
    if form.validate_on_submit():
        trek = Trek.query.get_or_404(trek_id)
        trek.assigned_staff_id = None
        db.session.commit()
        flash(f"Staff unassigned from '{trek.name}'.", "info")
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
        if user_id == current_user.id:
            flash("You cannot blacklist your own account.", "danger")
            return redirect(url_for("admin_staff"))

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
        if user_id == current_user.id:
            flash("You cannot blacklist your own account.", "danger")
            return redirect(url_for("admin_users"))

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
    return redirect(url_for("staff_treks"))


@app.route("/staff/treks")
@login_required
@staff_required
def staff_treks():
    treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()

    participant_counts = {}
    for trek in treks:
        participant_counts[trek.id] = Booking.query.filter_by(trek_id=trek.id, status="Booked").count()

    return render_template("staff/treks.html", treks=treks, participant_counts=participant_counts)


@app.route("/staff/treks/<int:trek_id>", methods=["GET", "POST"])
@login_required
@staff_required
def staff_trek_detail(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    if trek.assigned_staff_id != current_user.id:
        abort(403)

    form = StaffTrekUpdateForm(obj=trek)

    if form.validate_on_submit():
        booked_count = trek.total_slots - trek.available_slots

        if form.available_slots.data < booked_count:
            flash(f"Available slots cannot be less than {booked_count} (already booked).", "danger")
        elif form.available_slots.data > trek.total_slots:
            flash(f"Available slots cannot exceed total slots ({trek.total_slots}).", "danger")
        else:
            trek.available_slots = form.available_slots.data
            trek.status = form.status.data
            db.session.commit()
            flash(f"Trek '{trek.name}' updated.", "success")
            return redirect(url_for("staff_trek_detail", trek_id=trek.id))

    participants = (
        db.session.query(Booking, User)
        .join(User, Booking.user_id == User.id)
        .filter(Booking.trek_id == trek.id)
        .all()
    )

    return render_template("staff/trek_detail.html", trek=trek, form=form, participants=participants)


if __name__ == "__main__":
    app.run(debug=True)
