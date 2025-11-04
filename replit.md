# GotaraAI - Intelligent Language Data Cleaner

## Project Overview
GotaraAI is a Flask-based web application that automatically processes text data from multiple input formats (PDF, images, plain text) and filters content to accept only **Amharic (አማርኛ)** and **Afaan Oromo** languages. The application uses OCR technology, advanced language detection, and text normalization to prepare clean datasets for machine learning and NLP applications.

## Current Features
- ✅ Admin authentication with secure password hashing
- ✅ Multi-format file upload (PDF, PNG, JPG, TXT)
- ✅ Direct text input via paste functionality
- ✅ Tesseract OCR integration for image and PDF text extraction
- ✅ Advanced language detection using langdetect library and custom heuristics
- ✅ Automatic text cleaning and normalization
- ✅ Progress tracking dashboard with statistics
- ✅ Responsive Bootstrap 5 UI
- ✅ Session-based authentication system

## Project Structure
```
GotaraAI/
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── templates/                  # HTML templates
│   ├── base.html              # Base template with navbar
│   ├── home.html              # Landing page
│   ├── login.html             # Admin login page
│   ├── feed_data.html         # Data upload/input page
│   └── review_progress.html   # Statistics dashboard
├── static/
│   ├── css/
│   │   └── style.css          # Custom styling
│   └── uploads/               # Temporary file storage
└── storage/
    └── cleaned_texts.txt      # Stored cleaned data
```

## Technology Stack
- **Backend**: Flask 3.0.3
- **OCR Engine**: Tesseract OCR + pytesseract 0.3.10
- **Language Detection**: langdetect 1.0.9 + custom Ge'ez script detection
- **PDF Processing**: PyMuPDF (fitz) 1.23.26
- **Image Processing**: Pillow 10.4.0
- **Frontend**: Bootstrap 5.3.2 + Custom CSS
- **Authentication**: Werkzeug password hashing + Flask sessions

## Environment Variables
The following secrets are configured in Replit Secrets:
- `ADMIN_EMAIL` - Admin login email
- `ADMIN_PASSWORD_HASH` - Hashed admin password (use werkzeug.security.generate_password_hash)
- `ADMIN_ROLE` - Admin role designation (e.g., "Super Admin")
- `SECRET_KEY` - Flask session secret key

## Language Detection Logic
1. **Amharic Detection**: 
   - Checks for Ge'ez script (Unicode range U+1200–U+137F)
   - Falls back to langdetect library
   
2. **Afaan Oromo Detection**:
   - Uses langdetect library for "om" language code
   - Latin script based

3. **Rejection**: All other languages are ignored with a warning message

## How to Use
1. **Login**: Navigate to `/login` and use admin credentials
2. **Feed Data**: Upload files or paste text at `/feed_data`
3. **Review Progress**: Check statistics at `/review_progress`
4. **Access Data**: Cleaned text is stored in `storage/cleaned_texts.txt`

## Running the Application
The Flask server runs on port 5000:
```bash
python app.py
```
Or use the configured Replit workflow which starts automatically.

## Recent Changes (Nov 4, 2025)
- Initial project setup with Flask framework
- Implemented admin authentication system
- Created responsive UI with Bootstrap 5
- Integrated Tesseract OCR for PDF and image processing
- Added language detection with Amharic/Oromo filtering
- Implemented text cleaning and storage functionality
- Created progress tracking dashboard

## Future Enhancements (Next Phase)
1. **Database Integration**: 
   - Replace file-based storage with PostgreSQL
   - Track metadata (timestamp, source, language, etc.)
   
2. **Batch Processing**: 
   - Support multiple file uploads simultaneously
   - Background job processing
   
3. **Data Export**: 
   - CSV, JSON, and JSONL export formats
   - Train/dev/test split functionality
   
4. **Advanced Analytics**:
   - Word frequency analysis
   - Character count statistics
   - Language distribution charts
   
5. **User Management**:
   - Multiple admin levels
   - Regular user accounts with limited access

## User Preferences
- Language: English
- Framework: Flask (Python)
- UI: Bootstrap 5 with custom purple gradient theme
- Port: 5000 (required for Replit webview)

## Notes
- The application uses in-memory statistics (resets on restart)
- Uploaded files are temporarily stored and deleted after processing
- OCR accuracy depends on image quality
- Language detection requires minimum 3 characters of text
