import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("PERPLEXITY_API_KEY")
PPLX_URL = "https://api.perplexity.ai/chat/completions"

def test_api():
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "sonar-small-online",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello!"}
        ],
        "temperature": 0.0
    }
    
    try:
        response = requests.post(PPLX_URL, headers=headers, json=data, timeout=10)
        if response.status_code == 200:
            print("✅ API connection successful!")
            print("Response:", response.json())
        else:
            print(f"❌ API Error: {response.status_code}")
            print("Response:", response.text)
    except Exception as e:
        print(f"❌ Error connecting to API: {str(e)}")

if __name__ == "__main__":
    test_api()
