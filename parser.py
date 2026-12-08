"""Resume text extraction + information extraction (spaCy)."""
import re
import pdfplumber
import spacy
from docx import Document
from spacy.matcher import PhraseMatcher

nlp = spacy.load("en_core_web_sm")

SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "sql",
    "postgresql", "mysql", "mongodb", "redis", "flask", "django", "fastapi", "react",
    "node.js", "html", "css", "docker", "kubernetes", "aws", "azure", "gcp", "git",
    "linux", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "spacy",
    "nlp", "machine learning", "deep learning", "data analysis", "rest api",
    "ci/cd", "agile", "excel", "tableau", "power bi",
]
_matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
_matcher.add("SKILL", [nlp.make_doc(s) for s in SKILLS])

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(\+?\d{1,3}[\s.-]?)?(\(?\d{3,5}\)?[\s.-]?)\d{3,4}[\s.-]?\d{3,4}")
# Case-sensitive abbreviations (so "be", "ma", "ba" in normal sentences don't match)
DEGREE_ABBR_RE = re.compile(
    r"\b(?:B\.?Tech|M\.?Tech|B\.?Sc|M\.?Sc|BCA|MCA|MBA|Ph\.?D|BS|MS|B\.E\.?|M\.E\.?|B\.A\.|M\.A\.)(?=[\s,.)]|$)"
)
# Case-insensitive full words, only in a degree context ("Scrum Master", "Associate Engineer" won't match)
DEGREE_WORD_RE = re.compile(
    r"\b(?:bachelor|master)(?:'?s)?\s+(?:of|in|degree)\b|\bdoctorate\b|\bdiploma\b|\bassociate(?:'?s)?\s+(?:of|degree)\b",
    re.I,
)


def extract_text(path: str) -> str:
    if path.lower().endswith(".pdf"):
        with pdfplumber.open(path) as pdf:
            return "\n".join((p.extract_text() or "") for p in pdf.pages)
    if path.lower().endswith(".docx"):
        doc = Document(path)
        parts = [p.text for p in doc.paragraphs]
        for t in doc.tables:
            for row in t.rows:
                parts.extend(c.text for c in row.cells)
        return "\n".join(parts)
    raise ValueError("Unsupported file type (use PDF or DOCX)")


def _name(text: str, doc) -> str | None:
    head = text[:300]
    for ent in nlp(head).ents:
        if ent.label_ == "PERSON" and 1 < len(ent.text.split()) <= 4:
            return ent.text.strip()
    # fallback: first short, alphabetic line
    for line in text.splitlines()[:5]:
        line = line.strip()
        if line and re.fullmatch(r"[A-Za-z .'-]{3,40}", line):
            return line.title()
    return None


def _skills(doc) -> list[str]:
    found = {doc[s:e].text.lower() for _, s, e in _matcher(doc)}
    return sorted(found)


def _education(text: str) -> list[str]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    out = []
    for l in lines:
        if DEGREE_ABBR_RE.search(l) or DEGREE_WORD_RE.search(l) or re.search(r"\b(university|college|institute|school)\b", l, re.I):
            if 5 < len(l) < 200 and l not in out:
                out.append(l)
    return out[:6]


def parse_resume(path: str) -> dict:
    text = extract_text(path).replace("\x00", "")
    doc = nlp(text)
    email = EMAIL_RE.search(text)
    phone = PHONE_RE.search(text)
    return {
        "name": _name(text, doc),
        "email": email.group(0) if email else None,
        "phone": phone.group(0).strip() if phone else None,
        "skills": _skills(doc),
        "education": _education(text),
        "raw_text": text,
    }
