import os

class Config:
    # Secret key for session management
    SECRET_KEY = "trek_management_secret_key_2026"

    # Base directory of the project
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))