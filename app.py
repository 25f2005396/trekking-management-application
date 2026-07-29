from flask import Flask
from flask_login import current_user

from config import Config
from extensions import db, login_manager
from models import User, Trek, Booking
from routes import auth_bp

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
    if current_user.is_authenticated:
        return f"Welcome {current_user.name}! You are logged in."

    return "Database is ready. Auth coming on Day 3."


if __name__ == "__main__":
    app.run(debug=True)
