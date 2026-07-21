import os
import google.generativeai as genai
from dotenv import load_dotenv

# =====================================================
# Load Environment Variables
# =====================================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

genai.configure(api_key=api_key)

print("✅ Gemini API Loaded Successfully")

# =====================================================
# Gemini Model
# =====================================================

# Try the latest Flash model
model = genai.GenerativeModel("gemini-2.5-flash")


# =====================================================
# Generate AI Email
# =====================================================

def generate_email(prompt):

    full_prompt = f"""
You are an expert Export Business Email Writer.

Generate a professional business email.

Rules:
1. Keep language formal.
2. Make it attractive.
3. Mention product quality.
4. Mention competitive pricing.
5. Mention timely delivery.
6. End politely.

Return ONLY in this format:

Subject:
<subject>

Body:
<body>

User Request:
{prompt}
"""

    try:

        response = model.generate_content(full_prompt)

        if response.text:
            return response.text

        return """Subject:
AI Email

Body:
Unable to generate email."""

    except Exception as e:

        return f"""Subject:
Error

Body:
{str(e)}"""