import os
import requests
from dotenv import load_dotenv

# Load environment from .env file in the backend directory
load_dotenv('backend/.env')

API_KEY = os.getenv("PERPLEXITY_API_KEY")
PPLX_URL = "https://api.perplexity.ai/chat/completions"

def test_api():
    print(f"Using API Key: {API_KEY[:8]}...{API_KEY[-8:] if API_KEY else ''}")
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "sonar-pro",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello!"}
        ],
        "temperature": 0.0
    }
    
    try:
        response = requests.post(PPLX_URL, headers=headers, json=data, timeout=10)
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    test_api()
