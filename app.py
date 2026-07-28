from flask import Flask

from config import Config
from extensions import db
from models import User, Trek, Booking

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

with app.app_context():
    db.create_all()


@app.route("/")
def home():
    return "Database is ready. Auth coming on Day 3."


if __name__ == "__main__":
    app.run(debug=True)
