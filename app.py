from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_cors import CORS
from test_company_search import search_company, search_companies_by_sector, search_companies_by_country, handle_chat_message
import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(env_path)

# Email configuration - with defaults for development
EMAIL_SENDER = os.getenv('EMAIL_SENDER', 'your-email@gmail.com')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD', 'your-app-password')
SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))

# Only raise error in production, allow empty in development
if os.environ.get('FLASK_ENV') == 'production' and (not EMAIL_SENDER or not EMAIL_PASSWORD):
    raise ValueError("Please set EMAIL_SENDER and EMAIL_PASSWORD environment variables in production")

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

@app.route('/')
def index():
    return render_template('chat.html')

@app.route('/test')
def test():
    return render_template('test_form.html')

def format_company_html(company_data, show_email_form=False):
    """Format company data as HTML with optional email form"""
    if not company_data or 'company' not in company_data:
        return "<div class='error'>No company data available</div>"
    
    company = company_data['company']
    company_name = company.get('name', 'Company')
    
    # Get primary email (first email if available)
    primary_email = None
    if 'contacts' in company_data and company_data['contacts'].get('emails'):
        primary_email = company_data['contacts']['emails'][0]
    
    html = f"""
    <div class='company-card'>
        <div class='flex justify-between items-center'>
            <h2>🏢 {company_name}</h2>
            <button onclick="showEmailForm('{company_name}', '{primary_email if primary_email else ''}')" 
                    class='bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 transition-colors'>
                ✉️ Email {company_name.split()[0]}
            </button>
        </div>
        <div class='divider'></div>
        
        <div class='section'>
            <h3>ℹ️ OVERVIEW</h3>
            <div class='info-grid'>
                <div class='info-item'><strong>Industry:</strong> {company.get('industry', 'N/A')}</div>
                <div class='info-item'><strong>Headquarters:</strong> {company.get('headquarters', 'N/A')}</div>
                <div class='info-item'><strong>Website:</strong> <a href='{company.get('website', '#')}' target='_blank'>{company.get('website', 'N/A')}</a></div>
                <div class='info-item'><strong>Founded:</strong> {company.get('founded', 'N/A')}</div>
                <div class='info-item'><strong>Founder:</strong> {company.get('founder', 'N/A')}</div>
            </div>
        </div>
        
        <!-- Email Form (initially hidden) -->
        <div id='emailFormContainer' class='mt-6 p-4 bg-gray-50 rounded-lg hidden'>
            <h3 class='text-lg font-semibold mb-3'>✉️ Draft Email</h3>
            <form id='emailForm' onsubmit='sendEmail(event)'>
                <input type='hidden' id='companyName' name='company_name' value='{company_name}'>
                
                <div class='mb-4'>
                    <label class='block text-sm font-medium text-gray-700 mb-1'>To:</label>
                    <input type='email' id='recipientEmail' name='recipient_email' 
                           value='{primary_email if primary_email else ''}'
                           class='w-full px-3 py-2 border rounded-md' 
                           placeholder='recipient@example.com' required>
                </div>
                
                <div class='mb-4'>
                    <label class='block text-sm font-medium text-gray-700 mb-1'>Subject:</label>
                    <input type='text' id='emailSubject' name='subject' 
                           value='Business Inquiry - {company_name}'
                           class='w-full px-3 py-2 border rounded-md' required>
                </div>
                
                <div class='mb-4'>
                    <label class='block text-sm font-medium text-gray-700 mb-1'>Message:</label>
                    <textarea id='emailMessage' name='message' rows='6' 
                              class='w-full px-3 py-2 border rounded-md' required>Dear {company_name} Team,

I hope this email finds you well. I am reaching out to discuss potential collaboration opportunities with {company_name}.

[Your message here]

Looking forward to your response.

Best regards,
[Your Name]
[Your Position]
[Your Contact Information]</textarea>
                </div>
                
                <div class='flex justify-end space-x-3'>
                    <button type='button' onclick='hideEmailForm()' 
                            class='px-4 py-2 border rounded-md hover:bg-gray-100'>
                        Cancel
                    </button>
                    <button type='submit' 
                            class='px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700'>
                        Send Email
                    </button>
                </div>
            </form>
        </div>
    """
    
    # Add description if available
    if company.get('description'):
        html += f"""
        <div class='section'>
            <h3>📝 DESCRIPTION</h3>
            <p>{company['description']}</p>
        </div>
        """
    
    # Add executives if available
    if company_data.get('executives'):
        html += """
        <div class='section'>
            <h3>👥 EXECUTIVE TEAM</h3>
            <div class='executives-grid'>
        """
        for exec_info in company_data['executives']:
            html += f"""
                <div class='executive'>
                    <div class='exec-name'>{exec_info.get('name', 'N/A')}</div>
                    <div class='exec-role'>{exec_info.get('role', 'N/A')}</div>
                </div>
            """
        html += """
            </div>
        </div>
        """
    
    # Add contact information if available
    if company_data.get('contacts'):
        contacts = company_data['contacts']
        html += """
        <div class='section'>
            <h3>📞 CONTACT INFORMATION</h3>
            <div class='contacts-grid'>
        """
        
        if contacts.get('emails'):
            html += f"""
                <div class='contact-item'>
                    <strong>Emails:</strong>
                    <div class='values'>{'<br>'.join(f'<a href="mailto:{email}">{email}</a>' for email in contacts['emails'])}</div>
                </div>
            """
            
        if contacts.get('phones'):
            html += f"""
                <div class='contact-item'>
                    <strong>Phones:</strong>
                    <div class='values'>{'<br>'.join(contacts['phones'])}</div>
                </div>
            """
            
        if contacts.get('addresses'):
            html += f"""
                <div class='contact-item'>
                    <strong>Addresses:</strong>
                    <div class='values'>{'<br>'.join(f'<div class="address">{addr}</div>' for addr in contacts['addresses'])}</div>
                </div>
            """
            
        html += """
            </div>
        </div>
        """
    
    # Add social media if available
    if company_data.get('social_media'):
        social = company_data['social_media']
        social_links = []
        
        for platform, url in social.items():
            if url and 'null' not in str(url).lower():
                social_links.append(f"<a href='{url}' target='_blank' class='social-link'>{platform.capitalize()}</a>")
        
        if social_links:
            html += f"""
            <div class='section'>
                <h3>🌐 SOCIAL MEDIA</h3>
                <div class='social-links'>{' '.join(social_links)}</div>
            </div>
            """
    
    html += """
    </div>
    <style>
        .company-card {
            max-width: 800px;
            margin: 20px auto;
            padding: 20px;
            background: white;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            font-family: Arial, sans-serif;
        }
        .divider {
            height: 2px;
            background: #f0f0f0;
            margin: 15px 0;
        }
        .section {
            margin: 20px 0;
        }
        h2, h3 {
            color: #333;
            margin: 0 0 10px 0;
        }
        .info-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 15px;
        }
        .info-item {
            padding: 10px;
            background: #f9f9f9;
            border-radius: 5px;
        }
        .executives-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 10px;
        }
        .executive {
            padding: 10px;
            background: #f5f7ff;
            border-radius: 5px;
            border-left: 3px solid #4a6cf7;
        }
        .exec-name {
            font-weight: bold;
            color: #333;
        }
        .exec-role {
            color: #666;
            font-size: 0.9em;
        }
        .contacts-grid {
            display: grid;
            gap: 15px;
        }
        .contact-item {
            padding: 10px;
            background: #f9f9f9;
            border-radius: 5px;
        }
        .values {
            margin-top: 5px;
            color: #444;
        }
        .address {
            margin-bottom: 5px;
        }
        .social-links {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
        }
        .social-link {
            display: inline-block;
            padding: 5px 15px;
            background: #4a6cf7;
            color: white;
            text-decoration: none;
            border-radius: 20px;
            font-size: 0.9em;
        }
        .social-link:hover {
            background: #3a5bd9;
        }
        a {
            color: #4a6cf7;
            text-decoration: none;
        }
        a:hover {
            text-decoration: underline;
        }
    </style>
    """
    return html

@app.route('/search')
def search_company_route():
    company_name = request.args.get('company_name', '').strip()
    if not company_name:
        return jsonify({'error': 'Company name is required'}), 400
    
    try:
        print(f"\n=== Searching for company: {company_name} ===")
        result = search_company(company_name)
        print(f"Search result: {result}")
        
        if not result:
            error_msg = f"No data found for company: {company_name}"
            print(error_msg)
            if request.headers.get('Accept') == 'application/json':
                return jsonify({'error': error_msg}), 404
            return f"<div class='error'>{error_msg}</div>"
        
        # Ensure the result is in the correct format
        if not isinstance(result, dict):
            result = {'company': {'name': company_name, 'description': 'No additional information available'},
                     'contacts': {},
                     'social_media': {},
                     'executives': []}
        
        # Return as JSON if requested with Accept: application/json
        if request.headers.get('Accept') == 'application/json':
            return jsonify(result)
            
        # Otherwise return as formatted HTML
        return format_company_html(result)
        
    except Exception as e:
        import traceback
        error_msg = f"Error searching for company: {str(e)}\n\n{traceback.format_exc()}"
        print(f"\n=== ERROR ===\n{error_msg}\n==========")
        
        if request.headers.get('Accept') == 'application/json':
            return jsonify({
                'error': 'An error occurred while searching for the company',
                'details': str(e)
            }), 500
            
        return f"""
        <div class='error'>
            <h3>Error searching for company: {company_name}</h3>
            <p>{str(e)}</p>
            <p>Please check the company name and try again.</p>
        </div>
        """

@app.route('/api/chat', methods=['POST', 'OPTIONS'])
def chat():
    if request.method == 'OPTIONS':
        # Handle preflight request
        response = jsonify({'status': 'success'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
        return response
        
    print("\n" + "="*50)
    print("=== DEBUG: Received chat request ===")
    print(f"Method: {request.method}")
    print(f"Headers: {dict(request.headers)}")
    print(f"Content-Type: {request.content_type}")
    print(f"Data: {request.data}")
    print("="*50 + "\n")
    
    try:
        data = request.get_json()
        print(f"Parsed JSON data: {data}")
        
        if not data:
            print("Error: No JSON data received")
            return jsonify({
                'error': 'No data received',
                'type': 'error',
                'details': 'Request body must contain JSON data'
            }), 400
            
        if 'message' not in data:
            print(f"Error: 'message' field missing in data: {data}")
            return jsonify({
                'error': 'Message is required',
                'type': 'error',
                'details': 'The request must include a \'message\' field'
            }), 400
            
        message = data.get('message', '').strip()
        print(f"Processing message: {message}")
        
        if not message:
            return jsonify({
                'error': 'Message cannot be empty',
                'type': 'error',
                'details': 'Message is empty after stripping whitespace'
            }), 400
        
        # Process the message and determine the intent
        try:
            # Check if this is a company search
            if any(phrase in message.lower() for phrase in ['tell me about', 'info on', 'information about', 'search for', 'look up', 'find']):
                # Extract company name from the message
                company_name = message
                for phrase in ['tell me about', 'info on', 'information about', 'search for', 'look up', 'find']:
                    if phrase in message.lower():
                        company_name = message.lower().split(phrase, 1)[1].strip()
                        break
                
                print(f"Detected company search for: {company_name}")
                # Search for the company
                company_data = search_company(company_name)
                if company_data:
                    # Format the company data as HTML
                    html_response = format_company_html(company_data)
                    return jsonify({
                        'response': html_response,
                        'type': 'html'
                    })
                else:
                    return jsonify({
                        'response': f"I couldn't find any information about {company_name}. Could you provide more details or try a different company name?",
                        'type': 'text'
                    })
            
            # For non-company search messages, use the existing chat handler
            response = handle_chat_message(message)
            print(f"Successfully processed message. Response: {response}")
            return jsonify(response)
            
        except Exception as e:
            print(f"Error processing message: {str(e)}")
            import traceback
            traceback.print_exc()
            return jsonify({
                'error': 'Failed to process message',
                'type': 'error',
                'details': str(e),
                'traceback': traceback.format_exc()
            }), 500
            
    except Exception as e:
        print(f"Unexpected error in chat endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Internal server error',
            'type': 'error',
            'details': 'An unexpected error occurred',
            'traceback': traceback.format_exc()
        }), 500

@app.route('/api/companies/sector/<sector>')
def companies_by_sector(sector):
    try:
        companies = search_companies_by_sector(sector)
        return jsonify({
            'type': 'company_list',
            'sector': sector,
            'companies': companies
        })
    except Exception as e:
        return jsonify({'error': str(e), 'type': 'error'}), 500

@app.route('/api/companies/country/<country>')
def companies_by_country(country):
    try:
        companies = search_companies_by_country(country)
        return jsonify({
            'type': 'company_list',
            'country': country,
            'companies': companies
        })
    except Exception as e:
        return jsonify({'error': str(e), 'type': 'error'}), 500

@app.route('/api/send-email', methods=['POST'])
def send_email():
    """Handle sending emails from the contact form"""
    print("\n=== Email Send Request Received ===")
    print(f"Request data: {request.data}")
    
    try:
        # Get JSON data from request
        if not request.is_json:
            print("Error: Request is not JSON")
            return jsonify({
                'success': False,
                'error': 'Request must be JSON',
                'received_content_type': request.content_type
            }), 400
        
        data = request.get_json()
        print(f"Parsed JSON data: {data}")
        
        # Validate required fields
        required_fields = ['recipient_email', 'subject', 'message']
        missing_fields = [field for field in required_fields if not data.get(field)]
        
        if missing_fields:
            error_msg = f'Missing required fields: {", ".join(missing_fields)}'
            print(f"Validation error: {error_msg}")
            return jsonify({
                'success': False,
                'error': error_msg,
                'missing_fields': missing_fields
            }), 400
        
        recipient_email = data['recipient_email']
        subject = data['subject']
        message = data['message']
        
        print(f"Sending email to: {recipient_email}")
        print(f"Subject: {subject}")
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = EMAIL_SENDER
        msg['To'] = recipient_email
        msg['Subject'] = subject
        
        # Add message body
        msg.attach(MIMEText(message, 'plain'))
        
        # Connect to SMTP server and send email
        print(f"Connecting to SMTP server: {SMTP_SERVER}:{SMTP_PORT}")
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=10) as server:
            print("Starting TLS...")
            server.starttls()
            print("Logging in...")
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            print("Sending message...")
            server.send_message(msg)
            print("Message sent successfully!")
        
        return jsonify({
            'success': True,
            'message': 'Email sent successfully!'
        })
        
    except smtplib.SMTPAuthenticationError as e:
        error_msg = "SMTP Authentication Error: Invalid email or password"
        print(f"{error_msg}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to authenticate with email server. Please check your email credentials.',
            'details': str(e)
        }), 401
        
    except smtplib.SMTPException as e:
        error_msg = f"SMTP Error: {str(e)}"
        print(error_msg)
        return jsonify({
            'success': False,
            'error': 'Failed to send email due to a server error.',
            'details': str(e)
        }), 500
        
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        print(error_msg)
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': 'An unexpected error occurred while sending the email.',
            'details': str(e)
        }), 500

# Add JavaScript for email functionality
EMAIL_JS = """
<script>
// Show the email form with pre-filled data
function showEmailForm(companyName, companyEmail) {
    console.log('showEmailForm called with:', companyName, companyEmail);
    const formContainer = document.getElementById('emailFormContainer');
    const recipientEmail = document.getElementById('recipientEmail');
    const emailSubject = document.getElementById('emailSubject');
    
    // Pre-fill the form
    if (companyEmail) {
        recipientEmail.value = companyEmail;
    }
    
    // Set a default subject
    const defaultSubject = `Business Inquiry - ${companyName}`;
    if (emailSubject) {
        emailSubject.value = defaultSubject;
    }
    
    // Show the form with animation
    if (formContainer) {
        formContainer.classList.remove('hidden');
        formContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        
        // Focus on the message field
        const messageField = formContainer.querySelector('textarea[name="message"]');
        if (messageField) {
            messageField.focus();
        }
    } else {
        console.error('Email form container not found');
    }
}

// Hide the email form
function hideEmailForm() {
    const formContainer = document.getElementById('emailFormContainer');
    if (formContainer) {
        formContainer.classList.add('hidden');
    }
}

// Handle form submission
async function sendEmail(event) {
    console.log('sendEmail called');
    event.preventDefault();
    
    const form = event.target;
    if (!form) {
        console.error('Form not found');
        return;
    }
    
    const formData = {
        recipient_email: form.querySelector('[name="recipient_email"]').value,
        subject: form.querySelector('[name="subject"]').value,
        message: form.querySelector('[name="message"]').value
    };
    
    console.log('Form data:', formData);
    
    const sendBtn = form.querySelector('button[type="submit"]');
    if (!sendBtn) {
        console.error('Submit button not found');
        return;
    }
    
    const originalBtnText = sendBtn.innerHTML;
    sendBtn.disabled = true;
    sendBtn.innerHTML = '<span class="spinner">⏳</span> Sending...';
    
    try {
        console.log('Sending request to /api/send-email');
        const response = await fetch('/api/send-email', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            },
            body: JSON.stringify(formData)
        });
        
        console.log('Response status:', response.status);
        const result = await response.json().catch(e => ({}));
        console.log('Response data:', result);
        
        if (response.ok && result.success) {
            alert('✅ Email sent successfully!');
            form.reset();
            hideEmailForm();
        } else {
            const errorMsg = result.error || 'Failed to send email. Please try again.';
            console.error('Error sending email:', errorMsg);
            alert(`❌ ${errorMsg}`);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('❌ Network error. Please check your connection and try again.');
    } finally {
        sendBtn.disabled = false;
        sendBtn.innerHTML = originalBtnText;
    }
}

// Add some styles for the email form
const emailStyles = document.createElement('style');
emailStyles.textContent = `
    #emailFormContainer {
        transition: all 0.3s ease;
        max-height: 0;
        overflow: hidden;
        opacity: 0;
    }
    #emailFormContainer:not(.hidden) {
        max-height: 1000px;
        opacity: 1;
    }
    .spinner {
        display: inline-block;
        animation: spin 1s linear infinite;
    }
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    #emailForm .error {
        color: #e53e3e;
        font-size: 0.875rem;
        margin-top: 0.25rem;
    }
`;
document.head.appendChild(emailStyles);
</script>
"""

def format_company_html(company_data, show_email_form=False):
    """Format company data as HTML with optional email form"""
    # Initialize html variable
    html = ""
    
    # Extract company info
    company = company_data.get('company', {})
    contacts = company_data.get('contacts', {})
    social_media = company_data.get('social_media', {})
    
    # Build the HTML
    html += f"""
    <div class='company-card'>
        <h2>{company.get('name', 'Company Name')}</h2>
        <div class='divider'></div>
        
        <div class='section'>
            <h3>📋 COMPANY OVERVIEW</h3>
            <p>{company.get('description', 'No description available')}</p>
            
            <div class='info-grid'>
                <div class='info-item'><strong>Industry:</strong> {company.get('industry', 'N/A')}</div>
                <div class='info-item'><strong>Headquarters:</strong> {company.get('headquarters', 'N/A')}</div>
                <div class='info-item'><strong>Founded:</strong> {company.get('founded', 'N/A')}</div>
                <div class='info-item'><strong>Website:</strong> <a href='{company.get('website', '#')}' target='_blank'>{company.get('website', 'N/A')}</a></div>
            </div>
        </div>
        
        <div class='divider'></div>
        
        <div class='section'>
            <h3>📞 CONTACT INFORMATION</h3>
            <div class='info-grid'>
                <div class='info-item'>
                    <strong>Email:</strong><br>
                    {', '.join(contacts.get('emails', ['N/A']))}
                </div>
                <div class='info-item'>
                    <strong>Phone:</strong><br>
                    {', '.join(contacts.get('phones', ['N/A']))}
                </div>
                <div class='info-item'>
                    <strong>Address:</strong><br>
                    {', '.join(contacts.get('addresses', ['N/A']))}
                </div>
            </div>
        </div>
        
        <div class='divider'></div>
        
        <div class='section'>
            <h3>👥 EXECUTIVE TEAM</h3>
            <div class='executives-grid'>
    """
    
    # Add executives
    for exec in company_data.get('executives', []):
        html += f"""
            <div class='executive'>
                <div class='exec-name'>{exec.get('name', 'N/A')}</div>
                <div class='exec-role'>{exec.get('role', 'N/A')}</div>
            </div>
        """
    
    # Add social media links
    social_links = []
    if social_media.get('linkedin'):
        social_links.append(f"<a href='{social_media['linkedin']}' class='social-link' target='_blank'>LinkedIn</a>")
    if social_media.get('twitter'):
        social_links.append(f"<a href='https://twitter.com/{social_media['twitter'].lstrip('@')}' class='social-link' target='_blank'>Twitter</a>")
    if social_media.get('facebook'):
        social_links.append(f"<a href='{social_media['facebook']}' class='social-link' target='_blank'>Facebook</a>")
    
    html += f"""
            </div>
        </div>
        
        <div class='section'>
            <h3>🌐 SOCIAL MEDIA</h3>
            <div class='social-links'>{' '.join(social_links) if social_links else 'No social media links available'}</div>
        </div>
    </div>
    """
    
    # Add email button and form
    company_email = contacts.get('emails', [''])[0]
    if company_email:
        # Escape single quotes in company name for JavaScript
        safe_company_name = company['name'].replace("'", "\\'")
        
        html += f"""
        <div class='mt-4 text-center'>
            <button onclick="showEmailForm('{safe_company_name}', '{company_email}')" 
                    class='bg-blue-500 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded'>
                ✉️ Email {company['name']}
            </button>
        </div>
        
        <div id='emailFormContainer' class='hidden mt-4 p-4 bg-gray-100 rounded-lg'>
            <h3 class='text-lg font-semibold mb-3'>📧 Send Email to {company['name']}</h3>
            <form id='emailForm' onsubmit='event.preventDefault(); sendEmail(event);'>
                <input type='hidden' id='recipientEmail' name='recipient_email' value='{company_email}'>
                
                <div class='mb-3'>
                    <label class='block text-gray-700 text-sm font-bold mb-1'>Subject:</label>
                    <input type='text' id='emailSubject' name='subject' 
                           class='shadow appearance-none border rounded w-full py-2 px-3 text-gray-700 leading-tight focus:outline-none focus:shadow-outline'
                           required>
                </div>
                
                <div class='mb-3'>
                    <label class='block text-gray-700 text-sm font-bold mb-1'>Your Message:</label>
                    <textarea name='message' rows='4' required
                              class='shadow appearance-none border rounded w-full py-2 px-3 text-gray-700 leading-tight focus:outline-none focus:shadow-outline'></textarea>
                </div>
                
                <div class='flex justify-end'>
                    <button type='button' onclick='hideEmailForm()' 
                            class='bg-gray-500 hover:bg-gray-700 text-white font-bold py-2 px-4 rounded mr-2'>
                        Cancel
                    </button>
                    <button type='submit' 
                            class='bg-green-600 hover:bg-green-700 text-white font-bold py-2 px-4 rounded'>
                        Send Email
                    </button>
                </div>
            </form>
        </div>
        """
    
    # Add the JavaScript at the end of the HTML
    html += EMAIL_JS
    
    return html

if __name__ == '__main__':
    app.run(debug=True, port=5000)
