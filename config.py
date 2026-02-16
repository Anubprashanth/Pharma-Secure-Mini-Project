import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Example config values
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")
DB_TIMEOUT = int(os.getenv("DB_TIMEOUT", "5"))
