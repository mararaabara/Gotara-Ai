from flask import Flask, render_template, request, redirect, url_for, session, send_file, flash, jsonify
from werkzeug.utils import secure_filename
from pdf2image import convert_from_path
import pytesseract
from PIL import Image
import os, io, csv, json

app = Flask(__name__)
app.secret_key = "your_secret_key_here"

# --- Upload folder setup ---
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# --- Authentication decorator ---
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user" not in session:
            flash("Please login first!", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

# --- Storage containers ---
cleaned_data_am = []
cleaned_data_om = []

# --- Utility functions ---
def clean_text(text):
    text = text.replace("\n", " ").replace("\r", " ")
    text = " ".join(text.split())
    return text.strip()

def detect_language(text):
    if any("\u1200" <= ch <= "\u137F" for ch in text):
        return "Amharic"
    elif any("a" <= ch.lower() <= "z" for ch in text):
        return "Oromo"
    else:
        return "Unknown"

def store_data(text, lang):
    if lang == "Amharic":
        cleaned_data_am.append(text)
    elif lang == "Oromo":
        cleaned_data_om.append(text)
    else:
        cleaned_data_am.append(text)  # fallback

# --- Routes ---
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        if email == "admin@gotara.ai" and password == "mnbvcxz":
            session["user"] = {"email": email}
            flash("Login successful!", "success")
            return redirect(url_for("feed_data"))
        else:
            flash("Invalid credentials!", "danger")

    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    session.pop("user", None)
    flash("Logged out successfully!", "success")
    return redirect(url_for("login"))

@app.route("/feed_data", methods=["GET", "POST"])
@login_required
def feed_data():
    global cleaned_data_am, cleaned_data_om
    extracted_text = ""

    if request.method == "POST":
        uploaded_file = request.files.get("file")
        input_text = request.form.get("text_input", "")

        if input_text:
            extracted_text = input_text
        elif uploaded_file:
            filename = secure_filename(uploaded_file.filename)
            file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            uploaded_file.save(file_path)

            if filename.lower().endswith(".pdf"):
                images = convert_from_path(file_path)
                for img in images:
                    extracted_text += pytesseract.image_to_string(img, lang="amh+eng")
            elif filename.lower().endswith((".png", ".jpg", ".jpeg")):
                image = Image.open(file_path)
                extracted_text = pytesseract.image_to_string(image, lang="amh+eng")
            elif filename.lower().endswith(".txt"):
                with open(file_path, "r", encoding="utf-8") as f:
                    extracted_text = f.read()
            else:
                flash("Unsupported file format", "danger")

        if extracted_text.strip():
            cleaned = clean_text(extracted_text)
            lang = detect_language(cleaned)
            store_data(cleaned, lang)
            flash(f"✅ Data extracted and cleaned for {lang}.", "success")
        else:
            flash("⚠️ No valid text extracted.", "warning")

    return render_template("feed_data.html",
                           cleaned_data_am=cleaned_data_am,
                           cleaned_data_om=cleaned_data_om)

@app.route("/export_data", methods=["POST"])
@login_required
def export_data():
    export_format = request.form.get("export_format")
    lang = request.form.get("language")
    data = []

    if lang == "Amharic":
        data = cleaned_data_am
    elif lang == "Oromo":
        data = cleaned_data_om
    else:
        data = cleaned_data_am + cleaned_data_om

    output = io.BytesIO()

    if export_format == "txt":
        output.write("\n\n".join(data).encode("utf-8"))
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="cleaned_data.txt", mimetype="text/plain")
    elif export_format == "csv":
        writer = csv.writer(io.TextIOWrapper(output, encoding="utf-8", newline=""))
        writer.writerow(["Language", "Cleaned_Text"])
        for text in data:
            writer.writerow([detect_language(text), text])
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="cleaned_data.csv", mimetype="text/csv")
    elif export_format == "json":
        json.dump({"Amharic": cleaned_data_am, "Oromo": cleaned_data_om}, io.TextIOWrapper(output, encoding="utf-8"))
        output.seek(0)
        return send_file(output, as_attachment=True, download_name="cleaned_data.json", mimetype="application/json")
    else:
        flash("Invalid export format selected", "danger")
        return redirect(url_for("feed_data"))

@app.route("/review_progress")
@login_required
def review_progress():
    stats = {
        "total_processed": len(cleaned_data_am) + len(cleaned_data_om),
        "cleaned": len(cleaned_data_am) + len(cleaned_data_om),
        "ignored": 0
    }
    return render_template("review_progress.html", stats=stats)

@app.route("/get_stats")
@login_required
def get_stats():
    stats = {
        "total_processed": len(cleaned_data_am) + len(cleaned_data_om),
        "cleaned": len(cleaned_data_am) + len(cleaned_data_om),
        "ignored": 0
    }
    return jsonify(stats)

# --- Run app ---
if __name__ == "__main__":
    app.run(debug=True)
