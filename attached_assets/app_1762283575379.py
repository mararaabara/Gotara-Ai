import os, pathlib, uuid, io, sqlite3
from datetime import datetime
from urllib.parse import urlparse
from flask import Flask, render_template, request, redirect, url_for, session, send_file, flash
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

# Text extraction
from PyPDF2 import PdfReader
from PIL import Image
import pytesseract
import requests
from bs4 import BeautifulSoup
from langdetect import detect, DetectorFactory, LangDetectException
import re
import os
import io
import PyPDF2
import pytesseract
from PIL import Image
from langdetect import detect

# --- HELPER FUNCTIONS ---

def detect_language(text):
    """Detects the language of text (returns 'am' for Amharic, 'om' for Afan Oromo, or other codes)."""
    try:
        lang = detect(text)
        return lang
    except Exception:
        return "unknown"


def clean_text(text):
    """Basic cleaning — remove symbols, extra whitespace, etc."""
    cleaned = " ".join(text.split())
    return cleaned


def store_data(text):
    """Store accepted text to local file."""
    os.makedirs("storage", exist_ok=True)
    with open("storage/cleaned_texts.txt", "a", encoding="utf-8") as f:
        f.write(text + "\n")


def process_uploaded_file(uploaded_file):
    """Process uploaded files (PDF, image, or text). Detects language and stores valid content."""
    filename = uploaded_file.filename.lower()

    try:
        # --- Handle PDF ---
        if filename.endswith(".pdf"):
            reader = PyPDF2.PdfReader(uploaded_file)
            first_page = reader.pages[0]
            text = first_page.extract_text() or ""
            lang = detect_language(text)
            if lang in ["am", "om"]:
                cleaned = clean_text(text)
                store_data(cleaned)
                return f"✅ PDF accepted and stored ({lang.upper()})"
            else:
                return "⚠️ PDF ignored — not Amharic or Afan Oromo."

        # --- Handle Image (OCR) ---
        elif filename.endswith((".jpg", ".jpeg", ".png")):
            image = Image.open(uploaded_file)
            text = pytesseract.image_to_string(image)
            lang = detect_language(text)
            if lang in ["am", "om"]:
                cleaned = clean_text(text)
                store_data(cleaned)
                return f"✅ Image text accepted and stored ({lang.upper()})"
            else:
                return "⚠️ Image text ignored — not Amharic or Afan Oromo."

        # --- Handle Text File ---
        elif filename.endswith(".txt"):
            text = uploaded_file.read().decode("utf-8", errors="ignore")
            lang = detect_language(text)
            if lang in ["am", "om"]:
                cleaned = clean_text(text)
                store_data(cleaned)
                return f"✅ Text file accepted and stored ({lang.upper()})"
            else:
                return "⚠️ Text ignored — not Amharic or Afan Oromo."

        else:
            return "⚠️ Unsupported file type."

    except Exception as e:
        return f"❌ Error processing file: {e}"

DetectorFactory.seed = 0

# --- Paths ---
BASE_DIR = pathlib.Path(__file__).parent.resolve()
UPLOAD_DIR = BASE_DIR / "uploads"
PROCESSED_DIR = BASE_DIR / "processed"
DB_PATH = BASE_DIR / "metadata.db"

UPLOAD_DIR.mkdir(exist_ok=True)
PROCESSED_DIR.mkdir(exist_ok=True)

# --- Load env ---
load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or "fallback-dev-key"

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL")
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH")
ADMIN_ROLE = os.getenv("ADMIN_ROLE", "Super Admin")

ALLOWED_EXT = {".pdf", ".txt", ".csv", ".json", ".png", ".jpg", ".jpeg", ".gif"}

# --- DB setup ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS files (
        id TEXT PRIMARY KEY,
        filename TEXT,
        stored_path TEXT,
        language TEXT,
        status TEXT,
        records INTEGER,
        original_source TEXT,
        created_at TEXT
    )
    """)
    conn.commit(); conn.close()
init_db()

# --- Helpers ---
def allowed_file(filename):
    return pathlib.Path(filename).suffix.lower() in ALLOWED_EXT

def save_metadata(meta: dict):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
    INSERT INTO files (id, filename, stored_path, language, status, records, original_source, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (meta["id"], meta["filename"], meta["stored_path"], meta.get("language"), meta.get("status"),
          meta.get("records",0), meta.get("original_source"), meta.get("created_at")))
    conn.commit(); conn.close()

def get_stats():
    conn = sqlite3.connect(DB_PATH); c = conn.cursor()
    c.execute("SELECT COUNT(*), SUM(records) FROM files WHERE status='processed'")
    files_count, records_sum = c.fetchone()
    c.execute("SELECT language, COUNT(*) FROM files GROUP BY language")
    langs = {row[0]: row[1] for row in c.fetchall()}
    conn.close()
    return {"files": files_count or 0, "records": records_sum or 0, "languages": langs}

def clean_text(text): return re.sub(r'\s+', ' ', ''.join(ch for ch in text if ch.isprintable())).strip()
def scale_text(text, max_len=50000): return f"[LEN={len(text)}] "+text[:max_len]

def contains_geez(text): return bool(re.search(r'[\u1200-\u137F]', text))
COMMON_OROMO_WORDS = {"ani","si","isheen","isaan","naga","galatoomaa","dhugaa","akkam","maal","ta'uu","bara"}
def heuristic_is_oromo(text):
    tokens = set(re.findall(r"[a-zA-Z']{2,}", text.lower()))
    return len(tokens.intersection(COMMON_OROMO_WORDS))>=1

def detect_language(text):
    if contains_geez(text): return "am"
    try:
        lang = detect(text)
        if lang in {"am","om"}: return lang
    except LangDetectException: pass
    if heuristic_is_oromo(text): return "om"
    return "other"

def extract_text_from_pdf(path): 
    text=[]
    try:
        reader=PdfReader(path)
        for p in reader.pages: t=p.extract_text(); text.append(t if t else "")
    except: pass
    return "\n".join(text)

def extract_text_from_image(path):
    try: return pytesseract.image_to_string(Image.open(path))
    except: return ""

def extract_text_from_file(path):
    ext = pathlib.Path(path).suffix.lower()
    if ext==".pdf": return extract_text_from_pdf(path)
    elif ext in {".png",".jpg",".jpeg",".gif"}: return extract_text_from_image(path)
    else:
        for enc in ["utf-8","latin-1"]:
            try: 
                with open(path,"r",encoding=enc) as f: return f.read()
            except: continue
        return ""

def fetch_text_from_url(url):
    try:
        if not urlparse(url).scheme: url="http://"+url
        r=requests.get(url,timeout=8); r.raise_for_status()
        soup=BeautifulSoup(r.text,"html.parser")
        for s in soup(["script","style","noscript"]): s.decompose()
        return soup.get_text(separator=" ")
    except: return ""

def store_processed_text(orig_name,text,language,source):
    uid=str(uuid.uuid4()); out=PROCESSED_DIR/f"{uid}.txt"
    with open(out,"w",encoding="utf-8") as f: f.write(text)
    meta={"id":uid,"filename":orig_name,"stored_path":str(out),"language":language,"status":"processed",
          "records":len(text.splitlines()),"original_source":source,"created_at":datetime.utcnow().isoformat()}
    save_metadata(meta); return meta

def login_required(fn):
    from functools import wraps
    @wraps(fn)
    def wrapper(*a,**kw):
        if "user" not in session: return redirect(url_for("login"))
        return fn(*a,**kw)
    return wrapper

# --- Routes ---
@app.route("/")
def home(): return render_template("home.html")
@app.route("/login",methods=["GET","POST"])
def login():
    error=None
    if request.method=="POST":
        email=request.form.get("email","").strip(); pwd=request.form.get("password","")
        if email==ADMIN_EMAIL and check_password_hash(ADMIN_PASSWORD_HASH,pwd):
            session["user"]={"email":email,"role":ADMIN_ROLE}
            return redirect(url_for("profile"))
        else: error="Invalid email or password."
    return render_template("login.html",error=error)

@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("login"))
@app.route("/profile")
@login_required
def profile(): return render_template("profile.html",email=session["user"]["email"],role=session["user"]["role"])

@app.route("/feed_data", methods=["GET", "POST"])
def feed_data():
    message = None

    if request.method == "POST":
        # Handle plain text
        text = request.form.get("plain_text", "").strip()
        if text:
            lang = detect_language(text)
            if lang in ["am", "om"]:
                cleaned_text = clean_text(text)
                store_data(cleaned_text)
                message = f"✅ Accepted and stored ({lang.upper()}) text."
            else:
                message = "⚠️ Ignored — not Amharic or Afan Oromo."
        else:
            # Handle file upload
            uploaded_file = request.files.get("file")
            if uploaded_file and uploaded_file.filename:
                message = process_uploaded_file(uploaded_file)
            else:
                message = "No file or text input detected."

    return render_template("feed_data.html", message=message)

@app.route("/export")
@login_required
def export():
    conn=sqlite3.connect(DB_PATH); c=conn.cursor()
    c.execute("SELECT id, filename, stored_path, language, status, records, original_source, created_at FROM files")
    rows=c.fetchall(); conn.close()
    sio=io.StringIO(); sio.write("id,filename,stored_path,language,status,records,original_source,created_at\n")
    for r in rows: sio.write(",".join([str(x).replace(",",";") if x else "" for x in r])+"\n")
    sio.seek(0)
    return send_file(io.BytesIO(sio.getvalue().encode("utf-8")),mimetype="text/csv",as_attachment=True,download_name="metadata.csv")

@app.route("/review_progress")
@login_required
def review_progress():
    stats=get_stats()
    conn=sqlite3.connect(DB_PATH); c=conn.cursor()
    c.execute("SELECT id, filename, language, status, records, original_source, created_at FROM files ORDER BY created_at DESC LIMIT 50")
    recent=c.fetchall(); conn.close()
    return render_template("review_progress.html",stats=stats,recent=recent)

# --- Run ---
if __name__=="__main__": app.run(debug=True)
