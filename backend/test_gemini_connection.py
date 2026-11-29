
from google import genai
from google.genai import errors
from app.core.config import settings

print("API key configured:", bool(settings.gemini_api_key))
print("Selected model:", settings.gemini_model)

try:
    client = genai.Client(
        api_key=settings.gemini_api_key
    )

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents="Reply with the word SUCCESS."
    )

    print("Connection successful!")
    print("Response:", response.text)

except errors.APIError as exc:
    print("Gemini API error code:", exc.code)
    print("Gemini API error message:", exc.message)

except Exception as exc:
    print("Error type:", type(exc).__name__)
    print("Error message:", str(exc))
