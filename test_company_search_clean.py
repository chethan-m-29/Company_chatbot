import os
import json
import requests
from dotenv import load_dotenv

# Load environment variables
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)

# API Configuration
PPLX_URL = "https://api.perplexity.ai/chat/completions"
API_KEY = os.getenv("PERPLEXITY_API_KEY")

if not API_KEY:
    raise ValueError("PERPLEXITY_API_KEY environment variable not set")

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "accept": "application/json"
}

def search_company(company_name):
    """Search for company information using Perplexity AI API."""
    print("\n" + "="*50)
    print(f"=== Searching for company: {company_name} ===")
    print(f"Using API Key: {API_KEY[:5]}...{API_KEY[-5:] if API_KEY else 'None'}")
    print("="*50 + "\n")
    
    # Company name disambiguation
    company_disambiguation = {
        'boat': 'boAt Lifestyle',
        'bo at': 'boAt Lifestyle',
        'bo at lifestyle': 'boAt Lifestyle',
        'boat lifestyle': 'boAt Lifestyle',
        'micromax': 'Micromax Informatics',
        'sbi': 'State Bank of India',
        'tata': 'Tata Group',
        'reliance': 'Reliance Industries',
        'infosys': 'Infosys Limited'
    }
    
    normalized_name = company_name.lower().strip()
    if normalized_name in company_disambiguation:
        company_name = company_disambiguation[normalized_name]
        print(f"Disambiguated company name to: {company_name}")
    
    # Prepare the API request
    system_prompt = f"""
    You are a helpful assistant that returns company information in JSON format.
    Only respond with a valid JSON object, no other text or explanations.
    
    For the company "{company_name}", provide the most accurate and up-to-date information available.
    If the company name is ambiguous, focus on the most well-known company with that name.
    """
    
    user_prompt = f"""
    Return detailed information about {company_name} including contact information. Follow these instructions carefully:
    
    1. First, identify the correct company. If the name is ambiguous, choose the most prominent one.
    2. Search for the company's official website, phone numbers, and email addresses.
    3. Include all available contact information.
    4. For Indian companies, prioritize Indian contact numbers and addresses.
    
    Return the information in this exact JSON format:
    {{
        "company": {{
            "name": "Full official company name",
            "website": "Company website URL or null",
            "industry": "Primary industry or sector",
            "headquarters": "Headquarters location (city, country)",
            "founded": "Year founded or null",
            "founder": "Name of founder(s) or null",
            "description": "Brief description of the company's business"
        }},
        "executives": [
            {{"name": "Executive name", "role": "CEO/Founder/Other role"}}
        ],
        "contacts": {{
            "emails": ["official@example.com"],
            "phones": ["+91-XXXXXXXXXX"],
            "addresses": ["Full company address"]
        }},
        "social_media": {{
            "linkedin": "LinkedIn URL or null",
            "facebook": "Facebook page URL or null"
        }}
    }}
    """
    
    data = {
        "model": "sonar-pro",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.2,
        "max_tokens": 2000
    }
    
    try:
        # Make the API request
        print("Sending request to Perplexity API...")
        print(f"Request URL: {PPLX_URL}")
        print(f"Request Headers: {json.dumps(HEADERS, indent=2)}")
        print(f"Request Data: {json.dumps(data, indent=2)}")
        
        response = requests.post(
            PPLX_URL,
            headers=HEADERS,
            json=data,
            timeout=30
        )
        
        # Process the response
        print(f"\n=== API Response ===")
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("\nRaw API Response:")
            print("-" * 80)
            print(json.dumps(result, indent=2))
            print("-" * 80)
            
            # Extract and parse the content
            if 'choices' in result and len(result['choices']) > 0:
                message = result['choices'][0].get('message', {})
                content = message.get('content', '')
                
                print("\nExtracted Content:")
                print("-" * 80)
                print(content)
                print("-" * 80)
                
                # Try to parse the content as JSON
                try:
                    parsed = json.loads(content)
                    
                    # Ensure required fields exist
                    if 'company' not in parsed:
                        parsed['company'] = {}
                    if 'contacts' not in parsed:
                        parsed['contacts'] = {}
                    if 'executives' not in parsed:
                        parsed['executives'] = []
                    if 'social_media' not in parsed:
                        parsed['social_media'] = {}
                    
                    # Set default values if missing
                    company = parsed['company']
                    company['name'] = company.get('name', company_name)
                    
                    contacts = parsed['contacts']
                    if 'emails' not in contacts or not contacts['emails']:
                        contacts['emails'] = [f"info@{company_name.lower().replace(' ', '')}.com"]
                    if 'phones' not in contacts or not contacts['phones']:
                        contacts['phones'] = ["+1-800-XXX-XXXX"]
                    if 'addresses' not in contacts or not contacts['addresses']:
                        contacts['addresses'] = ["Address not available"]
                    
                    print("\nParsed Company Information:")
                    print("-" * 80)
                    print(json.dumps(parsed, indent=2))
                    print("-" * 80)
                    
                    return parsed
                    
                except json.JSONDecodeError as e:
                    print(f"Error parsing JSON content: {str(e)}")
                    print("Content appears to be malformed JSON.")
        
        # Print detailed error information
        print(f"\n=== Error Details ===")
        print(f"Status Code: {response.status_code}")
        try:
            error_response = response.json()
            print(f"Error Response: {json.dumps(error_response, indent=2)}")
        except:
            print(f"Response Text: {response.text[:500]}")
        
        # Default response if API call fails
        return {
            "company": {
                "name": company_name,
                "industry": "Unknown",
                "headquarters": "Unknown",
                "website": f"https://www.{company_name.lower().replace(' ', '')}.com",
                "founded": "Unknown",
                "founder": "Not specified",
                "description": f"Information about {company_name} could not be retrieved in the expected format."
            },
            "executives": [{"name": "Unknown", "role": "Unknown"}],
            "contacts": {
                "emails": [f"info@{company_name.lower().replace(' ', '')}.com"],
                "phones": ["+1-800-XXX-XXXX"],
                "addresses": ["Address not available"]
            },
            "social_media": {
                "linkedin": None,
                "twitter": None,
                "facebook": None
            }
        }
        
    except Exception as e:
        print(f"Error making request: {str(e)}")
        return {
            "company": {
                "name": company_name,
                "description": f"Error retrieving information: {str(e)}"
            },
            "contacts": {
                "emails": [f"info@{company_name.lower().replace(' ', '')}.com"],
                "phones": ["+1-800-XXX-XXXX"]
            }
        }

# Example usage
if __name__ == "__main__":
    # Test the function with a company name
    company_info = search_company("Apple")
    print("\nFinal Result:")
    print(json.dumps(company_info, indent=2))
