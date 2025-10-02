import os
import re
import json
import requests
from dotenv import load_dotenv

# Load environment variables from the .env file in the current directory
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)

# Updated Perplexity API endpoint
PPLX_URL = "https://api.perplexity.ai/chat/completions"
API_KEY = os.getenv("PERPLEXITY_API_KEY")

if not API_KEY:
    raise ValueError("PERPLEXITY_API_KEY environment variable not set")

# Set up headers with the API key
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "accept": "application/json"
}

def search_company(company_name):
    print("\n" + "="*50)
    print(f"=== DEBUG: Searching for company: {company_name} ===")
    print(f"Using API Key: {API_KEY[:5]}...{API_KEY[-5:] if API_KEY else 'None'}")
    print("="*50 + "\n")
    
    # Special handling for known companies with common names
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
    
    # Check if the company name needs disambiguation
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
            "twitter": "Twitter handle or URL or null",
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
        response = requests.post(
            PPLX_URL,
            headers=HEADERS,
            json=data,
            timeout=30
        )
        
        # Process the response
        print(f"\n=== API Response ===")
        print(f"Status Code: {response.status_code}")
        print(f"Response Text: {response.text}")
        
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
        
        # If we get here, return a default response
        default_response = {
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
        
        print("\nUsing default response:")
        print("-" * 80)
        print(json.dumps(default_response, indent=2))
        print("-" * 80)
        
        return default_response
        
    except Exception as e:
        print(f"Error making request: {str(e)}")
        # Return a minimal default response on error
        return {
            "company": {
                "name": company_name,
                "description": f"Error retrieving information: {str(e)}",
                "founder": "Not specified"
            },
            "contacts": {
                "emails": [f"info@{company_name.lower().replace(' ', '')}.com"],
                "phones": ["+1-800-XXX-XXXX"]
            },
            "social_media": {
                "linkedin": None,
                "twitter": None,
                "facebook": None
            }
        }

def search_companies_by_sector(sector, country=None):
    """Search for companies by sector and optionally filter by country
    
    Args:
        sector (str): The industry sector to search for (e.g., 'healthcare', 'technology')
        country (str, optional): Country to filter companies by. If None, returns global companies.
    """
    print(f"Searching for companies in sector: {sector}")
    if country:
        print(f"Filtering by country: {country}")
    
    # Create a more robust and explicit prompt
    system_prompt = f"""
    You are an expert business research assistant. I need a list of companies in the {sector} sector.
    """
    
    # Add country filter if specified
    if country:
        system_prompt += f"\n    IMPORTANT: Only include companies that are headquartered in {country} or have significant operations there."
    
    # Add detailed instructions
    system_prompt += """
    
    INSTRUCTIONS:
    1. Research and return a list of relevant companies in this sector.
    2. For each company, provide the following details:
       - name: Full company name
       - headquarters: City and country of headquarters
       - description: Brief 1-2 sentence description
       - website: Official website URL if available
       - sector: Specific sub-sector or specialization
       - founded: Year founded (if known)
    
    REQUIREMENTS:
    - Return exactly 10 companies if possible
    - Include a mix of large, medium, and emerging companies
    - Ensure all companies are currently active and relevant
    - Verify all information is accurate and up-to-date
    
    RESPONSE FORMAT:
    [
      {
        "name": "Company Name",
        "headquarters": "City, Country",
        "description": "Brief description",
        "website": "https://example.com",
        "sector": "Specific sub-sector",
        "founded": 2000
      }
    ]
    
    Return ONLY the JSON array, with no other text or explanations.
    """
    
    # Set a more specific user prompt
    user_prompt = f"""
    Provide a list of top companies in the {sector} sector.
    {"Focus only on companies based in " + country + "." if country else ""}
    Include a diverse range of companies from different sub-sectors within {sector}.
    Ensure the information is accurate and up-to-date.
    """
    
    # Use the global headers constant
    headers = HEADERS
    
    # Define sector-specific examples for better context
    sector_examples = {
        'healthcare': """
        Here are some examples of healthcare companies to include:
        - Hospitals and healthcare providers (e.g., Mayo Clinic, Cleveland Clinic)
        - Pharmaceutical companies (e.g., Pfizer, Johnson & Johnson)
        - Medical device manufacturers (e.g., Medtronic, Stryker)
        - Health insurance providers (e.g., UnitedHealth Group, Anthem)
        - Biotechnology companies (e.g., Amgen, Gilead Sciences)
        """,
        'technology': """
        Here are some examples of technology companies to include:
        - Software companies (e.g., Microsoft, Adobe)
        - Hardware manufacturers (e.g., Apple, Dell)
        - Internet services (e.g., Google, Amazon Web Services)
        - Semiconductor companies (e.g., Intel, NVIDIA)
        - Social media platforms (e.g., Meta, Twitter)
        """
    }
    
    # Add sector-specific examples to the prompt if available
    sector_example = sector_examples.get(sector.lower(), "")
    
    # Prepare the API request data with enhanced parameters
    data = {
        "model": "sonar-pro",
        "messages": [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": user_prompt.strip()}
        ],
        "temperature": 0.2,  # Lower temperature for more focused results
        "max_tokens": 2000,  # Increased token limit for detailed responses
        "top_p": 0.9,
        "frequency_penalty": 0.1,
        "presence_penalty": 0.1
    }
    
    try:
        print("Sending request to Perplexity API...")
        response = requests.post(PPLX_URL, headers=headers, json=data, timeout=30)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            if 'choices' not in result or not result['choices']:
                print("Error: No choices in API response")
                return []
                
            content = result['choices'][0]['message']['content']
            print("Raw API response content:", content)
            
            try:
                # Clean the content to extract just the JSON array
                content = content.strip()
                
                # Handle different response formats
                if '```json' in content:
                    content = content.split('```json')[1].split('```')[0].strip()
                elif '```' in content:
                    content = content.split('```')[1].strip()
                
                # Parse the JSON
                parsed = json.loads(content)
                
                # Handle different response formats
                if isinstance(parsed, dict):
                    # If it's a single company object, wrap it in a list
                    if 'company' in parsed:
                        return [parsed['company']]
                    # If it's a list under a different key, return that
                    elif any(isinstance(parsed.get(k), list) for k in parsed):
                        for v in parsed.values():
                            if isinstance(v, list):
                                return v
                    # Otherwise wrap the whole dict in a list
                    return [parsed]
                elif isinstance(parsed, list):
                    return parsed
                else:
                    print(f"Unexpected response format: {type(parsed)}")
                    return []
                
            except json.JSONDecodeError as je:
                print(f"Failed to parse JSON response: {je}")
                print(f"Problematic content: {content}")
                # Try to extract JSON from malformed response
                try:
                    # Look for JSON-like patterns
                    import re
                    json_match = re.search(r'\[\s*\{.*\}\s*\]', content, re.DOTALL)
                    if json_match:
                        return json.loads(json_match.group(0))
                except Exception as e:
                    print(f"Failed to recover JSON from response: {e}")
                return []
                
        else:
            print(f"API Error {response.status_code}: {response.text}")
            return []
            
    except requests.exceptions.RequestException as re:
        print(f"Request failed: {str(re)}")
        return []
    except Exception as e:
        print(f"Unexpected error searching companies by sector: {str(e)}")
        import traceback
        traceback.print_exc()
        return []

def search_companies_by_country(country):
    """Search for companies by country"""
    print(f"Searching for companies in country: {country}")
    
    system_prompt = """
    You are a helpful assistant that returns company information in JSON format.
    Return a list of companies headquartered in the specified country with their basic information.
    Include as much detail as possible.
    """
    
    # Use the global headers constant
    headers = HEADERS
    
    data = {
        "model": "sonar-pro",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"""Return a list of top companies headquartered in {country}.
            For each company, include name, sector, and a brief description.
            Format the response as a JSON array of objects with these fields:
            - name: Company name
            - sector: Industry sector
            - description: Brief description of the company
            - website: Company website if available
            
            Return only the JSON array with no other text or explanations."""
            }
        ],
        "temperature": 0.3
    }
    
    try:
        response = requests.post(PPLX_URL, headers=headers, json=data, timeout=30)
        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message']['content']
            return json.loads(content)
    except Exception as e:
        print(f"Error searching companies by country: {str(e)}")
    
    return []

def format_company_list(search_results, user_query=''):
    """Extract and format company names from search results"""
    # Global tech companies list
    global_tech_companies = [
        'Microsoft', 'Apple', 'Google', 'Amazon', 'Meta (Facebook)',
        'Tesla', 'NVIDIA', 'Intel', 'Samsung', 'Oracle',
        'IBM', 'Cisco', 'Adobe', 'SAP', 'Salesforce'
    ]
    
    # Global companies by sector
    global_companies = {
        'tech': [
            'Microsoft', 'Apple', 'Google', 'Amazon', 'Meta (Facebook)',
            'Tesla', 'NVIDIA', 'Intel', 'Samsung', 'Oracle',
            'IBM', 'Cisco', 'Adobe', 'SAP', 'Salesforce'
        ],
        'sports': [
            'Nike', 'Adidas', 'Puma', 'Under Armour', 'Lululemon',
            'Anta Sports', 'Amer Sports', 'Decathlon', 'Asics', 'New Balance',
            'Ping An Insurance', 'VF Corporation', 'Columbia Sportswear', 'Skechers', 'Prada'
        ],
        'health': [
            'Johnson & Johnson', 'Pfizer', 'Roche', 'Novartis', 'Merck',
            'Abbott', 'Medtronic', 'AbbVie', 'Eli Lilly', 'Bristol-Myers Squibb'
        ],
        'finance': [
            'JPMorgan Chase', 'Bank of America', 'Citigroup', 'Wells Fargo', 'Goldman Sachs',
            'Morgan Stanley', 'BlackRock', 'HSBC', 'Barclays', 'Deutsche Bank'
        ],
        'automobile': [
            'Toyota', 'Volkswagen', 'Daimler', 'Ford', 'Honda',
            'General Motors', 'BMW', 'Hyundai', 'Nissan', 'Volvo'
        ]
    }
    
    # Known Indian companies by sector
    known_indian_companies = {
        'tech': [
            'Tata Consultancy Services', 'Infosys', 'Wipro', 'HCL Technologies',
            'Tech Mahindra', 'Oracle Financial Services', 'Mindtree', 'L&T Infotech',
            'Mphasis', 'Hexaware', 'Persistent Systems', 'Zoho', 'Freshworks'
        ],
        'sports': [
            'Nivia', 'Cosco', 'Sanspareils Greenlands (SG)', 'Yonex India', 'Slazenger India',
            'Nike India', 'Adidas India', 'Puma India', 'Decathlon India', 'Asics India'
        ],
        'health': [
            'Sun Pharmaceutical', 'Dr. Reddy\'s Laboratories', 'Cipla', 'Biocon',
            'Divis Laboratories', 'Lupin', 'Aurobindo Pharma', 'Apollo Hospitals',
            'Fortis Healthcare', 'Narayana Health', 'Max Healthcare', 'Manipal Hospitals'
        ],
        'finance': [
            'HDFC Bank', 'ICICI Bank', 'State Bank of India', 'Axis Bank',
            'Kotak Mahindra Bank', 'Bajaj Finance', 'HDFC Life', 'ICICI Prudential',
            'SBI Life Insurance', 'Bajaj Finserv'
        ],
        'automobile': [
            'Tata Motors', 'Mahindra & Mahindra', 'Maruti Suzuki', 'Bajaj Auto',
            'Hero MotoCorp', 'TVS Motor', 'Eicher Motors', 'Ashok Leyland'
        ]
    }
    
    # Check if the query is specifically about India/Indian companies
    query_lower = user_query.lower()
    is_india_specific = any(term in query_lower for term in ['india', 'indian', 'in india'])
    is_tech_specific = any(term in query_lower for term in ['tech', 'technology', 'software', 'IT'])
    
    # Check for sports-related queries
    is_sports_query = any(term in query_lower for term in ['sport', 'sports', 'athletic', 'sportswear', 'football', 'basketball', 'cricket'])
    
    # If it's a sports query, return global sports companies
    if is_sports_query and not is_india_specific:
        return global_companies.get('sports', [])[:10]
        
    # If it's a specific company query, return that company
    company_mappings = {
        'microsoft': 'Microsoft',
        'apple': 'Apple',
        'google': 'Google',
        'amazon': 'Amazon',
        'nike': 'Nike',
        'adidas': 'Adidas',
        'puma': 'Puma',
        'under armour': 'Under Armour',
        'lululemon': 'Lululemon',
        'asics': 'Asics',
        'new balance': 'New Balance',
        'decathlon': 'Decathlon'
    }
    
    # Check if any company name is in the query
    for company_key, company_name in company_mappings.items():
        if company_key in query_lower:
            return [company_name]
    
    # If it's a general tech query and not India-specific, return global tech companies
    if is_tech_specific and not is_india_specific:
        return global_companies.get('tech', [])[:10]
    
    # For India-specific or sector-specific queries, use the existing logic
    sector_keywords = {
        'tech': ['tech', 'software', 'IT', 'information technology', 'computer', 'microsoft', 'google', 'apple'],
        'sports': ['sport', 'sports', 'athletic', 'sportswear', 'football', 'basketball', 'cricket', 'nike', 'adidas', 'puma'],
        'health': ['health', 'pharma', 'medical', 'hospital', 'biotech', 'healthcare'],
        'finance': ['finance', 'bank', 'insurance', 'financial', 'investment', 'banking'],
        'automobile': ['auto', 'vehicle', 'motor', 'car', 'bike', 'truck', 'automotive']
    }
    
    # Search for sector keywords in all results with a scoring system
    sector_scores = {sector: 0 for sector in sector_keywords}
    
    # Also check the user query for sector keywords
    query_text = user_query.lower()
    for sector, keywords in sector_keywords.items():
        for keyword in keywords:
            if keyword in query_text:
                sector_scores[sector] += 2  # Higher weight for query matches
    
    # Then check all search results
    for result in search_results:
        text = (result.get('title', '') + ' ' + result.get('snippet', '')).lower()
        for sector, keywords in sector_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    sector_scores[sector] += 1
    
    # Find the sector with the highest score
    detected_sector = max(sector_scores.items(), key=lambda x: x[1])[0] if max(sector_scores.values()) > 0 else None
    
    # Return known companies for the detected sector, or all companies if no sector detected
    if detected_sector and detected_sector in known_indian_companies:
        return known_indian_companies[detected_sector][:10]
    
    # Default to global companies for general queries
    if is_tech_specific:
        return global_companies.get('tech', [])[:10]
    if is_sports_query:
        return global_companies.get('sports', [])[:10]
    
    # Fallback to all known Indian companies if no specific sector matches
    all_indian_companies = []
    for comp_list in known_indian_companies.values():
        all_indian_companies.extend(comp_list)
    
    return list(dict.fromkeys(all_indian_companies))[:10]  # Remove duplicates and return top 10

def get_company_details(company_name, search_results):
    """Extract detailed information about a company from search results"""
    # Database of known companies with accurate information
    known_companies = {
        # Global Sports Companies
        'nike': {
            'ceo': 'John Donahoe',
            'founded': '1964',
            'revenue': '$46.71 billion (2023)',
            'employees': '83,700',
            'headquarters': 'Beaverton, Oregon, USA',
            'industry': 'Sportswear, Athletic Shoes, Apparel',
            'website': 'https://www.nike.com',
            'email': 'investors@nike.com',
            'contact': '+1 503-671-6453'
        },
        'adidas': {
            'ceo': 'Bjørn Gulden',
            'founded': '1949',
            'revenue': '€22.51 billion (2023)',
            'employees': '59,533',
            'headquarters': 'Herzogenaurach, Germany',
            'industry': 'Sportswear, Footwear, Accessories',
            'website': 'https://www.adidas-group.com',
            'email': 'investors@adidas.com',
            'contact': '+49 9132 84-0'
        },
        'puma': {
            'ceo': 'Arne Freundt',
            'founded': '1948',
            'revenue': '€8.46 billion (2023)',
            'employees': '19,000+',
            'headquarters': 'Herzogenaurach, Germany',
            'industry': 'Sportswear, Footwear, Accessories',
            'website': 'https://about.puma.com',
            'email': 'investor-relations@puma.com',
            'contact': '+49 9132 81-0'
        },
        'under armour': {
            'ceo': 'Stephanie Linnartz',
            'founded': '1996',
            'revenue': '$5.9 billion (2023)',
            'employees': '15,500',
            'headquarters': 'Baltimore, Maryland, USA',
            'industry': 'Sportswear, Footwear, Accessories',
            'website': 'https://about.underarmour.com',
            'email': 'investor.relations@underarmour.com',
            'contact': '+1 410-454-6400'
        },
        'lululemon': {
            'ceo': 'Calvin McDonald',
            'founded': '1998',
            'revenue': '$8.11 billion (2023)',
            'employees': '32,000',
            'headquarters': 'Vancouver, British Columbia, Canada',
            'industry': 'Athletic Apparel, Accessories',
            'website': 'https://corporate.lululemon.com',
            'email': 'investor.relations@lululemon.com',
            'contact': '+1 604-732-6124'
        },
        'anta sports': {
            'ceo': 'Ding Shizhong',
            'founded': '1991',
            'revenue': '¥53.7 billion (2023)',
            'employees': '35,000+',
            'headquarters': 'Jinjiang, Fujian, China',
            'industry': 'Sportswear, Footwear, Accessories',
            'website': 'https://www.anta.com',
            'email': 'ir@anta.com.hk',
            'contact': '+86 595 8209 8888'
        },
        'asics': {
            'ceo': 'Koichiro Kodama',
            'founded': '1949',
            'revenue': '¥404.6 billion (2023)',
            'employees': '8,000+',
            'headquarters': 'Kobe, Hyogo, Japan',
            'industry': 'Sportswear, Footwear, Accessories',
            'website': 'https://www.asics.com',
            'email': 'info@asics.com',
            'contact': '+81 78-304-2000'
        },
        'new balance': {
            'ceo': 'Joe Preston',
            'founded': '1906',
            'revenue': '$5.3 billion (2023)',
            'employees': '7,000+',
            'headquarters': 'Boston, Massachusetts, USA',
            'industry': 'Sportswear, Footwear, Accessories',
            'website': 'https://www.newbalance.com',
            'email': 'consumer_relations@newbalance.com',
            'contact': '+1 800-253-7463'
        },
        'decathlon': {
            'ceo': 'Barbara Martin Coppola',
            'founded': '1976',
            'revenue': '€15.4 billion (2023)',
            'employees': '100,000+',
            'headquarters': 'Villeneuve-d\'Ascq, France',
            'industry': 'Sporting Goods, Equipment',
            'website': 'https://www.decathlon.com',
            'email': 'contact@decathlon.com',
            'contact': '+33 3 20 33 60 00'
        },
        # Global Tech Companies
        'microsoft': {
            'ceo': 'Satya Nadella',
            'founded': '1975',
            'revenue': '$211.9 billion (2023)',
            'employees': '221,000+',
            'headquarters': 'Redmond, Washington, USA',
            'industry': 'Technology',
            'website': 'https://www.microsoft.com',
            'email': 'investor@microsoft.com',
            'contact': '+1 (800) 642-7676'
        },
        'apple': {
            'ceo': 'Tim Cook',
            'founded': '1976',
            'revenue': '$394.3 billion (2023)',
            'employees': '164,000+',
            'headquarters': 'Cupertino, California, USA',
            'industry': 'Technology',
            'website': 'https://www.apple.com',
            'email': 'investor_relations@apple.com',
            'contact': '+1 (408) 996-1010'
        },
        'google': {
            'ceo': 'Sundar Pichai',
            'founded': '1998',
            'revenue': '$279.8 billion (2023)',
            'employees': '190,000+',
            'headquarters': 'Mountain View, California, USA',
            'industry': 'Technology',
            'website': 'https://about.google',
            'email': 'press@google.com',
            'contact': '+1 650-253-0000'
        },
        'amazon': {
            'ceo': 'Andy Jassy',
            'founded': '1994',
            'revenue': '$513.9 billion (2023)',
            'employees': '1,540,000+',
            'headquarters': 'Seattle, Washington, USA',
            'industry': 'E-commerce, Cloud Computing',
            'website': 'https://www.aboutamazon.com',
            'email': 'primary@amazon.com',
            'contact': '+1 206-266-1000'
        },
        'meta': {
            'ceo': 'Mark Zuckerberg',
            'founded': '2004',
            'revenue': '$116.6 billion (2023)',
            'employees': '86,482',
            'headquarters': 'Menlo Park, California, USA',
            'industry': 'Social Media, Technology',
            'website': 'https://about.meta.com',
            'email': 'press@fb.com',
            'contact': '+1 650-543-4800'
        },
        'tesla': {
            'ceo': 'Elon Musk',
            'founded': '2003',
            'revenue': '$96.8 billion (2023)',
            'employees': '127,855',
            'headquarters': 'Austin, Texas, USA',
            'industry': 'Automotive, Energy',
            'website': 'https://www.tesla.com',
            'email': 'investorrelations@tesla.com',
            'contact': '+1 888-518-3752'
        },
        'nvidia': {
            'ceo': 'Jensen Huang',
            'founded': '1993',
            'revenue': '$60.9 billion (2024)',
            'employees': '29,600',
            'headquarters': 'Santa Clara, California, USA',
            'industry': 'Semiconductors, AI',
            'website': 'https://www.nvidia.com',
            'email': 'investor-relations@nvidia.com',
            'contact': '+1 408-486-2000'
        },
        # Indian Tech Companies
        'tata consultancy services': {
            'ceo': 'K. Krithivasan',
            'founded': '1968',
            'revenue': '$27.9 billion (2023)',
            'employees': '616,171',
            'headquarters': 'Mumbai, Maharashtra',
            'industry': 'Information Technology',
            'website': 'https://www.tcs.com',
            'email': 'corporate.communications@tcs.com',
            'contact': '+91 22 6778 9999'
        },
        'infosys': {
            'ceo': 'Salil Parekh',
            'founded': '1981',
            'revenue': '$18.21 billion (2023)',
            'employees': '343,234',
            'headquarters': 'Bengaluru, Karnataka',
            'industry': 'Information Technology',
            'website': 'https://www.infosys.com',
            'email': 'connect@infosys.com',
            'contact': '+91 80 2852 0261'
        },
        'wipro': {
            'ceo': 'Thierry Delaporte',
            'founded': '1945',
            'revenue': '$11.16 billion (2023)',
            'employees': '244,707',
            'headquarters': 'Bengaluru, Karnataka',
            'industry': 'Information Technology',
            'website': 'https://www.wipro.com',
            'email': 'info@wipro.com',
            'contact': '+91 80 2844 0011'
        },
        # Healthcare Companies
        'sun pharmaceutical': {
            'ceo': 'Dilip Shanghvi',
            'founded': '1983',
            'revenue': '$5.4 billion (2023)',
            'employees': '37,771',
            'headquarters': 'Mumbai, Maharashtra',
            'industry': 'Pharmaceuticals',
            'website': 'https://www.sunpharma.com',
            'email': 'investors@sunpharma.com',
            'contact': '+91 22 4324 4324'
        },
        'dr. reddy\'s laboratories': {
            'ceo': 'Erez Israeli',
            'founded': '1984',
            'revenue': '$2.7 billion (2023)',
            'employees': '23,814',
            'headquarters': 'Hyderabad, Telangana',
            'industry': 'Pharmaceuticals',
            'website': 'https://www.drreddys.com',
            'email': 'investors@drreddys.com',
            'contact': '+91 40 4900 2123'
        },
        'apollo hospitals': {
            'ceo': 'Suneeta Reddy',
            'founded': '1983',
            'revenue': '$1.8 billion (2023)',
            'employees': '70,000+',
            'headquarters': 'Chennai, Tamil Nadu',
            'industry': 'Healthcare',
            'website': 'https://www.apollohospitals.com',
            'email': 'info@apollohospitals.com',
            'contact': '1860 500 1066'
        },
        # Finance Companies
        'hdfc bank': {
            'ceo': 'Sashidhar Jagdishan',
            'founded': '1994',
            'revenue': '$25.1 billion (2023)',
            'employees': '177,000+',
            'headquarters': 'Mumbai, Maharashtra',
            'industry': 'Banking',
            'website': 'https://www.hdfcbank.com',
            'email': 'support@hdfcbank.net',
            'contact': '1800 270 3333'
        },
        'icici bank': {
            'ceo': 'Sandeep Bakhshi',
            'founded': '1994',
            'revenue': '$21.9 billion (2023)',
            'employees': '149,000+',
            'headquarters': 'Mumbai, Maharashtra',
            'industry': 'Banking',
            'website': 'https://www.icicibank.com',
            'email': 'customer.care@icicibank.com',
            'contact': '1860 120 7777'
        },
        # Automobile Companies
        'tata motors': {
            'ceo': 'Marc Llistosella',
            'founded': '1945',
            'revenue': '$37.5 billion (2023)',
            'employees': '76,000+',
            'headquarters': 'Mumbai, Maharashtra',
            'industry': 'Automobile',
            'website': 'https://www.tatamotors.com',
            'email': 'customercare@tatamotors.com',
            'contact': '1800 209 8282'
        },
        'maruti suzuki': {
            'ceo': 'Hisashi Takeuchi',
            'founded': '1981',
            'revenue': '$13.2 billion (2023)',
            'employees': '40,000+',
            'headquarters': 'New Delhi',
            'industry': 'Automobile',
            'website': 'https://www.marutisuzuki.com',
            'email': 'nsc.care@maruti.co.in',
            'contact': '1800 102 1800'
        }
    }
    
    # Common company information patterns for extraction from search results
    ceo_patterns = [
        'ceo is', 'ceo,', 'chief executive officer',
        'led by', 'under the leadership of', 'run by', 'managing director', 'md & ceo'
    ]
    
    revenue_patterns = [
        'revenue of', 'revenue:', 'revenue was', 'revenue is', 'revenue usd',
        'annual revenue', 'revenue reached', 'reported revenue', 'revenue at', 'revenue stood at'
    ]
    
    founded_patterns = [
        'founded in', 'established in', 'founded', 'established',
        'started in', 'since', 'founded on', 'incorporated in', 'year of establishment'
    ]
    
    # Initialize with default values
    details = {
        'name': company_name,
        'industry': 'N/A',
        'headquarters': 'N/A',
        'website': 'N/A',
        'description': '',
        'founded': 'N/A',
        'ceo': 'N/A',
        'revenue': 'N/A',
        'employees': 'N/A',
        'contact': 'N/A',
        'email': 'N/A'
    }
    
    # Check if company is in our known database
    company_lower = company_name.lower()
    if company_lower in known_companies:
        details.update(known_companies[company_lower])
        return details
    
    # Try to find more details in search results
    for result in search_results:
        title = result.get('title', '').lower()
        snippet = result.get('snippet', '').lower()
        
        # Update description with the most relevant snippet
        if company_name.lower() in title and not details['description']:
            details['description'] = snippet.capitalize()
            
        # Extract CEO information
        if details['ceo'] == 'N/A':
            for pattern in ceo_patterns:
                if pattern in snippet:
                    try:
                        # Extract text after the pattern
                        ceo_text = snippet.split(pattern, 1)[1].strip()
                        # Clean up the text (take first 3 words at most)
                        ceo_name = ' '.join([w for w in ceo_text.split() if w.isalpha()][:3])
                        if ceo_name and len(ceo_name.split()) >= 2:  # At least first and last name
                            details['ceo'] = ceo_name.title()
                            break
                    except (IndexError, AttributeError):
                        continue
        
        # Extract founding year if not found in known data
        if details['founded'] == 'N/A':
            for pattern in founded_patterns:
                if pattern in snippet:
                    try:
                        # Look for years (4 digits) after the pattern
                        context = snippet.split(pattern, 1)[1][:100]  # Look at next 100 chars
                        years = re.findall(r'\b(19\d{2}|20[0-2]\d)\b', context)
                        if years:
                            details['founded'] = years[0]
                            break
                    except (IndexError, AttributeError):
                        continue
        
        # Extract revenue if not found in known data
        if details['revenue'] == 'N/A':
            for pattern in revenue_patterns:
                if pattern in snippet:
                    try:
                        # Look for currency amounts with optional text like 'billion'
                        context = snippet.split(pattern, 1)[1][:150]  # Look at next 150 chars
                        revenue_match = re.search(
                            r'([$₹]\s*\d+(?:[,\.]\d+)*\s*(?:million|billion|trillion|cr|cr\.|lakh|lac|L|Cr)?)',
                            context,
                            re.IGNORECASE
                        )
                        if revenue_match:
                            details['revenue'] = revenue_match.group(1).strip()
                            break
                    except (IndexError, AttributeError):
                        continue
        
        # Extract employee count if not found in known data
        if details['employees'] == 'N/A':
            # Look for employee count patterns
            employee_matches = [
                # Matches patterns like "X employees", "X+ employees", "X,XXX employees"
                r'(\d+[+\d,]*)\s*employees?',
                # Matches patterns like "employee strength of X"
                r'employee\s+strength\s+of\s+(\d+[+\d,]*)',
                # Matches patterns like "workforce of X"
                r'workforce\s+of\s+(\d+[+\d,]*)',
                # Matches patterns like "over X employees"
                r'over\s+(\d+[+\d,]*)\s+employees?'
            ]
            
            for pattern in employee_matches:
                try:
                    emp_match = re.search(pattern, snippet, re.IGNORECASE)
                    if emp_match:
                        details['employees'] = emp_match.group(1).strip()
                        break
                except (IndexError, AttributeError):
                    continue
        
        # Extract website if not found in known data
        if details['website'] == 'N/A':
            try:
                # Look for common website patterns in the snippet
                website_match = re.search(
                    r'(?:https?://|www\.)\S+\.[a-z]{2,}(?:\.in|\.com|\.[a-z]{2})[^\s\]\)"]*',
                    snippet
                )
                if website_match:
                    website = website_match.group(0)
                    if not website.startswith(('http://', 'https://')):
                        website = 'https://' + website
                    details['website'] = website
            except (IndexError, AttributeError):
                pass
    
    # Clean up the data before returning
    if details['employees'] != 'N/A' and details['employees'].isdigit():
        details['employees'] = f"{int(details['employees']):,}"
    
    if details['revenue'] != 'N/A' and details['revenue'].startswith('$'):
        details['revenue'] = f"${float(details['revenue'].replace('$', '').replace(',', '')):,.2f}"
    
    return details

def display_company_info(company_name, search_results):
    """Display formatted information about a company"""
    details = get_company_details(company_name, search_results)
    
    # Define box-drawing characters for better formatting
    HORIZONTAL = '═'
    VERTICAL = '║'
    TOP_LEFT = '╔'
    TOP_RIGHT = '╗'
    BOTTOM_LEFT = '╚'
    BOTTOM_RIGHT = '╝'
    
    # Format the header
    header = f"  {details['name'].upper()}  "
    header_line = HORIZONTAL * (len(header) + 4)
    
    print(f"\n{TOP_LEFT}{header_line}{TOP_RIGHT}")
    print(f"{VERTICAL}  {header}  {VERTICAL}")
    print(f"{BOTTOM_LEFT}{header_line}{BOTTOM_RIGHT}")
    
    # Function to print a section with title
    def print_section(title, items):
        print(f"\n{VERTICAL} {title.upper()}")
        print(f"{VERTICAL} {HORIZONTAL * (len(title) + 1)}")
        for item in items:
            print(f"{VERTICAL} • {item}")
    
    # Basic Information
    basic_info = [
        f"Industry: {details['industry']}",
        f"Headquarters: {details['headquarters']}",
        f"Founded: {details['founded']}",
        f"Website: {details['website']}"
    ]
    print_section("Company Overview", basic_info)
    
    # Leadership
    leadership = [
        f"CEO: {details['ceo']}"
    ]
    print_section("Leadership", leadership)
    
    # Financials
    financials = [
        f"Revenue: {details['revenue']}",
        f"Employees: {details['employees']}"
    ]
    print_section("Financials", financials)
    
    # Contact Information
    contact_info = [
        f"Email: {details['email']}",
        f"Phone: {details['contact']}"
    ]
    print_section("Contact", contact_info)
    
    # Description (if available)
    if details['description']:
        print_section("About", [details['description']])
    
    print(f"\n{'═' * 80}")
    print("💡 TIP: Try queries like 'Show me Tata Motors revenue' or 'Who is the CEO of Infosys?'")
    print("       You can also ask 'List top companies in [sector]' for sector-wise listings.")
    print(f"{'═' * 80}")

def get_company_ceo(company_name):
    """Get the CEO of a specific company"""
    try:
        # First check our known companies
        known_ceos = {
            'apple': 'Tim Cook',
            'microsoft': 'Satya Nadella',
            'google': 'Sundar Pichai',
            'amazon': 'Andy Jassy',
            'meta': 'Mark Zuckerberg',
            'tesla': 'Elon Musk',
            'nvidia': 'Jensen Huang',
            'nike': 'John Donahoe',
            'adidas': 'Bjørn Gulden',
            'puma': 'Arne Freundt'
        }
        
        company_lower = company_name.lower()
        for company, ceo in known_ceos.items():
            if company in company_lower:
                return ceo
        
        # If not found in known companies, search the web
        search_results = search_company(company_name)
        if search_results and 'executives' in search_results:
            for exec_info in search_results['executives']:
                if exec_info.get('role', '').lower() == 'ceo':
                    return exec_info['name']
        
        return "CEO information not found"
    except Exception as e:
        print(f"Error getting CEO: {str(e)}")
        return "Error retrieving CEO information"

def get_company_contact(company_name):
    """Get contact information for a specific company"""
    try:
        search_results = search_company(company_name)
        if not search_results:
            return "Contact information not found"
            
        contacts = search_results.get('contacts', {})
        if not contacts:
            return "Contact information not available"
            
        # Format the contact information
        contact_info = []
        if 'emails' in contacts and contacts['emails']:
            contact_info.append(f"Emails: {', '.join(contacts['emails'])}")
        if 'phones' in contacts and contacts['phones']:
            contact_info.append(f"Phones: {', '.join(contacts['phones'])}")
            
        return "\n".join(contact_info) if contact_info else "Contact information not available"
    except Exception as e:
        print(f"Error getting contact info: {str(e)}")
        return "Error retrieving contact information"

def handle_chat_message(message):
    """Process chat messages and determine the appropriate response"""
    print(f"\n{'='*80}")
    print(f"PROCESSING REQUEST: {message}")
    print(f"{'='*80}")
    
    # Check for CEO queries
    if 'ceo of ' in message.lower():
        company_name = message.lower().split('ceo of ')[1].strip()
        ceo = get_company_ceo(company_name)
        return {
            'intent': 'company_ceo',
            'parameters': {'company_name': company_name},
            'response_text': f"The CEO of {company_name} is {ceo}.",
            'search_results': []
        }
    
    # Check for contact information queries
    if any(term in message.lower() for term in ['contact', 'email', 'phone', 'number']) and ' of ' in message.lower():
        company_name = message.lower().split(' of ')[1].split('?')[0].strip()
        contact_info = get_company_contact(company_name)
        return {
            'intent': 'company_contact',
            'parameters': {'company_name': company_name},
            'response_text': f"Contact information for {company_name}:\n{contact_info}",
            'search_results': []
        }
    
    # Check for company info queries (e.g., "tell me about X", "info about X", "X company")
    company_phrases = ['tell me about', 'info about', 'information about', 'who is', 'what is']
    company_name = None
    for phrase in company_phrases:
        if phrase in message.lower():
            company_name = message.lower().split(phrase)[1].strip()
            break
    
    # If no phrase matched, check if it's a direct company name query
    if not company_name and len(message.split()) <= 3:  # Simple query like "Samsung" or "Microsoft"
        company_name = message.strip()
    
    if company_name:
        # Clean up the company name (remove question marks, etc.)
        company_name = company_name.replace('?', '').strip()
        
        # Search for the company
        company_info = search_company(company_name)
        
        if company_info:
            return {
                'intent': 'search_company',
                'parameters': {'company_name': company_name},
                'response_text': f"Here's information about {company_name}:",
                'search_results': [company_info] if isinstance(company_info, dict) else company_info,
                'raw_response': company_info
            }
        else:
            return {
                'intent': 'search_company',
                'parameters': {'company_name': company_name},
                'response_text': f"I couldn't find information about {company_name}. Could you please provide more details?",
                'search_results': []
            }
    
    # Use the default Sonar model from Perplexity
    model = "sonar"  # Default Perplexity model
    
    # Check for sector-specific queries first
    sector_keywords = {
        'healthcare': [
            'healthcare', 'health care', 'medical', 'pharmaceutical', 'hospital',
            'biotech', 'pharma', 'healthcare', 'healthcare', 'medical devices',
            'healthcare services', 'healthcare providers', 'healthcare systems',
            'healthcare technology', 'medical technology', 'health tech', 'medtech'
        ],
        'technology': ['technology', 'tech', 'software', 'hardware', 'IT', 'information technology'],
        'finance': ['finance', 'banking', 'investment', 'financial services', 'bank'],
        'manufacturing': ['manufacturing', 'production', 'factory', 'industrial'],
        'retail': ['retail', 'e-commerce', 'online shopping', 'ecommerce']
    }
    
    # Check for sector-specific queries
    message_lower = message.lower()
    detected_sector = None
    country = None
    
    # Check for country in the message
    country = None
    country_phrases = [
        ('india', 'India'), ('usa', 'USA'), ('uk', 'UK'), ('canada', 'Canada'),
        ('australia', 'Australia'), ('germany', 'Germany'), ('france', 'France'),
        ('china', 'China'), ('japan', 'Japan'), ('brazil', 'Brazil'), ('mexico', 'Mexico')
    ]
    
    for keyword, country_name in country_phrases:
        if f'in {keyword}' in message_lower or f'from {keyword}' in message_lower:
            country = country_name
            print(f"Detected country: {country}")
            break
    
    # Check for sector using more robust matching
    detected_sector = None
    max_matches = 0
    
    for sector, keywords in sector_keywords.items():
        matches = sum(1 for keyword in keywords if f' {keyword} ' in f' {message_lower} ')
        if matches > max_matches:
            max_matches = matches
            detected_sector = sector
    
    print(f"Detected sector: {detected_sector} (confidence: {max_matches} matches)")
    
    if detected_sector:
        print(f"Searching for {detected_sector} companies" + (f" in {country}" if country else ""))
        # Get the list of companies for the detected sector and country
        companies = search_companies_by_sector(detected_sector, country=country)
        
        # Format the response text with the list of companies
        if companies:
            company_list = '\n'.join([
                f"- {company.get('name', 'Unknown')} ({company.get('headquarters', 'Location not available')})" 
                for company in companies[:10]  # Show up to 10 companies
            ])
            location_text = f" in {country}" if country else ""
            response_text = f"Here are some top {detected_sector} companies{location_text}:\n{company_list}"
        else:
            response_text = f"I couldn't find any {detected_sector} companies at the moment. Please try again later or be more specific."
        
        return {
            'intent': 'list_companies_by_sector',
            'parameters': {'sector': detected_sector},
            'response_text': response_text,
            'search_results': companies,
            'raw_response': companies
        }
    
    system_prompt = """
    You are a helpful business assistant that helps users find company information.
    You MUST respond with a valid JSON object containing the following fields:
    - intent: One of "search_company", "list_companies_by_sector", "list_companies_by_country", or "unknown"
    - parameters: A JSON object containing relevant parameters based on the intent
    - response_text: A friendly response to the user
    
    Example responses:
    
    For company search:
    {
        "intent": "search_company",
        "parameters": {"company_name": "Microsoft"},
        "response_text": "I'll find information about Microsoft for you."
    }
    
    For sector search:
    {
        "intent": "list_companies_by_sector",
        "parameters": {"sector": "technology"},
        "response_text": "Here are some top technology companies:"
    }
    
    For country search:
    {
        "intent": "list_companies_by_country",
        "parameters": {"country": "United States"},
        "response_text": "Here are some top companies based in the United States:"
    }
    
    If the intent is not clear:
    {
        "intent": "unknown",
        "parameters": {},
        "response_text": "I'm not sure what you're looking for. Could you please provide more details?"
    }
    """
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    
    print(f"Using model: {model}")
    
    data = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"""
            Analyze this message and respond with a valid JSON object in this exact format:
            {{
                "intent": "search_company|list_companies_by_sector|list_companies_by_country|unknown",
                "parameters": {{"company_name": "..." OR "sector": "..." OR "country": "..."}},
                "response_text": "A friendly response..."
            }}
            
            Message: "{message}"
            
            Respond ONLY with a valid JSON object. Do not include any other text, markdown formatting, or code blocks.
            """
            }
        ],
        "temperature": 0.3,
        "max_tokens": 1000,
        "stream": False
    }
    
    try:
        print("Sending request to Perplexity API...")
        response = requests.post(PPLX_URL, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            
            if 'choices' not in result or not result['choices']:
                error_msg = "Invalid API response format - no choices in response"
                print(error_msg)
                raise ValueError(error_msg)
            
            # Get the content from the API response
            content = result['choices'][0]['message']['content']
            
            try:
                # Clean the content if it contains markdown code blocks
                content = content.strip()
                if '```json' in content:
                    content = content.split('```json')[1].split('```')[0].strip()
                elif '```' in content:
                    content = content.split('```')[1].split('```')[0].strip()
                
                # Remove any leading/trailing whitespace and newlines
                content = content.strip()
                
                # If the content is wrapped in triple backticks, remove them
                if content.startswith('```') and content.endswith('```'):
                    content = content[3:-3].strip()
                
                # Parse the JSON response
                response_data = json.loads(content)
                
                # Process based on intent
                intent = response_data.get('intent', 'unknown')
                
                if intent == 'list_companies_by_sector':
                    sector = response_data['parameters'].get('sector', '')
                    if sector:
                        companies = search_companies_by_sector(sector)
                        response_data['search_results'] = companies
                        # Enhance response text with company names
                        if companies:
                            company_names = [company.get('name', '') for company in companies[:5]]
                            response_data['response_text'] = f"Here are some top {sector} companies:\n" + "\n".join(f"- {name}" for name in company_names if name)
                
                elif intent == 'list_companies_by_country':
                    country = response_data['parameters'].get('country', '')
                    if country:
                        companies = search_companies_by_country(country)
                        response_data['search_results'] = companies
                        # Enhance response text with company names and sectors
                        if companies:
                            company_list = []
                            for company in companies[:5]:
                                name = company.get('name', '')
                                sector = company.get('sector', '')
                                if name:
                                    company_list.append(f"- {name}" + (f" ({sector})" if sector else ""))
                            response_data['response_text'] = f"Here are some top companies in {country}:\n" + "\n".join(company_list)
                
                elif intent == 'search_company':
                    company_name = response_data['parameters'].get('company_name', '')
                    if company_name:
                        search_results = search_company(company_name)
                        response_data['search_results'] = [search_results] if search_results else []
                        
                        # Format a nice response with key details
                        if search_results:
                            details = []
                            if 'company' in search_results:
                                company = search_results['company']
                                details.append(f"Name: {company.get('name', 'N/A')}")
                                if 'industry' in company and company['industry']:
                                    details.append(f"Industry: {company['industry']}")
                                if 'headquarters' in company and company['headquarters']:
                                    details.append(f"Headquarters: {company['headquarters']}")
                            
                            if 'executives' in search_results and search_results['executives']:
                                ceo = next((e for e in search_results['executives'] if e.get('role', '').lower() == 'ceo'), None)
                                if ceo:
                                    details.append(f"CEO: {ceo.get('name', 'N/A')}")
                            
                            if details:
                                response_data['response_text'] = "Here's what I found:\n" + "\n".join(details)
                
                return response_data
                
            except json.JSONDecodeError as je:
                print(f"Failed to parse JSON: {je}")
                print(f"Problematic content: {content}")
                
                # Try to recover JSON from the content
                import re
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    try:
                        response_data = json.loads(json_match.group(0))
                        print(f"Recovered JSON from response: {response_data}")
                        return response_data
                    except json.JSONDecodeError:
                        pass
                
                raise ValueError(f"Could not parse valid JSON from response: {content[:200]}...")
                
        else:
            error_msg = f"API Error {response.status_code}: {response.text}"
            print(error_msg)
            raise Exception(error_msg)
            
    except requests.exceptions.RequestException as re:
        print(f"Request failed: {str(re)}")
        raise Exception(f"Failed to connect to the API: {str(re)}")
        
    except json.JSONDecodeError as je:
        print(f"JSON decode error: {str(je)}")
        print(f"Problematic content: {content if 'content' in locals() else 'N/A'}")
        raise Exception("Failed to process the API response. Please try again.")
        
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise Exception("An unexpected error occurred while processing your request.")
    
    # Default fallback response
    return {
        "intent": "unknown",
        "parameters": {},
        "response_text": "I'm sorry, I encountered an error processing your request. Could you please try rephrasing or asking something else?"
    }

def display_company_history(company_name, search_results):
    """Display historical information about a company"""
    history = {
        'founding': 'N/A',
        'founders': 'N/A',
        'milestones': [],
        'acquisitions': 'N/A',
        'current_status': 'N/A'
    }
    
    # Extract history from search results
    for result in search_results:
        title = result.get('title', '').lower()
        snippet = result.get('snippet', '').lower()
        
        # Extract founding information
        if 'founded' in snippet and history['founding'] == 'N/A':
            try:
                # Look for years (4 digits) near 'founded'
                import re
                years = re.findall(r'\b(19\d{2}|20[0-2]\d)\b', 
                                 snippet[snippet.find('founded'):snippet.find('founded')+50])
                if years:
                    history['founding'] = years[0]
                    
                    # Try to get founders if mentioned nearby
                    founder_text = re.search(r'(?:by|founded by|started by) ([^.]+)', 
                                           snippet, re.IGNORECASE)
                    if founder_text:
                        history['founders'] = founder_text.group(1).title()
            except:
                pass
        
        # Extract milestones
        if 'milestone' in snippet or 'key event' in snippet:
            milestone = re.sub(r'\[\d+\]', '', snippet).strip()
            if milestone and len(milestone) > 30:  # Ensure it's substantial
                history['milestones'].append(milestone.capitalize())
    
    # Format history for display
    print("\n📜 COMPANY HISTORY:")
    if history['founding'] != 'N/A' or history['founders'] != 'N/A':
        print(f"• Founded: {history['founding']}" + 
              (f" by {history['founders']}" if history['founders'] != 'N/A' else ""))
    
    if history['milestones']:
        print("\n🏆 KEY MILESTONES:")
        for i, milestone in enumerate(history['milestones'][:3], 1):
            print(f"  {i}. {milestone}")

def display_search_results(response_data, user_query=''):
    """Display formatted search results to the user"""
    print("\n" + "="*80)
    print(f"🔍 {response_data.get('response_text', 'Here are the results:')}")
    print("="*80)
    
    # Handle list_companies_by_sector intent
    if response_data.get('intent') == 'list_companies_by_sector':
        sector = response_data.get('parameters', {}).get('sector', 'unknown')
        if sector:
            print(f"\n🔍 Searching for top {sector} companies...")
            companies = search_companies_by_sector(sector)
            if companies:
                print(f"\n🏢 TOP {sector.upper()} COMPANIES:")
                for i, company in enumerate(companies[:10], 1):  # Show top 10 companies
                    print(f"{i}. {company.get('name', 'Unknown')}")
                    print(f"   • Industry: {company.get('sector', 'N/A')}")
                    print(f"   • {company.get('description', 'No description available')}")
                    if 'website' in company and company['website']:
                        print(f"   • Website: {company['website']}")
                    print()  # Add space between companies
                return
            else:
                print(f"\n❌ No companies found in the {sector} sector.")
                return
    
    # Handle search_company intent
    if response_data.get('intent') == 'search_company' and 'raw_response' in response_data:
        parsed_data = response_data['raw_response']
        if isinstance(parsed_data, dict) and 'company' in parsed_data:
            company = parsed_data['company']
            print("\n" + "="*80)
            print(f"🏢 {company.get('name', 'Company')}")
            print("="*80)
            
            # Display company overview
            print("\nℹ️  OVERVIEW:")
            print(f"• Industry: {company.get('industry', 'N/A')}")
            print(f"• Headquarters: {company.get('headquarters', 'N/A')}")
            print(f"• Website: {company.get('website', 'N/A')}")
            print(f"• Founded: {company.get('founded', 'N/A')}")
            print(f"• Founder: {company.get('founder', 'N/A')}")
            
            # Display description
            if 'description' in company and company['description']:
                print(f"\n📝 DESCRIPTION:")
                print(company['description'])
            
            # Display executives if available
            if 'executives' in parsed_data and parsed_data['executives']:
                print("\n👥 EXECUTIVE TEAM:")
                for exec_info in parsed_data['executives']:
                    print(f"• {exec_info.get('name', 'N/A')} - {exec_info.get('role', 'N/A')}")
            
            # Display contact information if available
            if 'contacts' in parsed_data and parsed_data['contacts']:
                contacts = parsed_data['contacts']
                print("\n📞 CONTACT INFORMATION:")
                if 'emails' in contacts and contacts['emails']:
                    print(f"• Emails: {', '.join(contacts['emails'])}")
                if 'phones' in contacts and contacts['phones']:
                    print(f"• Phones: {', '.join(contacts['phones'])}")
                if 'addresses' in contacts and contacts['addresses']:
                    print("• Addresses:")
                    for addr in contacts['addresses']:
                        print(f"  - {addr}")
            
            # Display social media if available
            if 'social_media' in parsed_data and parsed_data['social_media']:
                social = parsed_data['social_media']
                print("\n🌐 SOCIAL MEDIA:")
                for platform, url in social.items():
                    if url and 'null' not in str(url).lower():
                        print(f"• {platform.capitalize()}: {url}")
            
            print("\n" + "="*80)
            return
    
    # Handle single company search (legacy format)
    if 'company' in response_data.get('parameters', {}) and 'search_results' in response_data and response_data['search_results']:
        # Display the parsed company information
        parsed_data = None
        try:
            # Try to get the parsed data from the response
            if 'choices' in response_data and response_data['choices']:
                content = response_data['choices'][0]['message']['content']
                if isinstance(content, str) and content.strip().startswith('{'):
                    parsed_data = json.loads(content)
        except Exception as e:
            print(f"Error parsing company data: {str(e)}")
        
        if parsed_data and 'company' in parsed_data:
            company = parsed_data['company']
            print("\n" + "="*80)
            print(f"🏢 {company.get('name', 'Company')}")
            print("="*80)
            
            # Display company overview
            print("\nℹ️  OVERVIEW:")
            print(f"• Industry: {company.get('industry', 'N/A')}")
            print(f"• Headquarters: {company.get('headquarters', 'N/A')}")
            print(f"• Website: {company.get('website', 'N/A')}")
            print(f"• Founded: {company.get('founded', 'N/A')}")
            print(f"• Founder: {company.get('founder', 'N/A')}")
            
            # Display description
            if 'description' in company and company['description']:
                print(f"\n📝 DESCRIPTION:")
                print(company['description'])
            
            # Display executives if available
            if 'executives' in parsed_data and parsed_data['executives']:
                print("\n👥 EXECUTIVE TEAM:")
                for exec_info in parsed_data['executives']:
                    print(f"• {exec_info.get('name', 'N/A')} - {exec_info.get('role', 'N/A')}")
            
            # Display contact information if available
            if 'contacts' in parsed_data and parsed_data['contacts']:
                contacts = parsed_data['contacts']
                print("\n📞 CONTACT INFORMATION:")
                if 'emails' in contacts and contacts['emails']:
                    print(f"• Emails: {', '.join(contacts['emails'])}")
                if 'phones' in contacts and contacts['phones']:
                    print(f"• Phones: {', '.join(contacts['phones'])}")
                if 'addresses' in contacts and contacts['addresses']:
                    print("• Addresses:")
                    for addr in contacts['addresses']:
                        print(f"  - {addr}")
            
            # Display social media if available
            if 'social_media' in parsed_data and parsed_data['social_media']:
                social = parsed_data['social_media']
                print("\n🌐 SOCIAL MEDIA:")
                for platform, url in social.items():
                    if url and 'null' not in str(url).lower():
                        print(f"• {platform.capitalize()}: {url}")
            
            print("\n" + "="*80)
            return
    
    # Handle general search results (fallback)
    if 'search_results' in response_data and response_data['search_results']:
        companies = format_company_list(response_data['search_results'], user_query)
        
        if companies:
            # Detect sector from query and results
            query_lower = user_query.lower()
            sector_keywords = {
                'tech': ['tech', 'software', 'IT', 'information technology', 'computer'],
                'health': ['health', 'pharma', 'medical', 'hospital', 'biotech'],
                'finance': ['finance', 'bank', 'insurance', 'financial', 'investment'],
                'automobile': ['auto', 'vehicle', 'motor', 'car', 'bike']
            }
            
            # Check query for sector keywords
            detected_sectors = []
            for sector, keywords in sector_keywords.items():
                if any(keyword in query_lower for keyword in keywords):
                    detected_sectors.append(sector)
            
            # Show sector information if detected
            if detected_sectors:
                sector_display = ", ".join(s.capitalize() for s in detected_sectors)
                print(f"\n📊 DETECTED SECTOR(S): {sector_display}")
            
            # Show all companies
            print("\n🏢 TOP COMPANIES:")
            for i, company in enumerate(companies, 1):
                print(f"{i}. {company}")
            
            # Show detailed info for each company
            print("\n" + "="*80)
            print("📊 DETAILED COMPANY PROFILES")
            print("="*80)
            
            for i, company in enumerate(companies[:5], 1):  # Limit to top 5 for brevity
                print(f"\n{'='*60}")
                print(f"COMPANY {i}: {company.upper()}")
                print(f"{'='*60}")
                
                # Display basic info
                details = get_company_details(company, response_data['search_results'])
                
                print("\nℹ️  OVERVIEW:")
                print(f"• Industry: {details['industry']}")
                print(f"• Headquarters: {details['headquarters']}")
                print(f"• Website: {details['website']}")
                
                # Display company history
                display_company_history(company, response_data['search_results'])
                
                # Show key metrics
                print("\n📈 KEY METRICS:")
                print(f"• CEO: {details['ceo']}")
                print(f"• Revenue: {details['revenue']}")
                print(f"• Employees: {details['employees']}")
                
                # Add a separator between companies
                if i < min(5, len(companies)):  # Don't add after the last company
                    print("\n" + "-"*60)
    
    # Display citations if available
    if 'citations' in response_data and response_data['citations']:
        print("\n📚 SOURCES:")
        for i, source in enumerate(response_data['citations'][:3], 1):
            print(f"{i}. {source}")
    
    print("\n💡 TIP: You can ask for more details about any company!")


def interactive_chat():
    """Run an interactive chat session"""
    print("\n" + "="*80)
    print("🤖 BUSINESS ASSISTANT - Type 'exit' to quit")
    print("="*80)
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            if user_input.lower() in ['exit', 'quit', 'bye']:
                print("\n👋 Goodbye! Have a great day!")
                break
                
            if not user_input:
                continue
                
            response = handle_chat_message(user_input)
            display_search_results(response, user_input)
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {str(e)}")
            print("Please try again or type 'exit' to quit.")

if __name__ == "__main__":
    # Run in interactive mode
    interactive_chat()
