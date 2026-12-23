
import os
from dotenv import load_dotenv
from google import genai

# Load environment variables from .env
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env")

# Connect to Gemini
client = genai.Client(api_key=api_key)

print("Connected to Gemini API!")
print("\nAvailable models supporting text generation:")

for model in client.models.list():
    actions = model.supported_actions or []

    if "generateContent" in actions:
        print("-", model.name)
