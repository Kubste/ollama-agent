import os
from dotenv import load_dotenv
from utils import CONFIG_PATH

load_dotenv(CONFIG_PATH)

SERVER_URL = os.getenv("SERVER_URL", "http://127.0.0.1:8000")

__all__ = ["SERVER_URL"]