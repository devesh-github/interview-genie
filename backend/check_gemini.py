from google import genai

from app.core.config import settings

client = genai.Client(
    api_key=settings.gemini_api_key
)

print("Checking available Gemini models...\n")

for model in client.models.list():
    if "gemini" in model.name.lower():
        print(model.name)
