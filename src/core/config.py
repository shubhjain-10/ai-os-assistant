import os
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

# Default configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
