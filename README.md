# Perplexity Business Assistant (Ready-to-run Docker project)

This project runs a small FastAPI backend that calls the Perplexity API to fetch structured
company information (company details, executives, contacts, sources) and a draft outreach email.
The same container serves a minimal frontend at the root URL.

## How to use

1. Copy the `.env.example` to `backend/.env` and set your Perplexity API key:
   ```
   cp backend/.env.example backend/.env
   # then edit backend/.env and replace with your key
   ```

2. From the project root (where `docker-compose.yml` is), run:
   ```
   docker compose up --build
   ```

3. Open your browser to: `http://localhost:8000/` and try a company name.

## Endpoints

- `GET /` - frontend page (index)
- `POST /find_company` - expects JSON `{"company_name":"..."}`
  Returns JSON with the Perplexity response parsed (or error information).

## Notes & limitations

- The project expects a valid Perplexity API key. Keep it secret.
- The backend instructs Perplexity to return strict JSON, but models may occasionally produce text that is not valid JSON. The app returns parsing errors in that case.
- This is a minimal example for development and testing. For production, consider:
  - Adding authentication and rate limiting
  - Better error handling and retries
  - Caching results to reduce API usage and latency
  - Storing logs and request traces

## Files included

- backend/app.py - FastAPI app
- backend/requirements.txt - Python dependencies
- backend/Dockerfile - builds the container
- backend/static/index.html - frontend
- backend/.env.example - template for API key
- docker-compose.yml
