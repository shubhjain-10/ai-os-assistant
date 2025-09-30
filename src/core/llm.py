# File: src/core/llm.py
from openai import OpenAI
import os

# Initialize client (replace with your key or environment variable)
client = OpenAI(api_key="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")  

# Read system prompt from file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SYSTEM_PROMPT_FILE = os.path.join(BASE_DIR, "system_prompt.txt")
with open(SYSTEM_PROMPT_FILE, "r", encoding="utf-8") as f:
    SYSTEM_PROMPT = f.read()

def ask_llm(system_prompt: str, user: str) -> str:
    """
    Send user message to LLM with system prompt and return assistant response.
    No prints, returns the response string.
    """
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user}
    ]
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages
    )
    return response.choices[0].message.content

if __name__ == "__main__":
    # Simple test
    test_prompt = "You are a helpful assistant."
    reply = ask_llm(test_prompt, "Hello, AI!")
    print("Test LLM reply:", reply)