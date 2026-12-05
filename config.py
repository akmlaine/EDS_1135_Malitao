
import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    if not SECRET_KEY or not SECRET_KEY.strip():
        raise RuntimeError("Set SECRET_KEY in the environment or in the project .env file. See README.md.")
    SQLALCHEMY_DATABASE_URI = (
        "sqlite:///" + os.path.join(BASE_DIR, "eds_database.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
