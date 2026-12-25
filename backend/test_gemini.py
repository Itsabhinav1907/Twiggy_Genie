
import os
from dotenv import load_dotenv
from google import genai

# Load environment variables from backend/.env
load_dotenv("backend/.env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in backend/.env")

client = genai.Client(api_key=api_key)

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Introduce yourself as the AI assistant for Twiggy Genie in one sentence."
)

print("Gemini connection successful!")
print("Response:")
print(response.text)
