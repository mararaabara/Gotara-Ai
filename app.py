import os
import logging
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import pytesseract
from PIL import Image
import fitz  # PyMuPDF
from langdetect import detect, LangDetectException
import re
from functools import wraps
import requests
from bs4 import BeautifulSoup
import tempfile
from urllib.parse import urlparse
import csv
import json
from io import BytesIO, StringIO
from flask import send_file
import io
import csv
import json
# --- Logging ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Flask setup ---
load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "supersecretkey")

# --- Stats ---
stats_data = {'total_processed': 0, 'cleaned': 0, 'ignored': 0}

# --- Admin ---
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@gotara.ai")
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH", generate_password_hash("admin123"))
ADMIN_ROLE = os.getenv("ADMIN_ROLE", "Super Admin")

# --- Upload folder ---
UPLOAD_FOLDER = os.path.join(os.getcwd(), "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs("storage", exist_ok=True)
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "txt"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# --- Tesseract ---
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# --- Helpers ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def clean_text(text):
    return re.sub(r'\s+', ' ', text).strip()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_image(image_path):
    try:
        text = pytesseract.image_to_string(Image.open(image_path))
        return clean_text(text)
    except Exception as e:
        logger.error(f"OCR Error: {e}")
        return ""

def extract_text_from_pdf(file_path):
    try:
        text = ""
        doc = fitz.open(file_path)
        for page in doc:
            text += page.get_text()
        doc.close()
        return clean_text(text)
    except Exception as e:
        logger.error(f"PDF extraction error: {e}")
        return ""

def process_uploaded_file(file_path):
    ext = file_path.rsplit('.', 1)[1].lower()
    if ext in {"png", "jpg", "jpeg"}:
        return extract_text_from_image(file_path)
    elif ext == "pdf":
        return extract_text_from_pdf(file_path)
    elif ext == "txt":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return clean_text(f.read())
    return ""

def store_data(text, source="manual"):
    path = "storage/cleaned_texts.txt"
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"[{source}] {text}\n\n")

# --- URL fetch helper ---
REQUEST_TIMEOUT = 15
REQUEST_HEADERS = {"User-Agent": "GotaraAI/1.0 (+https://yourdomain.example)"}

def fetch_url_text(url):
    try:
        resp = requests.get(url, headers=REQUEST_HEADERS, timeout=REQUEST_TIMEOUT, stream=True)
    except Exception as e:
        logger.error(f"Request error fetching {url}: {e}")
        return None, "fetch_error"

    content_type = resp.headers.get("Content-Type", "").lower()
    if "application/pdf" in content_type or url.lower().endswith(".pdf"):
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmpf:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        tmpf.write(chunk)
                tmp_path = tmpf.name
            text = process_uploaded_file(tmp_path)
            os.remove(tmp_path)
            if text:
                return text, f"pdf:{urlparse(url).netloc}"
            return None, "pdf_processing_failed"
        except Exception as e:
            logger.error(f"Error downloading PDF {url}: {e}")
            return None, "pdf_download_failed"

    try:
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "form", "svg"]):
            tag.decompose()
        main = soup.find(["main", "article"])
        container = main if main else soup
        texts = container.stripped_strings
        full_text = clean_text(" ".join(texts))
        if not full_text or len(full_text) < 10:
            return None, "empty_or_short"
        return full_text, f"html:{urlparse(url).netloc}"
    except Exception as e:
        logger.error(f"Error parsing HTML from {url}: {e}")
        return None, "parse_error"

# --- Routes ---
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        pwd = request.form.get("password", "")
        if email == ADMIN_EMAIL and check_password_hash(ADMIN_PASSWORD_HASH, pwd):
            session["user"] = {"email": email, "role": ADMIN_ROLE}
            flash("Login successful!", "success")
            return redirect(url_for("feed_data"))
        else:
            error = "Invalid email or password."
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("home"))

@app.route('/feed_data', methods=['GET', 'POST'])
@login_required
def feed_data():
    global stats_data
    extracted_text = ""  # ✅ ensures the variable exists

    if request.method == 'POST':
        # Handle pasted text
        if 'plain_text' in request.form and request.form['plain_text'].strip():
            text = request.form['plain_text'].strip()
            extracted_text = clean_text(text)
            stats_data["total_processed"] += 1
            stats_data["cleaned"] += 1
            flash("✅ Text successfully processed!", "success")

        # Handle file upload
        elif 'file' in request.files and request.files['file'].filename != '':
            file = request.files['file']
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)

            # Extract from PDF or TXT or image
            if filename.lower().endswith('.pdf'):
                extracted_text = extract_text_from_pdf(file_path)
            elif filename.lower().endswith('.txt'):
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    extracted_text = f.read()
            else:
                extracted_text = extract_text_from_image(file_path)

            extracted_text = clean_text(extracted_text)
            stats_data["total_processed"] += 1
            stats_data["cleaned"] += 1
            flash("✅ File processed successfully!", "success")

        # Handle URL submission
        elif 'site_url' in request.form and request.form['site_url'].strip():
            url = request.form['site_url'].strip()
            extracted_text = extract_text_from_website(url) # type: ignore
            extracted_text = clean_text(extracted_text)
            stats_data["total_processed"] += 1
            stats_data["cleaned"] += 1
            flash("✅ Website text processed successfully!", "success")

        else:
            flash("⚠️ No valid input provided.", "warning")

    # ✅ Always defined now
    return render_template("feed_data.html", last_extracted=extracted_text)


@app.route('/review_progress')
@login_required
def review_progress():
    return render_template('review_progress.html', stats=stats_data)

@app.route('/get_stats')
@login_required
def get_stats():
    return jsonify(stats_data)

# --- Export cleaned data ---

@app.route('/export_data', methods=['POST'])
@login_required
def export_data():
    export_format = request.form.get('export_format', 'txt').lower()
    storage_file = "storage/cleaned_texts.txt"

    if not os.path.exists(storage_file):
        flash("⚠️ No cleaned data available to export.", "warning")
        return redirect(url_for('feed_data'))

    # Read the cleaned data
    with open(storage_file, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]

    # Convert and prepare file for download
    output = io.BytesIO()
    filename = f"cleaned_data.{export_format}"

    if export_format == "txt":
        output.write("\n".join(lines).encode('utf-8'))

    elif export_format == "csv":
        writer = csv.writer(io.TextIOWrapper(output, 'utf-8', newline=''))
        writer.writerow(["Cleaned Text"])
        for line in lines:
            writer.writerow([line])

    elif export_format == "json":
        json.dump({"cleaned_data": lines}, io.TextIOWrapper(output, 'utf-8'))

    else:
        flash("⚠️ Unsupported format selected.", "danger")
        return redirect(url_for('feed_data'))

    output.seek(0)
    return send_file(output, as_attachment=True, download_name=filename, mimetype="text/plain")


if __name__ == "__main__":
    app.run(debug=True)
