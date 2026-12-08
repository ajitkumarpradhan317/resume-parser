# Automated Resume Parser

Extracts name, email, phone, skills and education from PDF/DOCX resumes
(spaCy + PDFPlumber), stores them in PostgreSQL, and exposes a searchable
Flask app + JSON API.

## Setup
```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
createdb resumes
cp .env.example .env      # edit DATABASE_URL
python app.py             # creates tables, runs on http://127.0.0.1:5000
```

## API
- `POST /api/upload` — multipart field `resumes` (multiple files)
- `GET  /api/candidates?q=keyword&skills=python,flask`
- `GET  /api/candidates/<id>`

## Extend
- Add more skills in `parser.py` (`SKILLS`) or load from a CSV.
- Train a custom spaCy NER model for better education/company extraction.
