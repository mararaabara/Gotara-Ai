import os
import re
import logging
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
import pytesseract
from PIL import Image
import fitz
from langdetect import detect, LangDetectException

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("SECRET_KEY environment variable must be set")
app.secret_key = SECRET_KEY

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL")
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH")
ADMIN_ROLE = os.getenv("ADMIN_ROLE", "Super Admin")

UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg'}
MAX_FILE_SIZE = 10 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs('storage', exist_ok=True)

pytesseract.pytesseract.tesseract_cmd = "/usr/bin/tesseract"

stats_data = {
    'total_processed': 0,
    'cleaned': 0,
    'ignored': 0
}

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def contains_geez(text):
    return bool(re.search(r'[\u1200-\u137F]', text))

def detect_language(text):
    if not text or len(text.strip()) < 3:
        return "unknown"
    
    if contains_geez(text):
        return "am"
    
    try:
        lang = detect(text)
        if lang in ["am", "om"]:
            return lang
    except LangDetectException:
        pass
    
    return "other"

def clean_text(text):
    cleaned = re.sub(r'\s+', ' ', text)
    return cleaned.strip()

def store_data(text, language):
    with open("storage/cleaned_texts.txt", "a", encoding="utf-8") as f:
        f.write(f"[{language.upper()}] {text}\n\n")

def extract_text_from_pdf(file_path):
    text = ""
    try:
        doc = fitz.open(file_path)
        for page in doc:
            page_text = page.get_text() if hasattr(page, 'get_text') else ""
            text += page_text
        doc.close()
    except Exception as e:
        logger.error(f"PDF extraction error: {e}")
        raise
    return text

def extract_text_from_image(file_path):
    try:
        img = Image.open(file_path)
        text = pytesseract.image_to_string(img)
        return text
    except Exception as e:
        logger.error(f"Image extraction error: {e}")
        raise

def check_file_size(file):
    file.seek(0, 2)
    size = file.tell()
    file.seek(0)
    return size <= MAX_FILE_SIZE

def process_uploaded_file(file_path, filename):
    ext = filename.rsplit('.', 1)[1].lower()
    
    try:
        if ext == 'pdf':
            text = extract_text_from_pdf(file_path)
        elif ext in ['png', 'jpg', 'jpeg']:
            text = extract_text_from_image(file_path)
        elif ext == 'txt':
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        else:
            return None, "Unsupported file type"
        
        if not text or len(text.strip()) < 3:
            return None, "No text could be extracted from the file"
        
        lang = detect_language(text)
        return text, lang
    except Exception as e:
        logger.error(f"Error processing file {filename}: {e}")
        return None, f"Error processing file: {str(e)}"

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        if email == ADMIN_EMAIL and ADMIN_PASSWORD_HASH and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session['user'] = {
                'email': email,
                'role': ADMIN_ROLE
            }
            flash('Login successful!', 'success')
            return redirect(url_for('feed_data'))
        else:
            flash('Invalid email or password.', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

@app.route('/feed_data', methods=['GET', 'POST'])
@login_required
def feed_data():
    if request.method == 'POST':
        stats_data['total_processed'] += 1
        
        plain_text = request.form.get('plain_text', '').strip()
        
        if plain_text:
            lang = detect_language(plain_text)
            if lang in ['am', 'om']:
                cleaned = clean_text(plain_text)
                store_data(cleaned, lang)
                stats_data['cleaned'] += 1
                flash(f'✅ Text accepted and stored ({lang.upper()})!', 'success')
            else:
                stats_data['ignored'] += 1
                flash('⚠️ Text ignored — not Amharic or Afaan Oromo.', 'warning')
        else:
            file = request.files.get('file')
            if file and file.filename:
                if not allowed_file(file.filename):
                    stats_data['ignored'] += 1
                    flash('❌ Invalid file type. Please upload PDF, image, or text files only.', 'danger')
                elif not check_file_size(file):
                    stats_data['ignored'] += 1
                    flash('❌ File too large. Maximum size is 10MB.', 'danger')
                else:
                    filename = secure_filename(file.filename)
                    file_path = os.path.join(UPLOAD_FOLDER, filename)
                    file.save(file_path)
                    
                    text, lang = process_uploaded_file(file_path, filename)
                    
                    if text and lang in ['am', 'om']:
                        cleaned = clean_text(text)
                        store_data(cleaned, lang)
                        stats_data['cleaned'] += 1
                        flash(f'✅ File accepted and stored ({lang.upper()})!', 'success')
                    elif text:
                        stats_data['ignored'] += 1
                        flash('⚠️ File ignored — not Amharic or Afaan Oromo.', 'warning')
                    else:
                        stats_data['ignored'] += 1
                        flash(f'❌ Error: {lang}', 'danger')
                    
                    try:
                        os.remove(file_path)
                    except Exception as e:
                        logger.warning(f"Could not remove temporary file {file_path}: {e}")
            else:
                stats_data['total_processed'] -= 1
                flash('⚠️ No file or text input detected.', 'warning')
    
    return render_template('feed_data.html')

@app.route('/review_progress')
@login_required
def review_progress():
    return render_template('review_progress.html', stats=stats_data)

if __name__ == '__main__':
    debug_mode = os.getenv('FLASK_ENV') == 'development'
    app.run(host='0.0.0.0', port=5000, debug=debug_mode)
