# Gemini 2.0 Flash integration for AutoGen-style agents.
import os
import traceback
from dotenv import load_dotenv
load_dotenv()
try:
    import google.generativeai as genai
except ImportError:
    raise ImportError(
        "google-generativeai SDK is not installed. Install it with:\n"
        "   pip install google-generativeai"
    )
# Configure Gemini
GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GEMINI_API_KEY:
    raise EnvironmentError("Missing GOOGLE_API_KEY in .env")
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-2.0-flash")
genai.configure(api_key=GEMINI_API_KEY)
class GeminiAgent:
    """Agent wrapper using Gemini 2.0 Flash."""
    def __init__(self, name: str, system_prompt: str):
        self.name = name
        self.system_prompt = system_prompt
        self.model = genai.GenerativeModel(MODEL_NAME)
        print(f"GeminiAgent initialized: {name} (model={MODEL_NAME})")
    def generate_reply(self, message: str) -> str:
        try:
            prompt = f"{self.system_prompt}\nUser: {message}"
            response = self.model.generate_content(prompt)
            # The SDK returns an object with .text property usually
            if hasattr(response, "text"):
                return response.text.strip()
            return str(response)
        except Exception as e:
            print("GeminiAgent generate error:", e)
            traceback.print_exc()
            return "LLM error"
def create_autogen_agent(name: str, system_prompt: str) -> GeminiAgent:
    return GeminiAgent(name, system_prompt)