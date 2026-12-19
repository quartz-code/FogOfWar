import os

os.environ["MASTER_ID"] = "local"
os.environ["MASTER_KEY"] = "local-development"
from server.app import app
