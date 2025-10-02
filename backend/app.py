import os
import requests
import json
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

API_KEY = os.getenv("PERPLEXITY_API_KEY")
PPLX_URL = "https://api.perplexity.ai/chat/completions"

headers = {
    "Authorization": f"Bearer {API_KEY}" if API_KEY else "",
    "Content-Type": "application/json"
}

app = FastAPI(title='Perplexity Business Assistant')

# Serve static frontend
app.mount('/static', StaticFiles(directory='static'), name='static')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*'],
)

def ask_perplexity(company_name: str):
    system_prompt = """You are a Business Research Assistant.
Always return ONLY valid JSON, no extra text.
Format:

{
  "company": {"name": "", "website": "", "industry": "", "headquarters": "", "founded": ""},
  "executives": [{"name": "", "role": ""}],
  "contacts": {"emails": [], "phones": []},
  "sources": [],
  "draft_email": {"to": "", "subject": "", "body": ""}
}

Rules:
- If you cannot find a field, return null or [].
- Always include sources array with links.
- draft_email should be professional and <150 words.
"""

    user_prompt = f"Get details for {company_name}. Include CEO and founder if available."

    data = {
        "model": "sonar-pro",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.0
    }

    r = requests.post(PPLX_URL, headers=headers, json=data, timeout=60)

    if not r.ok:
        return {"error": r.text}

    resp = r.json()
    # Try to extract model response text
    try:
        answer = resp["choices"][0]["message"]["content"]
        return json.loads(answer)
    except Exception as e:
        return {"error": "parsing_error", "exception": str(e), "raw_response": resp}

@app.get('/', response_class=HTMLResponse)
async def index():
    # serve the static index.html
    with open('static/index.html', 'r', encoding='utf-8') as f:
        return HTMLResponse(content=f.read())

@app.post('/find_company')
async def find_company(request: Request):
    payload = await request.json()
    company_name = payload.get('company_name')
    if not company_name:
        return JSONResponse(status_code=400, content={"error": "Missing 'company_name' in request"})
    result = ask_perplexity(company_name)
    return JSONResponse(content={"company_data": result})
