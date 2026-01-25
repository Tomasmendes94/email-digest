import typing
import json
from google import genai
from google.genai import types
import config

# Define the output schema structure
class EmailContent(typing.TypedDict):
    subject: str
    body_html: str

def generate_digest_content(template, history):
    """
    Calls Gemini with the specific template and history context.
    Returns a dictionary with 'subject' and 'body_html'.
    """
    client = genai.Client(vertexai=True, project=config.PROJECT_ID, location=config.LOCATION)

    subject_prefix = template['subject_prefix']
    task_prompt = template['prompt']

    full_prompt = f"""
    You are an intelligent personal assistant generating a weekly email digest.
    
    CURRENT MISSION: {task_prompt}
    
    CONTEXT (Last 3 emails of this type sent - DO NOT REPEAT THESE):
    {history}
    
    CRITICAL CONSTRAINTS:
    1.  Output MUST be valid JSON.
    2.  subject: Must start with "{subject_prefix}".
    3.  body_html: Use semantic HTML (<h1>, <h2>, <ul>). NO markdown code blocks.
    4.  Units: Metric & Celsius. Currency: Euro (€).
    5.  Location Focus: Odivelas & Lisbon, Portugal.
    """

    response = client.models.generate_content(
        model="gemini-3-pro-preview", 
        contents=full_prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            response_mime_type="application/json",
            response_schema=EmailContent
        )
    )

    # Parsing logic
    try:
        content = response.parsed
        if not content:
            content = json.loads(response.text)
        return content
    except Exception as e:
        print(f"AI Parse Error: {e}")
        raise e