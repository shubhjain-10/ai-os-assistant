import os
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

# Default configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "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")
MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
