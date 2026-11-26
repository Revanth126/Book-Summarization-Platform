# AI Summarizer — Book Summarization Platform

An AI-powered book and text summarization platform built with **Flask**, **MySQL**, and **Hugging Face Transformers** (`facebook/bart-large-cnn`). It supports multi-format document ingestion, web article scraping, cloud storage integration, interactive mindmaps, automated quiz generation, multi-format exports, and a full-featured admin dashboard.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation & Setup](#installation--setup)
- [Environment Variables](#environment-variables)
- [Running the Application](#running-the-application)
- [API & Route Overview](#api--route-overview)
- [Security & Caching](#security--caching)

---

## Features

### 1. AI-Powered Summarization
- **BART Transformer Pipeline**: Uses `facebook/bart-large-cnn` (`model.py`) with automatic CUDA GPU acceleration when available and CPU fallback.
- **Chunking & Parallel Processing**: Cleans raw text, splits content into sentence-aware chunks (50–500 words), and summarizes chunks concurrently using `ThreadPoolExecutor`.
- **Configurable Summary Lengths**:
  - `brief` (100–150 words)
  - `standard` (200–300 words)
  - `detailed` (400–500 words)
- **Async Progress & Cancellation**: Background task execution with live status polling (`/summarize/status/<task_id>`) and cancellation (`/summarize/cancel/<task_id>`).

### 2. Multi-Source Content Ingestion
- **Direct Text Input**: Paste or type text directly (validated up to 50,000 characters).
- **File Upload** (`utils/file_handler.py`): Extracts text from `.txt`, `.pdf` (`PyPDF2`), `.docx` (`python-docx`), and `.rtf` (`striprtf`) files up to **10 MB**.
- **Web URL Scraping** (`utils/url_scraper.py`): Extracts main article content from web pages using `requests` and `BeautifulSoup4` with SSRF protection blocking localhost/private addresses.
- **Cloud Storage Integration** (`utils/cloud_storage.py`): OAuth 2.0 integration with **Google Drive**, **Dropbox**, and **OneDrive** to browse/import files and save summaries directly to connected cloud accounts.

### 3. Interactive Mindmaps
- **Automatic Generation**: Converts summary sentences into hierarchical mindmap structures (`generate_mindmap_data`).
- **Customization & Editing**: Supports multiple layouts, predefined and custom color schemes, interactive node editing, and saving.
- **Sharing & Export**: Generate revocable public share links (`/shared/mindmap/<token>`) and export mindmaps.

### 4. Quiz Generation & Assessment
- **Customizable Quizzes**: Generate quizzes from any summary with configurable question counts (`5`, `10`, `15`, `20`), difficulty (`easy`, `medium`, `hard`), and types (`multiple_choice`, `true_false`, `fill_blank`).
- **Question Editing & History**: Edit generated questions, view edit history, and revert to original versions.
- **Quiz Taking & Sharing**: Take quizzes with instant scoring and explanations, track attempt history, and share quizzes publicly via token links (`/shared/quiz/<token>`) with anonymous attempt analytics.

### 5. Library Organization, Search & Export
- **Organization**: Manage books, categories, tags, and favorite summaries.
- **Search & Filtering**: Search across content with search history tracking and filter books by category, tags, or metadata.
- **Multi-Format Export** (`utils/export_handler.py`): Export summaries with metadata headers/footers to **PDF** (`ReportLab`), **DOCX** (`python-docx`), **Markdown** (`.md`), and **Plain Text** (`.txt`).

### 6. User Profiles & Accessibility
- **Authentication & Profiles**: Role-based access (`user` and `admin`), profile picture upload, bio, theme preference (`dark`/`light`), font size settings, password change, and token-based password reset.
- **Responsive & Accessible UI**: Dedicated accessibility styles/scripts (`static/css/accessibility.css`, `static/js/accessibility.js`), keyboard shortcuts (`keyboard-shortcuts.js`), and mobile/tablet layouts.

### 7. Admin Dashboard
- **Usage Analytics**: Interactive Chart.js visualizations for user growth, daily summaries, and most active users across `7d`, `30d`, `90d`, and `all` time ranges, with CSV export.
- **User Management**: View user details, edit accounts, activate/deactivate users, reset passwords, soft/hard delete, and execute bulk actions.
- **Content Moderation**: Review, flag, unflag, or remove user-generated content.
- **System Health & Cache Control**: Monitor database health/statistics, error rates, response times (`psutil`), and inspect/clear/warm the cache.
- **Activity Logs & Settings**: Search/export audit logs and manage, export, or import system settings.

---

## Tech Stack

- **Backend**: Python, Flask 3.0.0, Flask-WTF (CSRF), Flask-Limiter (Rate Limiting)
- **AI / ML**: Hugging Face `transformers` (`facebook/bart-large-cnn`), PyTorch
- **Database**: MySQL (`mysql-connector-python`)
- **Caching**: Redis (preferred) with automatic in-memory LRU/TTL fallback
- **File & Web Processing**: `PyPDF2`, `python-docx`, `striprtf`, `reportlab`, `beautifulsoup4`, `requests`, `lxml`
- **Security**: `bleach` HTML sanitization, custom input validation (`utils/validation.py`), SHA-256 password hashing, security headers
- **Frontend**: Vanilla JavaScript modules, HTML5/CSS3 templates (Jinja2), Chart.js (admin analytics)
- **Testing**: `pytest`, `pytest-cov`, `selenium`

---

## Project Structure

```text
Book-Summarization-Platform/
├── app.py                      # Main Flask application, routes, auth, and background tasks
├── Database.py                 # MySQL connection, schema initialization (init_db), and queries
├── model.py                    # BART summarization pipeline, text chunking, and mindmap data
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── utils/
│   ├── cache.py                # Redis & in-memory caching layer with TTL and stats
│   ├── cloud_storage.py        # OAuth & file operations for Google Drive, Dropbox, OneDrive
│   ├── export_handler.py       # Export summaries to PDF, DOCX, TXT, and Markdown
│   ├── file_handler.py         # Text extraction & validation for TXT, PDF, DOCX, RTF
│   ├── url_scraper.py          # Web article scraping with BeautifulSoup4 & URL validation
│   └── validation.py           # Email, password, text, file, and XSS/SQLi input validation
├── templates/
│   ├── role.html               # Landing / role selection page
│   ├── user_login.html         # User login & registration
│   ├── admin_login.html        # Admin login & registration
│   ├── user_dashboard.html     # Main user workspace (summarizer, library, mindmaps, quizzes)
│   ├── admin_dashboard.html    # Admin analytics, user/content/health/settings management
│   ├── profile.html            # User profile & preferences
│   ├── reset_password.html     # Password reset page
│   ├── quiz_take.html          # Interactive quiz interface
│   ├── quiz_results.html       # Quiz score & answer breakdown
│   ├── quiz_history.html       # Past quiz attempts
│   ├── shared_mindmap.html     # Public shared mindmap view
│   ├── cloud_success.html      # OAuth connection success page
│   ├── cloud_error.html        # OAuth connection error page
│   ├── session_check.html      # Session diagnostic view
│   └── error.html              # Error page
└── static/
    ├── style.css               # Main application styles
    ├── css/accessibility.css   # Accessibility enhancements
    └── js/                     # Modular frontend scripts (API, chat, mindmap, upload, theme, etc.)
```

---

## Prerequisites

- **Python** 3.9+
- **MySQL** Server (running locally or accessible remotely)
- **Redis** *(optional)* — used for caching and rate-limit storage if `REDIS_URL` is configured; falls back to in-memory storage automatically
- **PyTorch / CUDA** *(optional)* — GPU acceleration is used automatically if CUDA is available

---

## Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd Book-Summarization-Platform
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Create the MySQL database**:
   ```sql
   CREATE DATABASE summarizer CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
   > Core tables (`users`, `categories`, `tags`, `books`, `book_tags`, `raw_texts`, `summaries`, `favorites`, `user_profiles`, etc.) are created via `init_db()` in `Database.py`.

5. **Configure environment variables**:
   Copy `.env.example` to `.env` and update the values:
   ```bash
   cp .env.example .env
   ```

---

## Environment Variables

| Variable | Description | Default / Example |
| :--- | :--- | :--- |
| `SECRET_KEY` | Flask session & CSRF secret key | `your-secret-key-change-this` |
| `ADMIN_CODE` | Registration code required for `/create_admin` | `20246934` |
| `DB_HOST` | MySQL host | `localhost` |
| `DB_USER` | MySQL username | `root` |
| `DB_PASSWORD` | MySQL password | *(empty)* |
| `DB_NAME` | MySQL database name | `summarizer` |
| `REDIS_URL` | *(Optional)* Redis connection URL for caching & rate limiting | `redis://localhost:6379/0` |
| `FLASK_TESTING` | *(Optional)* Set `true` to disable rate limiting in tests | `false` |
| `GOOGLE_CLIENT_ID` | Google Drive OAuth client ID | — |
| `GOOGLE_CLIENT_SECRET` | Google Drive OAuth client secret | — |
| `GOOGLE_REDIRECT_URI` | Google Drive OAuth callback URL | `http://localhost:5000/cloud/callback/google` |
| `DROPBOX_CLIENT_ID` | Dropbox OAuth client ID | — |
| `DROPBOX_CLIENT_SECRET` | Dropbox OAuth client secret | — |
| `DROPBOX_REDIRECT_URI` | Dropbox OAuth callback URL | `http://localhost:5000/cloud/callback/dropbox` |
| `ONEDRIVE_CLIENT_ID` | OneDrive OAuth client ID | — |
| `ONEDRIVE_CLIENT_SECRET` | OneDrive OAuth client secret | — |
| `ONEDRIVE_REDIRECT_URI` | OneDrive OAuth callback URL | `http://localhost:5000/cloud/callback/onedrive` |

---

## Running the Application

Start the Flask development server:

```bash
python app.py
```

By default, the server runs in debug mode on `http://127.0.0.1:5000/`.

> **Note:** On first startup, `model.py` downloads the `facebook/bart-large-cnn` model weights from Hugging Face if they are not already cached locally.

---

## API & Route Overview

| Area | Key Endpoints |
| :--- | :--- |
| **Pages & Auth** | `/`, `/user_login`, `/admin_login`, `/user_dash`, `/admin_dash`, `/create_user`, `/user_login_action`, `/create_admin`, `/admin_login_action`, `/logout`, `/csrf_token` |
| **Profile & Password** | `/profile`, `/profile/picture`, `/api/update-theme`, `/api/get-theme`, `/change_password`, `/forgot_password`, `/reset_password/<token>` |
| **Summarization & Input** | `/summarize`, `/summarize/status/<task_id>`, `/summarize/cancel/<task_id>`, `/upload`, `/fetch_url` |
| **Library & Export** | `/add_book`, `/get_user_books`, `/edit_book/<book_id>`, `/delete_book/<book_id>`, `/categories`, `/tags`, `/books/<book_id>/tags`, `/get_book_summaries/<book_id>`, `/summaries/<summary_id>/restore`, `/summaries/<summary_id>/favorite`, `/favorites`, `/search`, `/books/filter`, `/export_summary/<summary_id>` |
| **Mindmaps** | `/mindmap/<summary_id>/save`, `/mindmap/<summary_id>/export`, `/mindmap/<summary_id>/share`, `/shared/mindmap/<token>`, `/mindmap/shares`, `/mindmap/share/<link_id>/revoke`, `/mindmap/color-schemes`, `/mindmap/color-scheme`, `/mindmap/layout` |
| **Quizzes** | `/quiz/generate`, `/quiz/<quiz_id>`, `/quizzes`, `/summary/<summary_id>/quizzes`, `/quiz/<quiz_id>/take`, `/quiz/<quiz_id>/submit`, `/quiz/<quiz_id>/results/<attempt_id>`, `/quiz/history`, `/quiz/<quiz_id>/share`, `/shared/quiz/<token>`, `/shared/quiz/<token>/submit` |
| **Cloud Storage** | `/cloud/auth/<service>`, `/cloud/callback/<service>`, `/cloud/accounts`, `/cloud/files`, `/cloud/import`, `/cloud/save`, `/cloud/import/history` |
| **Admin** | `/admin/analytics`, `/admin/users`, `/admin/users/details`, `/admin/users/bulk`, `/admin/books`, `/admin/summaries`, `/admin/activity_logs`, `/admin/health`, `/admin/cache/status`, `/admin/cache/clear`, `/admin/cache/warm`, `/admin/content/flagged`, `/admin/content/all`, `/admin/settings` |

---

## Security & Caching

- **CSRF Protection**: Enabled globally via `Flask-WTF` (`CSRFProtect`) with JSON error responses for AJAX requests.
- **Rate Limiting**: Configured via `Flask-Limiter` (default `100 per minute`, stricter limits on login, admin creation, and `/summarize`).
- **Security Headers**: Automatically attaches `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`, and `Strict-Transport-Security`.
- **Caching**: `utils/cache.py` caches summaries and data using Redis when `REDIS_URL` is available, transparently falling back to an in-memory TTL cache otherwise.
