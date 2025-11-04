# GotaraAI - Intelligent Language Data Cleaner

An intelligent Flask-based web application that automatically processes and filters text data to accept only **Amharic (አማርኛ)** and **Afaan Oromo** languages.

## Features

- 🔐 **Secure Admin Authentication** - Session-based login with hashed passwords
- 📄 **Multi-Format Support** - Upload PDF, images (PNG/JPG), or plain text files
- 🔍 **Smart Language Detection** - Automatic detection using langdetect + custom Ge'ez script detection
- ✨ **Text Cleaning** - Removes whitespace, normalizes text for ML/NLP applications
- 📊 **Progress Dashboard** - Real-time statistics on processed, cleaned, and ignored data
- 📱 **Responsive Design** - Beautiful Bootstrap 5 UI that works on all devices

## Quick Start

### Prerequisites
- Python 3.11+
- Tesseract OCR installed
- Environment secrets configured

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment secrets (in Replit Secrets):
```
ADMIN_EMAIL=admin@gotara.ai
ADMIN_PASSWORD_HASH=<generated hash>
ADMIN_ROLE=Super Admin
SECRET_KEY=<random secret key>
```

3. Run the application:
```bash
python app.py
```

The app will be available at `http://localhost:5000`

## Usage

1. **Login** - Navigate to `/login` and enter admin credentials
2. **Feed Data** - Upload files or paste text at `/feed_data`
3. **Review Progress** - Check processing statistics at `/review_progress`
4. **Access Data** - Cleaned text stored in `storage/cleaned_texts.txt`

## Language Detection

- **Amharic**: Detected via Ge'ez script (U+1200–U+137F) or langdetect library
- **Afaan Oromo**: Detected via langdetect library ("om" code)
- **Other Languages**: Automatically rejected with warning message

## Security Features

- Secure password hashing with Werkzeug
- Required SECRET_KEY (no insecure fallback)
- File size validation (10MB limit)
- Secure filename handling
- Session-based authentication
- Structured logging system

## File Structure

```
GotaraAI/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── templates/            # HTML templates
│   ├── base.html
│   ├── home.html
│   ├── login.html
│   ├── feed_data.html
│   └── review_progress.html
├── static/
│   ├── css/
│   │   └── style.css    # Custom styling
│   └── uploads/         # Temporary file storage
└── storage/
    └── cleaned_texts.txt # Stored cleaned data
```

## Technology Stack

- Flask 3.0.3
- Tesseract OCR + pytesseract
- PyMuPDF (PDF processing)
- Pillow (image processing)
- langdetect (language detection)
- Bootstrap 5 (UI framework)

## Future Enhancements

- PostgreSQL database integration
- Batch file processing
- CSV/JSON export functionality
- Advanced analytics and charts
- Multi-user support with role management

## License

MIT License - feel free to use and modify as needed.

## Support

For issues or questions, please contact the development team.
