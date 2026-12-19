import os

if os.getenv("PUBLIC_URL") or os.getenv("DATABASE_URL"):
    raise RuntimeError("Local entry requires an isolated development environment")
os.environ["DATABASE_URL"] = "development.db"
os.environ["MASTER_ID"] = "local"
os.environ["MASTER_KEY"] = "local-development"
from server.app import app
