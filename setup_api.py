import openai
import os
from openai import OpenAI

# Set your API key
client = OpenAI(api_key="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")


def chat_with_gpt(messages):
    response = client.chat.completions.create(
        model="gpt-4o-mini",  # or gpt-4o, gpt-3.5-turbo
        messages=messages
    )
    return response.choices[0].message.content

MEMORY_FILE = "memory.txt"

def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {}
    with open(MEMORY_FILE, "r") as f:
        lines = f.readlines()
    memory = {}
    for line in lines:
        if "=" in line:
            key, value = line.strip().split("=", 1)
            memory[key] = value
    return memory

def save_memory(memory):
    with open(MEMORY_FILE, "w") as f:
        for key, value in memory.items():
            f.write(f"{key}={value}\n")



def main():
    memory = load_memory()
    messages = [{"role": "system", "content": "You are a helpful CLI chatbot."}]

    print("🤖 Chatbot started. Type 'exit' to quit.")
    while True:
        user_input = input("You: ")

        if user_input.lower() in ["exit", "quit"]:
            break

        # Handle memory commands (e.g., remember my name is Shubh)
        if user_input.lower().startswith("remember"):
            try:
                _, key, _, value = user_input.split(" ", 3)  # "remember my name is Shubh"
                memory[key] = value
                save_memory(memory)
                print(f"🤖 Okay, I will remember your {key} is {value}.")
                continue
            except:
                print("🤖 Usage: remember <key> is <value>")
                continue

        if user_input.lower().startswith("what is"):
            key = user_input.split(" ", 2)[-1]
            if key in memory:
                print(f"🤖 Your {key} is {memory[key]}.")
            else:
                print("🤖 I don’t know that yet.")
            continue

        # Normal chat
        messages.append({"role": "user", "content": user_input})
        reply = chat_with_gpt(messages)
        print("🤖", reply)
        messages.append({"role": "assistant", "content": reply})

    print("👋 Goodbye!")

if __name__ == "__main__":
    main()
