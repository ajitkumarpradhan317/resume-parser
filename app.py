import os
import uuid
from flask import Flask, jsonify, render_template, request
from werkzeug.utils import secure_filename

import db
from parser import parse_resume

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
ALLOWED = {".pdf", ".docx"}
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/api/upload")
def upload():
    files = request.files.getlist("resumes")
    if not files:
        return jsonify(error="No files uploaded"), 400
    results = []
    for f in files:
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in ALLOWED:
            results.append({"filename": f.filename, "error": "Only PDF/DOCX supported"})
            continue
        path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4().hex}_{secure_filename(f.filename)}")
        f.save(path)
        try:
            data = parse_resume(path)
            data["filename"] = f.filename
            cid = db.insert_candidate(data)
            results.append({"filename": f.filename, "id": cid, "name": data["name"]})
        except Exception as e:
            results.append({"filename": f.filename, "error": str(e)})
        finally:
            os.remove(path)
    return jsonify(results)


@app.get("/api/candidates")
def candidates():
    q = request.args.get("q", "").strip()
    skills = [s.strip() for s in request.args.get("skills", "").split(",") if s.strip()]
    rows = db.search_candidates(q, skills)
    return jsonify(rows)


@app.get("/api/candidates/<int:cid>")
def candidate(cid):
    row = db.get_candidate(cid)
    return (jsonify(row), 200) if row else (jsonify(error="Not found"), 404)


if __name__ == "__main__":
    db.init_db()
    app.run(debug=True)
