from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect

from model import summarize_text, generate_mindmap_data
import math
from Database import (
    init_db,
    save_user,
    save_book,
    save_raw_text,
    verify_user,
    get_user_by_id,
    delete_book,
    update_book_title,
    log_activity,
    get_all_categories,
    get_all_tags,
    add_tag_to_book,
    get_or_create_category,
    remove_tag_from_book,
    get_book_tags,
    update_book_category,
    get_books_with_details,
    filter_books,
    create_shared_link,
    get_shared_link,
    revoke_shared_link,
    get_user_shared_links,
    get_mindmap_data_for_share,
    get_predefined_color_schemes,
    get_user_mindmap_color_scheme,
    update_user_mindmap_color_scheme,
    validate_custom_color_scheme,
    save_quiz,
    save_quiz_question,
    get_quiz_by_id,
    get_quizzes_by_summary,
    get_quizzes_by_user,
    delete_quiz,
    update_quiz_question,
    revert_quiz_question_to_original,
    get_quiz_question_edit_history,
    save_quiz_attempt,
    get_quiz_attempt_by_id,
    get_quiz_history,
    export_quiz_history_csv,
    create_quiz_share_link,
    get_quiz_by_share_token,
    get_quiz_share_links,
    track_shared_quiz_attempt,
    get_shared_quiz_stats,
    get_summary_by_id,
    get_connection,
    get_all_users,
    get_all_books,
    get_all_summaries,
    get_user_details,
    admin_update_user,
    deactivate_user,
    activate_user,
    admin_reset_user_password,
    soft_delete_user,
    hard_delete_user,
    get_user_deletion_info,
    get_analytics_metrics,
    get_users_over_time,
    get_summaries_per_day,
    get_most_active_users,
    export_analytics_csv,
    search_activity_logs,
    get_activity_logs_count,
    export_activity_logs_csv,
    get_unique_action_types,
    check_database_health,
    get_database_stats,
    get_error_rate_stats,
    get_response_time_metrics
)
import os
from dotenv import load_dotenv
import uuid
import threading
import time
from functools import wraps

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "your-secret-key-change-this")

# Session cookie configuration
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SECURE'] = False  # True in production

# ============================================================================
# SECURITY CONFIGURATION - Task 27
# Requirements: NFR-003, NFR-006
# ============================================================================

# Rate Limiting Configuration - Task 27.1
# Disable rate limiting in test environment
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["100 per minute"] if not app.config.get('TESTING') else [],
    storage_uri=os.getenv("REDIS_URL", "memory://"),
    strategy="fixed-window",
    enabled=not os.getenv('FLASK_TESTING', 'false').lower() == 'true'
)

# CSRF Protection Configuration - Task 27.2
csrf = CSRFProtect(app)
app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "your-secret-key-change-this")
app.config['WTF_CSRF_TIME_LIMIT'] = 3600  # 1 hour

# Security Headers Configuration - Task 27.3
@app.after_request
def add_security_headers(response):
    """Add security headers to all responses"""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    
    # Add rate limit headers if available
    if hasattr(response, 'headers') and 'X-RateLimit-Limit' not in response.headers:
        response.headers['X-RateLimit-Limit'] = '100'
        response.headers['X-RateLimit-Window'] = '60'
    
    return response

# Rate limit exceeded handler
@app.errorhandler(429)
def rate_limit_exceeded(error):
    """Handle rate limit exceeded errors"""
    return jsonify({
        "error": "Rate limit exceeded",
        "message": "Too many requests. Please try again later.",
        "retry_after": getattr(error, 'retry_after', 60)
    }), 429

# CSRF error handler — returns JSON so the frontend can show a proper message
from flask_wtf.csrf import CSRFError

@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    """Return JSON on CSRF validation failure so AJAX callers get a readable error"""
    return jsonify({"success": False, "error": "Session expired. Please refresh the page and try again."}), 400

@app.before_request
def require_login_for_dashboard():
    protected = {'user_dash', 'admin_dash'}
    if request.endpoint in protected:
        if 'user_id' not in session:
            return redirect(url_for('role_select'))

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({"success": False, "error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated_function

# CSRF token endpoint - Task 27.2
@app.route('/csrf_token', methods=['GET'])
def get_csrf_token():
    """Get CSRF token for AJAX requests"""
    from flask_wtf.csrf import generate_csrf
    return jsonify({"csrf_token": generate_csrf()})

# Task tracking system for progress monitoring (US-013)
# Structure: {task_id: {status, progress, stage, result, error, cancelled}}
summarization_tasks = {}
task_lock = threading.Lock()

# Initialize caching - Task 27.4
from utils.cache import init_cache, get_cache, cache_categories, cache_tags, invalidate_categories_cache, invalidate_tags_cache, get_cached_summary, cache_summary_result

# Initialize cache with Redis fallback to memory
cache_instance = init_cache(
    redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    fallback_to_memory=True
)

# Create tables ONCE at startup
init_db()

@app.route('/')
def role_select():
    return render_template("role.html")
@app.route('/user_login')
def user_login_page():
    return render_template("user_login.html")

@app.route('/admin_login')
def admin_login_page():
    return render_template("admin_login.html")

@app.route('/create_user', methods=['POST'])
@limiter.limit("3 per minute")  # Limit user registration
def create_user():
    from utils.validation import validate_email, validate_name, validate_password, ValidationError
    
    data = request.json

    try:
        # Validate input data
        name = validate_name(data.get("name", ""))
        email = validate_email(data.get("email", ""))
        password = validate_password(data.get("password", ""))
        
    except ValidationError as e:
        return jsonify({"success": False, "error": e.message, "message": e.message}), 400

    try:
        user_id = save_user(name, email, password, "user")
        return jsonify({"success": True, "user_id": user_id})
    except Exception as e:
        return jsonify({"success": False, "error": "Email already exists"}), 400
@app.route('/user_login_action', methods=['POST'])
@limiter.limit("5 per minute")  # Stricter limit for login attempts
def user_login_action():
    from utils.validation import validate_email, ValidationError
    
    data = request.json

    try:
        email = validate_email(data.get("email", ""))
        password = data.get("password", "").strip()
        
        if not password:
            return jsonify({"error": "Password is required"}), 400
            
    except ValidationError as e:
        return jsonify({"success": False, "error": e.message, "message": e.message}), 400

    user = verify_user(email, password)

    if user and user['role'] == 'user':
        if not user.get('is_active', True):
            return jsonify({"success": False, "error": "Account deactivated", "message": "Account deactivated"}), 403
            
        session['user_id'] = user['user_id']
        session['role'] = user['role']
        session['name'] = user['name']
        return jsonify({"success": True, "redirect": "/user_dash", "user_id": user['user_id']})
    else:
        return jsonify({"success": False, "error": "Invalid credentials", "message": "Invalid credentials"}), 401
@app.route('/create_admin', methods=['POST'])
@limiter.limit("2 per minute")  # Very strict limit for admin creation
def create_admin():
    data = request.json

    special_code = data.get("code")

    # Use environment variable for admin code
    admin_code = os.getenv("ADMIN_CODE", "20246934")
    
    if special_code != admin_code:
        return jsonify({"error": "Invalid code", "redirect": "/"})

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not name or not email or not password:
        return jsonify({"error": "All fields required"}), 400

    try:
        admin_id = save_user(name, email, password, "admin")
        return jsonify({"admin_id": admin_id})
    except Exception as e:
        return jsonify({"success": False, "error": "Email already exists"}), 400

@app.route('/admin_login_action', methods=['POST'])
@limiter.limit("5 per minute")  # Stricter limit for admin login attempts
def admin_login_action():
    data = request.json

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400

    user = verify_user(email, password)

    if user and user['role'] == 'admin':
        session['user_id'] = user['user_id']
        session['role'] = user['role']
        session['name'] = user['name']
        return jsonify({"redirect": "/admin_dash"})
    else:
        return jsonify({"error": "Invalid credentials or not an admin"}), 401
@app.route('/user_dash')
def user_dash():
    if 'user_id' not in session or session.get('role') != 'user':
        return redirect(url_for('user_login_page'))
    return render_template("user_dashboard.html")

@app.route('/admin_dash')
def admin_dash():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('admin_login_page'))
    return render_template("admin_dashboard.html")


def scrape_url_content(url):
    """Scrape text content from a URL"""
    try:
        import requests
        from bs4 import BeautifulSoup
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Get text content
        text = soup.get_text()
        
        # Clean up text
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text[:10000]  # Limit to 10k characters
    except Exception as e:
        print(f"Error scraping URL: {e}")
        return None


def generate_quiz_questions(summary_text, num_questions=5, difficulty='medium', question_types=None):
    """Generate quiz questions from summary text using AI"""
    try:
        if question_types is None:
            question_types = ['multiple_choice']
        # Simple quiz generation logic for testing
        # In production, this would use an AI model
        questions = []
        
        sentences = summary_text.split('.')[:num_questions]
        
        for i, sentence in enumerate(sentences):
            if sentence.strip():
                question_type = question_types[0] if question_types else 'multiple_choice'
                question = {
                    'question': f"What is mentioned about: {sentence.strip()[:50]}...?",
                    'type': question_type,
                    'options': ['Option A', 'Option B', 'Option C', 'Option D'],
                    'correct_answer': 'Option A',
                    'explanation': f"Based on the summary: {sentence.strip()}"
                }
                questions.append(question)
        
        return questions
    except Exception as e:
        print(f"Error generating quiz questions: {e}")
        return []


def update_task_progress(task_id, progress, stage):
    """Helper function to update task progress"""
    with task_lock:
        if task_id in summarization_tasks:
            summarization_tasks[task_id]['progress'] = progress
            summarization_tasks[task_id]['stage'] = stage

def process_summarization(task_id, raw_text, book_id, summary_type, length_type):
    """Background task to process summarization with progress tracking"""
    try:
        # Get start time from task entry (set in summarize route)
        with task_lock:
            start_time = summarization_tasks[task_id].get('start_time', time.time())

        # Check if cancelled
        with task_lock:
            if summarization_tasks[task_id]['cancelled']:
                summarization_tasks[task_id]['status'] = 'cancelled'
                return
        
        # Stage 1: Analyzing text (0-30%)
        update_task_progress(task_id, 10, "Analyzing text...")
        
        # Save raw text
        save_raw_text(book_id, raw_text)
        update_task_progress(task_id, 30, "Analyzing text...")

        # Timeout check after stage 1
        if time.time() - start_time > 120:
            with task_lock:
                summarization_tasks[task_id]['status'] = 'error'
                summarization_tasks[task_id]['error'] = 'Summarization timed out after 120 seconds'
                summarization_tasks[task_id]['stage'] = 'Timed out'
            return
        
        # Check if cancelled
        with task_lock:
            if summarization_tasks[task_id]['cancelled']:
                summarization_tasks[task_id]['status'] = 'cancelled'
                return
        
        # Stage 2: Generating summary (30-60%)
        update_task_progress(task_id, 40, "Generating summary...")
        
        # Generate summary with length control
        summary = summarize_text(raw_text, length_type=length_type)
        
        update_task_progress(task_id, 60, "Generating summary...")

        # Timeout check after stage 2
        if time.time() - start_time > 120:
            with task_lock:
                summarization_tasks[task_id]['status'] = 'error'
                summarization_tasks[task_id]['error'] = 'Summarization timed out after 120 seconds'
                summarization_tasks[task_id]['stage'] = 'Timed out'
            return
        
        # Check if cancelled
        with task_lock:
            if summarization_tasks[task_id]['cancelled']:
                summarization_tasks[task_id]['status'] = 'cancelled'
                return
        
        # Calculate word count
        word_count = len(summary.split())
        
        # Save summary with metadata
        from Database import save_summary_with_metadata
        summary_id = save_summary_with_metadata(book_id, summary, summary_type, word_count, length_type)
        
        # Stage 3: Creating mindmap (60-90%)
        update_task_progress(task_id, 70, "Creating mindmap...")
        
        # Generate mindmap data
        mindmap_data = generate_mindmap_data(summary)
        
        update_task_progress(task_id, 90, "Creating mindmap...")

        # Timeout check after stage 3
        if time.time() - start_time > 120:
            with task_lock:
                summarization_tasks[task_id]['status'] = 'error'
                summarization_tasks[task_id]['error'] = 'Summarization timed out after 120 seconds'
                summarization_tasks[task_id]['stage'] = 'Timed out'
            return
        
        # Check if cancelled
        with task_lock:
            if summarization_tasks[task_id]['cancelled']:
                summarization_tasks[task_id]['status'] = 'cancelled'
                return
        
        # Stage 4: Complete (100%)
        update_task_progress(task_id, 100, "Complete")
        
        # Store result
        result_dict = {
            'summary': summary,
            'mindmap': mindmap_data,
            'word_count': word_count,
            'length_type': length_type,
            'summary_id': summary_id
        }
        with task_lock:
            summarization_tasks[task_id]['status'] = 'completed'
            summarization_tasks[task_id]['result'] = result_dict

        # Cache the completed result (Requirement 6)
        cache_summary_result(raw_text, length_type, result_dict)
    
    except Exception as e:
        # Handle errors
        with task_lock:
            summarization_tasks[task_id]['status'] = 'error'
            summarization_tasks[task_id]['error'] = str(e)
            summarization_tasks[task_id]['progress'] = 0
            summarization_tasks[task_id]['stage'] = 'Error occurred'

@app.route('/add_book', methods=['POST'])
@login_required
def add_book():
    from utils.validation import validate_title, validate_id, ValidationError
    
    data = request.json or {}

    user_id = session.get('user_id')
    
    try:
        raw_title = (data.get("title") or data.get("book_title", "")).strip()
        if raw_title:
            book_title = validate_title(raw_title, "book_title")
        else:
            # Auto-generate a title when none is provided (Skip path)
            import datetime
            book_title = f"Book {datetime.datetime.now().strftime('%b %d, %Y %H:%M')}"
        category_name = data.get("category", "").strip() if data.get("category") else None
        tags_string = data.get("tags", "").strip() if data.get("tags") else None
        
    except ValidationError as e:
        return jsonify({"success": False, "error": e.message}), 400

    # Resolve category name to ID
    category_id = get_or_create_category(category_name) if category_name else None

    try:
        # Save the book with title and optional category
        book_id = save_book(user_id, book_title)
    except Exception as e:
        return jsonify({"success": False, "error": "Failed to create book. Please try again."}), 500
    
    if category_id:
        update_book_category(book_id, category_id, user_id)
        
    # Handle tags (comma-separated string)
    if tags_string:
        tags = [t.strip() for t in tags_string.split(',') if t.strip()]
        for tag_name in tags:
            if tag_name:  # Additional check for empty tags
                add_tag_to_book(book_id, tag_name, user_id)

    return jsonify({
        "success": True,
        "message": "Book added",
        "book_id": book_id
    })
@app.route('/summarize', methods=['POST'])
@login_required
@limiter.limit("10 per minute")  # Limit AI processing requests
def summarize():
    """Generate summary with progress tracking - US-013"""
    from utils.validation import validate_text_content, validate_id, validate_enum, ValidationError
    
    data = request.json or {}

    try:
        raw_text = validate_text_content(data.get("text", ""))
        book_id = validate_id(data.get("book_id", 0), "book_id")
        summary_type = data.get("summary_type", "default").strip()
        length_type = validate_enum(
            data.get("length_type", "standard"), 
            ['brief', 'standard', 'detailed'], 
            "length_type"
        )
        
    except ValidationError as e:
        return jsonify({"success": False, "error": e.message}), 400

    # Check summary cache before spawning thread (Requirement 6)
    cached_result = get_cached_summary(raw_text, length_type)
    if cached_result:
        return jsonify({
            "success": True,
            "cached": True,
            "result": cached_result
        })

    # Generate unique task ID
    task_id = str(uuid.uuid4())
    
    # Initialize task tracking
    with task_lock:
        summarization_tasks[task_id] = {
            'status': 'processing',
            'progress': 0,
            'stage': 'Starting...',
            'result': None,
            'error': None,
            'cancelled': False,
            'start_time': time.time()
        }
    
    # Start background processing
    thread = threading.Thread(
        target=process_summarization,
        args=(task_id, raw_text, book_id, summary_type, length_type)
    )
    thread.daemon = True
    thread.start()
    
    # Return task_id immediately
    return jsonify({
        "success": True,
        "task_id": task_id,
        "message": "Summarization started"
    })

@app.route('/summarize/status/<task_id>', methods=['GET'])
@login_required
def get_summarization_status(task_id):
    """Get the status of a summarization task - US-013"""
    with task_lock:
        if task_id not in summarization_tasks:
            return jsonify({"success": False, "error": "Task not found"}), 404
        
        task = summarization_tasks[task_id]
        
        response = {
            'success': True,
            'status': task['status'],
            'progress': task['progress'],
            'stage': task['stage']
        }
        
        # Include result if completed
        if task['status'] == 'completed' and task['result']:
            response['result'] = task['result']
        
        # Include error if failed
        if task['status'] == 'error' and task['error']:
            response['error'] = task['error']
            response['success'] = False
        
        return jsonify(response)

@app.route('/summarize/cancel/<task_id>', methods=['POST'])
@login_required
def cancel_summarization(task_id):
    """Cancel a running summarization task - US-013"""
    with task_lock:
        if task_id not in summarization_tasks:
            return jsonify({"success": False, "error": "Task not found"}), 404
        
        task = summarization_tasks[task_id]
        
        # Only allow cancelling if still processing
        if task['status'] == 'processing':
            task['cancelled'] = True
            return jsonify({"success": True, "message": "Cancellation requested"})
        else:
            return jsonify({"success": False, "error": f"Cannot cancel task with status: {task['status']}"}), 400

# ============================================================================
# FILE UPLOAD ENDPOINTS - Task 19.1
# Requirements: US-042, US-043
# ============================================================================

@app.route('/upload', methods=['POST'])
@login_required
def upload_file():
    """
    Upload and extract text from file - US-042
    
    Supports: TXT, PDF, DOCX, RTF
    Max size: 10MB
    """
    from utils.file_handler import (
        save_uploaded_file, 
        extract_text_from_file, 
        cleanup_file,
        FileValidationError,
        FileExtractionError,
        get_word_count,
        get_char_count
    )
    
    user_id = session.get('user_id')
    
    # Check if file is present in request
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "No file provided"}), 400
    
    file = request.files['file']
    
    # Check if filename is empty
    if file.filename == '':
        return jsonify({"success": False, "error": "No file selected"}), 400
    
    file_path = None
    
    try:
        # Save uploaded file
        upload_dir = os.path.join('static', 'uploads', 'files')
        file_path = save_uploaded_file(file, upload_dir)
        
        # Extract text from file
        extracted_text, file_info = extract_text_from_file(file_path)
        
        # Calculate text statistics
        word_count = get_word_count(extracted_text)
        char_count = get_char_count(extracted_text, include_spaces=True)
        char_count_no_spaces = get_char_count(extracted_text, include_spaces=False)
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='upload_file',
            entity_type='file',
            entity_id=None,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Uploaded {file_info['filename']} ({file_info['extension']}, {file_info['size_mb']}MB)"
        )
        
        # Clean up uploaded file after extraction
        cleanup_file(file_path)
        
        return jsonify({
            "success": True,
            "message": "File uploaded and processed successfully",
            "text": extracted_text,
            "file_info": {
                "filename": file_info['filename'],
                "extension": file_info['extension'],
                "size_mb": file_info['size_mb']
            },
            "text_stats": {
                "word_count": word_count,
                "char_count": char_count,
                "char_count_no_spaces": char_count_no_spaces
            }
        })
    
    except FileValidationError as e:
        # Clean up file if it exists
        if file_path:
            cleanup_file(file_path)
        return jsonify({"success": False, "error": f"File validation failed: {str(e)}"}), 400
    
    except FileExtractionError as e:
        # Clean up file if it exists
        if file_path:
            cleanup_file(file_path)
        return jsonify({"success": False, "error": f"Text extraction failed: {str(e)}"}), 400
    
    except Exception as e:
        # Clean up file if it exists
        if file_path:
            cleanup_file(file_path)
        return jsonify({"success": False, "error": f"Upload failed: {str(e)}"}), 500

@app.route('/get_user_books', methods=['GET'])
@login_required
def get_books():
    """Get user books with sorting, filtering, and search - US-003"""
    user_id = session.get('user_id')
    
    # Get query parameters
    sort_by = request.args.get('sort', 'date_desc')  # date_desc, date_asc, title_asc, title_desc, most_summarized
    category_id = request.args.get('category_id', type=int)
    tag_ids_str = request.args.get('tag_ids')  # Comma-separated tag IDs
    date_from = request.args.get('date_from')
    date_to = request.args.get('date_to')
    search = request.args.get('search')  # Search by title
    
    # Parse tag IDs if provided
    tag_ids = None
    if tag_ids_str:
        try:
            tag_ids = [int(tid) for tid in tag_ids_str.split(',')]
        except ValueError:
            return jsonify({"error": "Invalid tag IDs format"}), 400
    
    # If search is provided, filter by title
    if search:
        # Use filter_books with search capability
        books = get_books_with_details(
            user_id=user_id,
            sort_by=sort_by,
            category_id=category_id,
            tag_ids=tag_ids
        )
        # Filter by search term (case-insensitive)
        search_lower = search.lower()
        books = [book for book in books if search_lower in book['book_title'].lower()]
    elif category_id or tag_ids or date_from or date_to:
        # Use filter_books for advanced filtering
        books = filter_books(
            user_id=user_id,
            category_id=category_id,
            tag_ids=tag_ids,
            date_from=date_from,
            date_to=date_to
        )
        # Apply sorting manually if needed
        if sort_by == 'date_desc':
            books.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        elif sort_by == 'date_asc':
            books.sort(key=lambda x: x.get('created_at', ''))
        elif sort_by == 'title_asc':
            books.sort(key=lambda x: x.get('book_title', ''))
        elif sort_by == 'title_desc':
            books.sort(key=lambda x: x.get('book_title', ''), reverse=True)
    else:
        # Use get_books_with_details for sorting with full details
        books = get_books_with_details(
            user_id=user_id,
            sort_by=sort_by,
            category_id=category_id,
            tag_ids=tag_ids
        )
    
    return jsonify({"success": True, "books": books})

@app.route('/delete_book/<int:book_id>', methods=['DELETE'])
@login_required
def delete_book_route(book_id):
    user_id = session.get('user_id')
    
    success = delete_book(book_id, user_id)
    
    if success:
        return jsonify({"success": True, "message": "Book deleted successfully"})
    else:
        return jsonify({"success": False, "error": "Failed to delete book or book not found"}), 400

@app.route('/edit_book/<int:book_id>', methods=['PUT'])
@login_required
def edit_book_title(book_id):
    """Edit book title - US-001"""
    user_id = session.get('user_id')
    
    data = request.json
    new_title = data.get("book_title")
    
    if not new_title:
        return jsonify({"success": False, "error": "Book title is required"}), 400
    
    # Update the book title
    success = update_book_title(book_id, new_title, user_id)
    
    if success:
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='edit_book_title',
            entity_type='book',
            entity_id=book_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Changed title to: {new_title}"
        )
        
        return jsonify({"success": True, "message": "Book title updated successfully", "book_title": new_title})
    else:
        return jsonify({"success": False, "error": "Failed to update book title or book not found"}), 400

@app.route('/categories', methods=['GET'])
@login_required
def get_categories():
    """Get all categories with caching - US-002, Task 27.4"""
    # Use cached categories
    categories = cache_categories()
    return jsonify({"success": True, "categories": categories})

@app.route('/tags', methods=['GET'])
@login_required
def get_tags():
    """Get all tags with caching - US-002, Task 27.4"""
    # Use cached tags
    tags = cache_tags()
    return jsonify({"success": True, "tags": tags})

@app.route('/books/<int:book_id>/tags', methods=['POST'])
def add_book_tag(book_id):
    """Add tag to a book - US-002"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    data = request.json
    tag_name = data.get("tag_name")
    
    if not tag_name:
        return jsonify({"error": "Tag name is required"}), 400
    
    success = add_tag_to_book(book_id, tag_name, user_id)
    
    if success:
        # Invalidate caches - Task 27.4
        invalidate_tags_cache()
        from utils.cache import invalidate_book_cache, invalidate_user_cache
        invalidate_book_cache(book_id)
        invalidate_user_cache(user_id)
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='add_tag',
            entity_type='book',
            entity_id=book_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Added tag: {tag_name}"
        )
        
        return jsonify({"message": "Tag added successfully", "tag_name": tag_name})
    else:
        return jsonify({"error": "Failed to add tag or book not found"}), 400

@app.route('/books/<int:book_id>/tags/<int:tag_id>', methods=['DELETE'])
def remove_book_tag(book_id, tag_id):
    """Remove tag from a book - US-002"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    success = remove_tag_from_book(book_id, tag_id, user_id)
    
    if success:
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='remove_tag',
            entity_type='book',
            entity_id=book_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Removed tag ID: {tag_id}"
        )
        
        return jsonify({"message": "Tag removed successfully"})
    else:
        return jsonify({"error": "Failed to remove tag or book not found"}), 400

@app.route('/books/<int:book_id>/tags', methods=['GET'])
def get_book_tags_route(book_id):
    """Get all tags for a book - US-002"""
    if 'user_id' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    tags = get_book_tags(book_id)
    return jsonify({"tags": tags})



@app.route('/get_book_summaries/<int:book_id>', methods=['GET'])
def get_summaries(book_id):
    """Get book summaries with pagination - US-004"""
    if 'user_id' not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    # Get pagination parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    # Calculate offset
    offset = (page - 1) * per_page
    
    # Get summaries with pagination
    from Database import get_summary_history, get_summary_count, calculate_pagination
    
    summaries = get_summary_history(book_id, limit=per_page, offset=offset)
    total_count = get_summary_count(book_id)
    
    # Calculate pagination metadata
    pagination = calculate_pagination(total_count, page, per_page)
    
    return jsonify({
        "summaries": summaries,
        "pagination": pagination
    })

@app.route('/summaries/<int:summary_id>/restore', methods=['POST'])
def restore_summary(summary_id):
    """Restore a previous summary as current - US-004"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import get_summary_by_id
    
    # Get the summary and verify user owns it
    summary = get_summary_by_id(summary_id, user_id)
    
    if not summary:
        return jsonify({"error": "Summary not found or access denied"}), 404
    
    # Log the activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')
    log_activity(
        user_id=user_id,
        action='restore_summary',
        entity_type='summary',
        entity_id=summary_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details=f"Restored summary for book ID: {summary['book_id']}"
    )
    
    return jsonify({
        "message": "Summary restored successfully",
        "summary": summary
    })

@app.route('/export_summary/<int:summary_id>', methods=['POST'])
def export_summary_route(summary_id):
    """Export a summary in specified format - US-005"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import get_summary_by_id
    from utils.export_handler import export_summary, ExportError
    from flask import send_file
    
    # Get format parameter
    data = request.json or {}
    export_format = data.get('format', 'pdf').lower()
    
    # Validate format
    if export_format not in ['pdf', 'docx', 'txt', 'md']:
        return jsonify({"error": "Invalid format. Supported: pdf, docx, txt, md"}), 400
    
    # Get the summary and verify user owns it
    summary = get_summary_by_id(summary_id, user_id)
    
    if not summary:
        return jsonify({"error": "Summary not found or access denied"}), 404
    
    try:
        # Prepare metadata
        metadata = {
            'created_at': str(summary.get('created_at', '')),
            'summary_type': summary.get('summary_type', 'default'),
            'word_count': summary.get('word_count', 0),
            'length_type': summary.get('length_type', 'standard')
        }
        
        # Export the summary
        file_path = export_summary(
            book_title=summary['book_title'],
            summary_text=summary['summary_text'],
            export_format=export_format,
            metadata=metadata
        )
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='export_summary',
            entity_type='summary',
            entity_id=summary_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Exported as {export_format}"
        )
        
        # Send file as download
        import os
        return send_file(
            file_path,
            as_attachment=True,
            download_name=os.path.basename(file_path)
        )
    
    except ExportError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Export failed: {str(e)}"}), 500

@app.route('/mindmap/<int:summary_id>/export', methods=['POST'])
def export_mindmap(summary_id):
    """Export mindmap as image - US-030"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import get_summary_by_id
    from flask import send_file
    from datetime import datetime
    import os
    import json
    
    # Get format parameter
    data = request.json or {}
    export_format = data.get('format', 'svg').lower()
    
    # Validate format
    if export_format not in ['png', 'svg', 'jpeg']:
        return jsonify({"error": "Invalid format. Supported: png, svg, jpeg"}), 400
    
    # Get the summary and verify user owns it
    summary = get_summary_by_id(summary_id, user_id)
    
    if not summary:
        return jsonify({"error": "Summary not found or access denied"}), 404
    
    try:
        # Regenerate mindmap data from summary text
        mindmap_data = generate_mindmap_data(summary['summary_text'])
        
        # For SVG export, we'll return the mindmap data and let the client generate SVG
        # For PNG/JPEG, we need client-side rendering with html2canvas
        if export_format == 'svg':
            # Generate SVG server-side using a simple approach
            svg_content = generate_svg_from_mindmap(mindmap_data, summary['book_title'])
            
            # Create filename with book title and date
            date_str = datetime.now().strftime('%Y-%m-%d')
            safe_title = "".join(c for c in summary['book_title'] if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_title = safe_title.replace(' ', '_')
            filename = f"{safe_title}_Mindmap_{date_str}.svg"
            
            # Save SVG to temporary file
            temp_dir = os.path.join('static', 'temp')
            os.makedirs(temp_dir, exist_ok=True)
            file_path = os.path.join(temp_dir, filename)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(svg_content)
            
            # Log the activity
            ip_address = request.remote_addr
            user_agent = request.headers.get('User-Agent')
            log_activity(
                user_id=user_id,
                action='export_mindmap',
                entity_type='summary',
                entity_id=summary_id,
                ip_address=ip_address,
                user_agent=user_agent,
                details=f"Exported mindmap as {export_format}"
            )
            
            # Send file as download
            return send_file(
                file_path,
                as_attachment=True,
                download_name=filename,
                mimetype='image/svg+xml'
            )
        else:
            # For PNG/JPEG, return mindmap data and instructions for client-side rendering
            # The client will use html2canvas to capture the rendered mindmap
            date_str = datetime.now().strftime('%Y-%m-%d')
            safe_title = "".join(c for c in summary['book_title'] if c.isalnum() or c in (' ', '-', '_')).strip()
            safe_title = safe_title.replace(' ', '_')
            filename = f"{safe_title}_Mindmap_{date_str}.{export_format}"
            
            return jsonify({
                "success": True,
                "message": "Use client-side rendering for PNG/JPEG export",
                "mindmap_data": mindmap_data,
                "filename": filename,
                "format": export_format
            })
    
    except Exception as e:
        return jsonify({"error": f"Export failed: {str(e)}"}), 500


def generate_svg_from_mindmap(mindmap_data, title):
    """Generate SVG markup from mindmap data structure"""
    # Simple SVG generation for hierarchical mindmap
    # This creates a basic tree layout
    
    svg_width = 1200
    svg_height = 800
    
    svg_parts = [
        f'<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg width="{svg_width}" height="{svg_height}" xmlns="http://www.w3.org/2000/svg">',
        f'<style>',
        f'  .mindmap-node {{ fill: #e50914; stroke: #fff; stroke-width: 2; }}',
        f'  .mindmap-text {{ fill: #fff; font-family: Arial, sans-serif; font-size: 12px; text-anchor: middle; }}',
        f'  .mindmap-link {{ fill: none; stroke: #666; stroke-width: 1.5; }}',
        f'  .mindmap-title {{ fill: #fff; font-family: Arial, sans-serif; font-size: 18px; font-weight: bold; }}',
        f'</style>',
        f'<rect width="{svg_width}" height="{svg_height}" fill="#141414"/>',
        f'<text x="{svg_width/2}" y="30" class="mindmap-title">{escape_xml(title)} - Mindmap</text>'
    ]
    
    # Calculate positions for nodes
    center_x = svg_width / 2
    center_y = svg_height / 2
    
    # Draw root node
    svg_parts.append(f'<circle cx="{center_x}" cy="{center_y}" r="40" class="mindmap-node"/>')
    svg_parts.append(f'<text x="{center_x}" y="{center_y + 5}" class="mindmap-text">{escape_xml(mindmap_data.get("name", "Summary"))}</text>')
    
    # Draw children in a radial layout
    children = mindmap_data.get('children', [])
    if children:
        angle_step = 2 * 3.14159 / len(children)
        radius = 200
        
        for i, child in enumerate(children):
            angle = i * angle_step
            child_x = center_x + radius * math.cos(angle)
            child_y = center_y + radius * math.sin(angle)
            
            # Draw link
            svg_parts.append(f'<line x1="{center_x}" y1="{center_y}" x2="{child_x}" y2="{child_y}" class="mindmap-link"/>')
            
            # Draw child node
            svg_parts.append(f'<circle cx="{child_x}" cy="{child_y}" r="30" class="mindmap-node"/>')
            
            # Draw child text (truncated)
            child_name = child.get('name', '')[:20]
            svg_parts.append(f'<text x="{child_x}" y="{child_y + 5}" class="mindmap-text">{escape_xml(child_name)}</text>')
            
            # Draw grandchildren
            grandchildren = child.get('children', [])
            if grandchildren:
                sub_angle_step = 0.5 / len(grandchildren) if len(grandchildren) > 1 else 0.3
                sub_radius = 100
                
                for j, grandchild in enumerate(grandchildren[:3]):  # Limit to 3 grandchildren per child
                    sub_angle = angle + (j - len(grandchildren)/2) * sub_angle_step
                    gc_x = child_x + sub_radius * math.cos(sub_angle)
                    gc_y = child_y + sub_radius * math.sin(sub_angle)
                    
                    # Draw link
                    svg_parts.append(f'<line x1="{child_x}" y1="{child_y}" x2="{gc_x}" y2="{gc_y}" class="mindmap-link"/>')
                    
                    # Draw grandchild node
                    svg_parts.append(f'<circle cx="{gc_x}" cy="{gc_y}" r="15" class="mindmap-node"/>')
    
    svg_parts.append('</svg>')
    
    return '\n'.join(svg_parts)


def escape_xml(text):
    """Escape XML special characters"""
    if not text:
        return ""
    return (str(text)
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;')
            .replace("'", '&apos;'))


@app.route('/summaries/<int:summary_id>/favorite', methods=['POST'])
def toggle_favorite(summary_id):
    """Toggle favorite status for a summary - US-007"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import is_favorite, add_favorite, remove_favorite, get_summary_by_id
    
    # Verify user owns the summary
    summary = get_summary_by_id(summary_id, user_id)
    
    if not summary:
        return jsonify({"error": "Summary not found or access denied"}), 404
    
    # Check current favorite status
    currently_favorited = is_favorite(user_id, summary_id)
    
    if currently_favorited:
        # Remove from favorites
        remove_favorite(user_id, summary_id)
        action = 'unfavorite'
        is_favorited = False
        message = "Removed from favorites"
    else:
        # Add to favorites
        add_favorite(user_id, summary_id)
        action = 'favorite'
        is_favorited = True
        message = "Added to favorites"
    
    # Log the activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')
    log_activity(
        user_id=user_id,
        action=action,
        entity_type='summary',
        entity_id=summary_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details=f"{action.capitalize()} summary"
    )
    
    return jsonify({
        "message": message,
        "is_favorite": is_favorited
    })

@app.route('/favorites', methods=['GET'])
def get_favorites():
    """Get all favorite summaries for the user - US-007"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import get_user_favorites, calculate_pagination
    
    # Get pagination parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    # Calculate offset
    offset = (page - 1) * per_page
    
    # Get favorites with pagination
    favorites = get_user_favorites(user_id, limit=per_page, offset=offset)
    
    # Get total count for pagination
    from Database import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM favorites WHERE user_id = %s", (user_id,))
    total_count = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    
    # Calculate pagination metadata
    pagination = calculate_pagination(total_count, page, per_page)
    
    return jsonify({
        "favorites": favorites,
        "pagination": pagination
    })


# ============================================================================
# SEARCH AND DISCOVERY - Task 6.1 (US-011)
# ============================================================================

@app.route('/search', methods=['GET'])
def search():
    """Global search across books and summaries - US-011"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import search_books_and_summaries, save_search_history, get_search_history, log_activity
    import re
    
    # Get search query parameter
    search_query = request.args.get('q', '').strip()
    
    # Validate minimum 3 characters
    if len(search_query) < 3:
        return jsonify({
            "error": "Search query must be at least 3 characters",
            "results": [],
            "search_history": get_search_history(user_id)
        }), 400
    
    # Perform search
    results = search_books_and_summaries(user_id, search_query, limit=50)
    
    # Process results to add excerpts and highlighting
    processed_results = []
    for result in results:
        # Result is already a dictionary from cursor(dictionary=True)
        processed_result = result.copy()
        
        # For summary results, create excerpt with context around match
        if result['result_type'] == 'summary' and result['summary_text']:
            excerpt = create_excerpt(result['summary_text'], search_query)
            processed_result['excerpt'] = excerpt
            processed_result['highlighted_excerpt'] = highlight_terms(excerpt, search_query)
        
        # Highlight matching terms in title
        processed_result['highlighted_title'] = highlight_terms(result['title'], search_query)
        
        # Remove full summary_text from response to reduce payload size
        if 'summary_text' in processed_result:
            del processed_result['summary_text']
        
        processed_results.append(processed_result)
    
    # Save search to history
    save_search_history(user_id, search_query)
    
    # Log search activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent', '')
    log_activity(
        user_id=user_id,
        action='search',
        details=f"Searched for: {search_query}",
        ip_address=ip_address,
        user_agent=user_agent
    )
    
    # Get updated search history
    search_history = get_search_history(user_id)
    
    return jsonify({
        "query": search_query,
        "results": processed_results,
        "result_count": len(processed_results),
        "search_history": search_history
    })


def create_excerpt(text, search_term, context_chars=150):
    """Create an excerpt from text with context around the search term"""
    text_lower = text.lower()
    search_lower = search_term.lower()
    
    # Find the position of the search term
    pos = text_lower.find(search_lower)
    
    if pos == -1:
        # If not found (shouldn't happen), return beginning of text
        return text[:context_chars] + ('...' if len(text) > context_chars else '')
    
    # Calculate start and end positions for excerpt
    start = max(0, pos - context_chars // 2)
    end = min(len(text), pos + len(search_term) + context_chars // 2)
    
    # Adjust to word boundaries
    if start > 0:
        # Find the start of the word
        while start > 0 and text[start - 1] not in ' \n\t.!?':
            start -= 1
    
    if end < len(text):
        # Find the end of the word
        while end < len(text) and text[end] not in ' \n\t.!?':
            end += 1
    
    excerpt = text[start:end].strip()
    
    # Add ellipsis if needed
    if start > 0:
        excerpt = '...' + excerpt
    if end < len(text):
        excerpt = excerpt + '...'
    
    return excerpt


def highlight_terms(text, search_term):
    """Highlight matching terms in text with HTML mark tags"""
    if not text:
        return text
    
    import re
    
    # Escape special regex characters in search term
    escaped_term = re.escape(search_term)
    
    # Case-insensitive replacement with <mark> tags
    pattern = re.compile(f'({escaped_term})', re.IGNORECASE)
    highlighted = pattern.sub(r'<mark>\1</mark>', text)
    
    return highlighted


# ============================================================================
# ADVANCED FILTERING - Task 6.2 (US-012)
# ============================================================================

@app.route('/books/filter', methods=['GET'])
def filter_books():
    """Advanced filtering for books with multiple criteria - US-012"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import filter_books_advanced, log_activity
    
    # Get filter parameters from query string
    date_from = request.args.get('date_from')  # YYYY-MM-DD format
    date_to = request.args.get('date_to')      # YYYY-MM-DD format
    category_id = request.args.get('category_id', type=int)
    tags = request.args.get('tags')            # Comma-separated tag names
    has_mindmap = request.args.get('has_mindmap')  # 'true' or 'false'
    has_quiz = request.args.get('has_quiz')        # 'true' or 'false'
    is_favorite = request.args.get('is_favorite')  # 'true' or 'false'
    preset = request.args.get('preset')            # 'this_week', 'this_month', 'favorites'
    
    # Convert string boolean parameters to actual booleans
    has_mindmap_bool = None
    if has_mindmap is not None:
        has_mindmap_bool = has_mindmap.lower() == 'true'
    
    has_quiz_bool = None
    if has_quiz is not None:
        has_quiz_bool = has_quiz.lower() == 'true'
    
    is_favorite_bool = None
    if is_favorite is not None:
        is_favorite_bool = is_favorite.lower() == 'true'
    
    # Validate date format if provided
    if date_from:
        try:
            from datetime import datetime
            datetime.strptime(date_from, '%Y-%m-%d')
        except ValueError:
            return jsonify({"error": "Invalid date_from format. Use YYYY-MM-DD"}), 400
    
    if date_to:
        try:
            from datetime import datetime
            datetime.strptime(date_to, '%Y-%m-%d')
        except ValueError:
            return jsonify({"error": "Invalid date_to format. Use YYYY-MM-DD"}), 400
    
    # Validate preset if provided
    valid_presets = ['this_week', 'this_month', 'favorites']
    if preset and preset not in valid_presets:
        return jsonify({
            "error": f"Invalid preset. Must be one of: {', '.join(valid_presets)}"
        }), 400
    
    # Perform advanced filtering
    filtered_books = filter_books_advanced(
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        category_id=category_id,
        tags=tags,
        has_mindmap=has_mindmap_bool,
        has_quiz=has_quiz_bool,
        is_favorite=is_favorite_bool,
        preset=preset
    )
    
    # Build filter description for logging
    filter_parts = []
    if preset:
        filter_parts.append(f"preset={preset}")
    if date_from:
        filter_parts.append(f"from={date_from}")
    if date_to:
        filter_parts.append(f"to={date_to}")
    if category_id:
        filter_parts.append(f"category={category_id}")
    if tags:
        filter_parts.append(f"tags={tags}")
    if has_mindmap is not None:
        filter_parts.append(f"has_mindmap={has_mindmap}")
    if has_quiz is not None:
        filter_parts.append(f"has_quiz={has_quiz}")
    if is_favorite is not None:
        filter_parts.append(f"is_favorite={is_favorite}")
    
    filter_description = ", ".join(filter_parts) if filter_parts else "no filters"
    
    # Log filter activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent', '')
    log_activity(
        user_id=user_id,
        action='filter_books',
        details=f"Applied filters: {filter_description}",
        ip_address=ip_address,
        user_agent=user_agent
    )
    
    return jsonify({
        "books": filtered_books,
        "count": len(filtered_books),
        "filters_applied": {
            "date_from": date_from,
            "date_to": date_to,
            "category_id": category_id,
            "tags": tags,
            "has_mindmap": has_mindmap,
            "has_quiz": has_quiz,
            "is_favorite": is_favorite,
            "preset": preset
        }
    })


@app.route('/admin/users', methods=['GET'])
def admin_get_users():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    users = get_all_users()
    return jsonify({"success": True, "users": users})

@app.route('/admin/books', methods=['GET'])
def admin_get_books():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    books = get_all_books()
    return jsonify({"books": books})

@app.route('/admin/summaries', methods=['GET'])
def admin_get_summaries():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    summaries = get_all_summaries()
    return jsonify({"summaries": summaries})

@app.route('/logout', methods=['POST'])
@login_required
def logout():
    session.clear()
    return jsonify({"message": "Logged out", "redirect": "/"})

# ============================================================================
# CACHE MANAGEMENT ENDPOINTS - Task 27.4
# Requirements: NFR-001
# ============================================================================

@app.route('/admin/cache/status', methods=['GET'])
def admin_cache_status():
    """Get cache status and statistics - Admin only"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    from utils.cache import cache_health_check
    
    health_status = cache_health_check()
    return jsonify(health_status)

@app.route('/admin/cache/clear', methods=['POST'])
def admin_cache_clear():
    """Clear all cache entries - Admin only"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        cache_instance = get_cache()
        success = cache_instance.clear()
        
        if success:
            # Log the activity
            admin_id = session.get('user_id')
            ip_address = request.remote_addr
            user_agent = request.headers.get('User-Agent')
            log_activity(
                user_id=admin_id,
                action='clear_cache',
                details="Cleared all cache entries",
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            return jsonify({"message": "Cache cleared successfully"})
        else:
            return jsonify({"error": "Failed to clear cache"}), 500
    
    except Exception as e:
        return jsonify({"error": f"Cache clear failed: {str(e)}"}), 500

@app.route('/admin/cache/warm', methods=['POST'])
def admin_cache_warm():
    """Warm cache with frequently accessed data - Admin only"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        from utils.cache import warm_cache
        warm_cache()
        
        # Log the activity
        admin_id = session.get('user_id')
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=admin_id,
            action='warm_cache',
            details="Warmed cache with frequently accessed data",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return jsonify({"message": "Cache warmed successfully"})
    
    except Exception as e:
        return jsonify({"error": f"Cache warming failed: {str(e)}"}), 500


# ============================================================================
# ADMIN USER MANAGEMENT - Task 11.1 (US-022)
# ============================================================================

@app.route('/admin/users/details', methods=['GET'])
def admin_get_user_details():
    """Get detailed information for all users or a specific user"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    from Database import get_user_details
    
    # Check if specific user_id is requested
    requested_user_id = request.args.get('user_id', type=int)
    
    if requested_user_id:
        # Get details for specific user
        user_details = get_user_details(requested_user_id)
        if not user_details:
            return jsonify({"error": "User not found"}), 404
        return jsonify({"user": user_details})
    else:
        # Get all users with basic details
        users = get_all_users()
        # Enhance with additional details
        detailed_users = []
        for user in users:
            details = get_user_details(user['user_id'])
            if details:
                detailed_users.append(details)
        return jsonify({"users": detailed_users})


@app.route('/admin/users/<int:user_id>', methods=['PUT'])
def admin_update_user_route(user_id):
    """Update user information"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    from Database import admin_update_user, get_user_details
    
    data = request.json
    
    # Extract update fields
    name = data.get('name')
    email = data.get('email')
    role = data.get('role')
    is_active = data.get('is_active')
    
    # Validate role if provided
    if role and role not in ['user', 'admin']:
        return jsonify({"error": "Invalid role. Must be 'user' or 'admin'"}), 400
    
    # Update user
    success = admin_update_user(user_id, name=name, email=email, role=role, is_active=is_active)
    
    if success:
        # Log the activity
        admin_id = session.get('user_id')
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        
        changes = []
        if name: changes.append(f"name={name}")
        if email: changes.append(f"email={email}")
        if role: changes.append(f"role={role}")
        if is_active is not None: changes.append(f"is_active={is_active}")
        
        log_activity(
            user_id=admin_id,
            action='admin_update_user',
            entity_type='user',
            entity_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Updated user: {', '.join(changes)}"
        )
        
        # Get updated user details
        updated_user = get_user_details(user_id)
        
        return jsonify({
            "message": "User updated successfully",
            "user": updated_user
        })
    else:
        return jsonify({"error": "Failed to update user"}), 400


@app.route('/admin/users/<int:user_id>/deactivate', methods=['POST'])
def admin_deactivate_user_route(user_id):
    """Deactivate a user account"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    from Database import deactivate_user, get_user_details
    
    # Prevent admin from deactivating themselves
    if user_id == session.get('user_id'):
        return jsonify({"error": "Cannot deactivate your own account"}), 400
    
    success = deactivate_user(user_id)
    
    if success:
        # Log the activity
        admin_id = session.get('user_id')
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        
        log_activity(
            user_id=admin_id,
            action='admin_deactivate_user',
            entity_type='user',
            entity_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Deactivated user ID: {user_id}"
        )
        
        # Get updated user details
        updated_user = get_user_details(user_id)
        
        return jsonify({
            "message": "User deactivated successfully",
            "user": updated_user
        })
    else:
        return jsonify({"error": "Failed to deactivate user"}), 400


@app.route('/admin/users/<int:user_id>/activate', methods=['POST'])
def admin_activate_user_route(user_id):
    """Activate a user account"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    from Database import activate_user, get_user_details
    
    success = activate_user(user_id)
    
    if success:
        # Log the activity
        admin_id = session.get('user_id')
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        
        log_activity(
            user_id=admin_id,
            action='admin_activate_user',
            entity_type='user',
            entity_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Activated user ID: {user_id}"
        )
        
        # Get updated user details
        updated_user = get_user_details(user_id)
        
        return jsonify({
            "message": "User activated successfully",
            "user": updated_user
        })
    else:
        return jsonify({"error": "Failed to activate user"}), 400


@app.route('/admin/users/<int:user_id>/reset_password', methods=['POST'])
def admin_reset_password_route(user_id):
    """Reset a user's password"""
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    from Database import admin_reset_user_password
    
    data = request.json
    new_password = data.get('new_password')
    
    if not new_password:
        return jsonify({"error": "New password is required"}), 400
    
    # Validate password strength
    if len(new_password) < 8:
        return jsonify({"error": "Password must be at least 8 characters long"}), 400
    
    success = admin_reset_user_password(user_id, new_password)
    
    if success:
        # Log the activity
        admin_id = session.get('user_id')
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        
        log_activity(
            user_id=admin_id,
            action='admin_reset_password',
            entity_type='user',
            entity_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Reset password for user ID: {user_id}"
        )
        
        return jsonify({"message": "Password reset successfully"})
    else:
        return jsonify({"error": "Failed to reset password"}), 400


@app.route('/admin/users/<int:user_id>', methods=['DELETE'])
def admin_delete_user_route(user_id):
    """
    Delete a user account (soft or hard delete)
    Requirements: US-023
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    # Prevent admin from deleting themselves
    if user_id == session.get('user_id'):
        return jsonify({"error": "Cannot delete your own account"}), 400
    
    # Get delete type from query parameter (default to soft delete)
    delete_type = request.args.get('type', 'soft')  # 'soft' or 'hard'
    
    if delete_type not in ['soft', 'hard']:
        return jsonify({"error": "Invalid delete type. Use 'soft' or 'hard'"}), 400
    
    # Get user info before deletion
    user_info = get_user_details(user_id)
    
    if not user_info:
        return jsonify({"error": "User not found"}), 404
    
    # Get deletion info (what will be deleted)
    deletion_info = get_user_deletion_info(user_id)
    
    # Perform deletion
    if delete_type == 'soft':
        success = soft_delete_user(user_id)
        action_name = 'admin_soft_delete_user'
        message = "User soft deleted successfully"
    else:
        success = hard_delete_user(user_id)
        action_name = 'admin_hard_delete_user'
        message = "User permanently deleted"
    
    if success:
        # Log the activity
        admin_id = session.get('user_id')
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        
        log_activity(
            user_id=admin_id,
            action=action_name,
            entity_type='user',
            entity_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Deleted user: {user_info.get('name')} ({user_info.get('email')}) - Type: {delete_type}, Books: {deletion_info.get('book_count', 0)}, Summaries: {deletion_info.get('summary_count', 0)}"
        )
        
        return jsonify({
            "message": message,
            "delete_type": delete_type,
            "deleted_data": deletion_info
        })
    else:
        return jsonify({"error": f"Failed to delete user ({delete_type})"}), 400


@app.route('/admin/users/<int:user_id>/deletion-info', methods=['GET'])
def admin_get_user_deletion_info_route(user_id):
    """
    Get information about what will be deleted if user is removed
    Requirements: US-023
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    user_info = get_user_details(user_id)
    
    if not user_info:
        return jsonify({"error": "User not found"}), 404
    
    deletion_info = get_user_deletion_info(user_id)
    
    return jsonify({
        "user": user_info,
        "deletion_info": deletion_info
    })


@app.route('/admin/users/bulk', methods=['POST'])
def admin_bulk_user_operations():
    """
    Perform bulk operations on multiple users
    Requirements: US-024
    
    Supported actions:
    - delete: Delete multiple users (soft or hard)
    - deactivate: Deactivate multiple users
    - change_role: Change role for multiple users
    - export: Export user data as CSV
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    data = request.json
    action = data.get('action')
    user_ids = data.get('user_ids', [])
    
    if not action:
        return jsonify({"error": "Action is required"}), 400
    
    if not user_ids or not isinstance(user_ids, list):
        return jsonify({"error": "user_ids must be a non-empty array"}), 400
    
    # Validate action
    valid_actions = ['delete', 'deactivate', 'change_role', 'export']
    if action not in valid_actions:
        return jsonify({"error": f"Invalid action. Must be one of: {', '.join(valid_actions)}"}), 400
    
    results = {
        'success': [],
        'failed': [],
        'total': len(user_ids)
    }
    
    # Perform the requested action
    if action == 'delete':
        delete_type = data.get('delete_type', 'soft')  # soft or hard
        
        if delete_type not in ['soft', 'hard']:
            return jsonify({"error": "delete_type must be 'soft' or 'hard'"}), 400
        
        for uid in user_ids:
            try:
                # Prevent admin from deleting themselves
                if uid == session.get('user_id'):
                    results['failed'].append({
                        'user_id': uid,
                        'reason': 'Cannot delete your own account'
                    })
                    continue
                
                # Perform deletion
                if delete_type == 'soft':
                    success = soft_delete_user(uid)
                else:
                    success = hard_delete_user(uid)
                
                if success:
                    results['success'].append(uid)
                    
                    # Log the activity
                    ip_address = request.remote_addr
                    user_agent = request.headers.get('User-Agent')
                    log_activity(
                        user_id=session.get('user_id'),
                        action=f'bulk_{delete_type}_delete_user',
                        entity_type='user',
                        entity_id=uid,
                        ip_address=ip_address,
                        user_agent=user_agent,
                        details=f"Bulk {delete_type} delete"
                    )
                else:
                    results['failed'].append({
                        'user_id': uid,
                        'reason': 'Delete operation failed'
                    })
            except Exception as e:
                results['failed'].append({
                    'user_id': uid,
                    'reason': str(e)
                })
    
    elif action == 'deactivate':
        for uid in user_ids:
            try:
                # Prevent admin from deactivating themselves
                if uid == session.get('user_id'):
                    results['failed'].append({
                        'user_id': uid,
                        'reason': 'Cannot deactivate your own account'
                    })
                    continue
                
                success = deactivate_user(uid)
                
                if success:
                    results['success'].append(uid)
                    
                    # Log the activity
                    ip_address = request.remote_addr
                    user_agent = request.headers.get('User-Agent')
                    log_activity(
                        user_id=session.get('user_id'),
                        action='bulk_deactivate_user',
                        entity_type='user',
                        entity_id=uid,
                        ip_address=ip_address,
                        user_agent=user_agent,
                        details="Bulk deactivate"
                    )
                else:
                    results['failed'].append({
                        'user_id': uid,
                        'reason': 'Deactivate operation failed'
                    })
            except Exception as e:
                results['failed'].append({
                    'user_id': uid,
                    'reason': str(e)
                })
    
    elif action == 'change_role':
        new_role = data.get('new_role')
        
        if not new_role or new_role not in ['user', 'admin']:
            return jsonify({"error": "new_role must be 'user' or 'admin'"}), 400
        
        for uid in user_ids:
            try:
                # Prevent admin from changing their own role
                if uid == session.get('user_id'):
                    results['failed'].append({
                        'user_id': uid,
                        'reason': 'Cannot change your own role'
                    })
                    continue
                
                success = admin_update_user(uid, role=new_role)
                
                if success:
                    results['success'].append(uid)
                    
                    # Log the activity
                    ip_address = request.remote_addr
                    user_agent = request.headers.get('User-Agent')
                    log_activity(
                        user_id=session.get('user_id'),
                        action='bulk_change_role',
                        entity_type='user',
                        entity_id=uid,
                        ip_address=ip_address,
                        user_agent=user_agent,
                        details=f"Bulk change role to {new_role}"
                    )
                else:
                    results['failed'].append({
                        'user_id': uid,
                        'reason': 'Role change operation failed'
                    })
            except Exception as e:
                results['failed'].append({
                    'user_id': uid,
                    'reason': str(e)
                })
    
    elif action == 'export':
        # Export user data as CSV
        import csv
        import io
        from flask import make_response
        
        try:
            # Get user details for all selected users
            users_data = []
            for uid in user_ids:
                user_info = get_user_details(uid)
                if user_info:
                    users_data.append(user_info)
                    results['success'].append(uid)
                else:
                    results['failed'].append({
                        'user_id': uid,
                        'reason': 'User not found'
                    })
            
            if not users_data:
                return jsonify({"error": "No valid users to export"}), 400
            
            # Create CSV
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=[
                'user_id', 'name', 'email', 'role', 'is_active', 
                'last_login', 'created_at', 'book_count', 'summary_count'
            ])
            writer.writeheader()
            
            for user in users_data:
                writer.writerow({
                    'user_id': user.get('user_id'),
                    'name': user.get('name'),
                    'email': user.get('email'),
                    'role': user.get('role'),
                    'is_active': user.get('is_active'),
                    'last_login': user.get('last_login'),
                    'created_at': user.get('created_at'),
                    'book_count': user.get('book_count', 0),
                    'summary_count': user.get('summary_count', 0)
                })
            
            # Create response with CSV file
            response = make_response(output.getvalue())
            response.headers['Content-Type'] = 'text/csv'
            response.headers['Content-Disposition'] = 'attachment; filename=users_export.csv'
            
            # Log the activity
            ip_address = request.remote_addr
            user_agent = request.headers.get('User-Agent')
            log_activity(
                user_id=session.get('user_id'),
                action='bulk_export_users',
                entity_type='user',
                entity_id=None,
                ip_address=ip_address,
                user_agent=user_agent,
                details=f"Exported {len(users_data)} users"
            )
            
            return response
        
        except Exception as e:
            return jsonify({"error": f"Export failed: {str(e)}"}), 500
    
    return jsonify({
        "message": f"Bulk {action} completed",
        "results": results
    })


# ============================================================================
# USER PROFILE MANAGEMENT - Task 5.1 (US-008)
# ============================================================================

@app.route('/profile', methods=['GET'])
def get_profile():
    """Get user profile information"""
    user_id = session.get('user_id')

    if not user_id:
        return jsonify({"error": "Not logged in"}), 401

    from Database import get_user_profile

    # Get user basic info
    user = get_user_by_id(user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    # Get user profile (may not exist yet)
    profile = get_user_profile(user_id)

    # Combine user and profile data
    profile_data = {
        'user_id': user['user_id'],
        'name': user['name'],
        'email': user['email'],
        'role': user['role'],
        'profile_picture': profile.get('profile_picture') if profile else None,
        'theme_preference': profile.get('theme_preference', 'dark') if profile else 'dark',
        'font_size': profile.get('font_size', 'medium') if profile else 'medium',
        'bio': profile.get('bio') if profile else None
    }

    return jsonify({"profile": profile_data})

@app.route('/profile', methods=['PUT'])
def update_profile():
    """Update user profile information"""
    user_id = session.get('user_id')

    if not user_id:
        return jsonify({"error": "Not logged in"}), 401

    from Database import (
        get_user_profile,
        create_user_profile,
        update_user_profile,
        update_user_info
    )

    data = request.json

    # Update basic user info (name, email)
    name = data.get('name')
    email = data.get('email')

    if name or email:
        # Check if email is already taken by another user
        if email:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT user_id FROM users
                WHERE email = %s AND user_id != %s
            """, (email, user_id))
            existing_user = cursor.fetchone()
            cursor.close()
            conn.close()

            if existing_user:
                return jsonify({"error": "Email already in use"}), 400

        update_user_info(user_id, name=name, email=email)

        # Update session name if changed
        if name:
            session['name'] = name

    # Update profile settings
    theme_preference = data.get('theme_preference')
    font_size = data.get('font_size')
    bio = data.get('bio')

    # Check if profile exists
    profile = get_user_profile(user_id)

    if not profile:
        # Create profile if it doesn't exist
        create_user_profile(
            user_id=user_id,
            theme_preference=theme_preference or 'dark',
            font_size=font_size or 'medium',
            bio=bio
        )
    else:
        # Update existing profile
        update_user_profile(
            user_id=user_id,
            theme_preference=theme_preference,
            font_size=font_size,
            bio=bio
        )

    # Log the activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')
    log_activity(
        user_id=user_id,
        action='update_profile',
        entity_type='user',
        entity_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details="Updated profile information"
    )

    return jsonify({"message": "Profile updated successfully"})

@app.route('/profile/picture', methods=['POST'])
def upload_profile_picture():
    """Upload profile picture"""
    user_id = session.get('user_id')

    if not user_id:
        return jsonify({"error": "Not logged in"}), 401

    from Database import get_user_profile, create_user_profile, update_user_profile
    from werkzeug.utils import secure_filename
    import uuid

    # Check if file is in request
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400

    # Validate file type
    allowed_extensions = {'png', 'jpg', 'jpeg', 'gif'}
    filename = file.filename.lower()

    if not ('.' in filename and filename.rsplit('.', 1)[1] in allowed_extensions):
        return jsonify({"error": "Invalid file type. Allowed: PNG, JPG, JPEG, GIF"}), 400

    # Validate file size (max 5MB)
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)

    if file_size > 5 * 1024 * 1024:  # 5MB
        return jsonify({"error": "File too large. Maximum size: 5MB"}), 400

    # Create uploads directory if it doesn't exist
    upload_dir = os.path.join('static', 'uploads', 'profiles')
    os.makedirs(upload_dir, exist_ok=True)

    # Generate unique filename
    file_ext = filename.rsplit('.', 1)[1]
    unique_filename = f"{user_id}_{uuid.uuid4().hex}.{file_ext}"
    file_path = os.path.join(upload_dir, unique_filename)

    # Save file
    file.save(file_path)

    # Update profile with new picture path
    profile_picture_url = f"/static/uploads/profiles/{unique_filename}"

    profile = get_user_profile(user_id)

    if not profile:
        create_user_profile(user_id=user_id, profile_picture=profile_picture_url)
    else:
        # Delete old profile picture if exists
        if profile['profile_picture']:
            old_file_path = profile['profile_picture'].lstrip('/')
            if os.path.exists(old_file_path):
                try:
                    os.remove(old_file_path)
                except Exception:
                    # Ignore errors when deleting old profile picture
                    pass

        update_user_profile(user_id=user_id, profile_picture=profile_picture_url)

    # Log the activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')
    log_activity(
        user_id=user_id,
        action='upload_profile_picture',
        entity_type='user',
        entity_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details=f"Uploaded profile picture: {unique_filename}"
    )

    return jsonify({
        "message": "Profile picture uploaded successfully",
        "profile_picture": profile_picture_url
    })

# ============================================================================
# THEME MANAGEMENT - Task 10.1 (US-020)
# ============================================================================

@app.route('/api/update-theme', methods=['POST'])
def update_theme():
    """Update user theme preference"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import get_user_profile, create_user_profile, update_user_profile
    
    data = request.json
    theme = data.get('theme', 'dark')
    
    # Validate theme value
    if theme not in ['dark', 'light']:
        return jsonify({"error": "Invalid theme value"}), 400
    
    try:
        # Check if profile exists
        profile = get_user_profile(user_id)
        
        if not profile:
            # Create profile with theme preference
            create_user_profile(user_id, theme_preference=theme)
        else:
            # Update existing profile
            update_user_profile(user_id, theme_preference=theme)
        
        return jsonify({
            "success": True,
            "message": "Theme preference updated successfully",
            "theme": theme
        })
    
    except Exception as e:
        print(f"Error updating theme: {str(e)}")
        return jsonify({"error": "Failed to update theme preference"}), 500

@app.route('/api/get-theme', methods=['GET'])
def get_theme():
    """Get user theme preference"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"theme": "dark"})
    
    from Database import get_user_profile
    
    try:
        profile = get_user_profile(user_id)
        
        if profile and profile.get('theme_preference'):
            return jsonify({"theme": profile['theme_preference']})
        else:
            return jsonify({"theme": "dark"})
    
    except Exception as e:
        print(f"Error getting theme: {str(e)}")
        return jsonify({"theme": "dark"})

# ============================================================================
# PASSWORD MANAGEMENT - Task 5.2 & 5.3 (US-009, US-010)
# ============================================================================

@app.route('/change_password', methods=['POST'])
def change_password():
    """Change user password"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import update_user_password, get_connection, get_user_by_id, log_activity
    import hashlib
    import re
    
    data = request.json
    
    current_password = data.get('current_password')
    new_password = data.get('new_password')
    confirm_password = data.get('confirm_password')
    
    if not current_password or not new_password or not confirm_password:
        return jsonify({"error": "All fields are required"}), 400
    
    # Verify new password matches confirmation
    if new_password != confirm_password:
        return jsonify({"error": "New passwords do not match"}), 400
    
    # Validate password strength
    if len(new_password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400
    
    if not re.search(r'[A-Z]', new_password):
        return jsonify({"error": "Password must contain at least one uppercase letter"}), 400
    
    if not re.search(r'[a-z]', new_password):
        return jsonify({"error": "Password must contain at least one lowercase letter"}), 400
    
    if not re.search(r'[0-9]', new_password):
        return jsonify({"error": "Password must contain at least one number"}), 400
    
    # Verify current password
    user = get_user_by_id(user_id)
    hashed_current = hashlib.sha256(current_password.encode()).hexdigest()
    
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT user_id FROM users 
        WHERE user_id = %s AND password = %s
    """, (user_id, hashed_current))
    
    if not cursor.fetchone():
        cursor.close()
        conn.close()
        return jsonify({"error": "Current password is incorrect"}), 401
    
    cursor.close()
    conn.close()
    
    # Update password
    update_user_password(user_id, new_password)
    
    # Log the activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')
    log_activity(
        user_id=user_id,
        action='change_password',
        entity_type='user',
        entity_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details="Password changed successfully"
    )
    
    return jsonify({"message": "Password changed successfully"})

@app.route('/forgot_password', methods=['POST'])
def forgot_password():
    """Initiate password reset process"""
    data = request.json
    email = data.get('email')
    
    if not email:
        return jsonify({"error": "Email is required"}), 400
    
    from Database import create_password_reset_token, get_connection, log_activity
    import secrets
    from datetime import datetime, timedelta
    
    # Check if user exists
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT user_id, name FROM users WHERE email = %s
    """, (email,))
    
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    # Always return success to prevent email enumeration
    if not user:
        return jsonify({"message": "If the email exists, a reset link has been sent"})
    
    # Generate reset token
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now() + timedelta(hours=1)
    
    # Store token in database
    create_password_reset_token(user['user_id'], token, expires_at)
    
    # In production, send email here
    # For now, just return the token (in production, this would be sent via email)
    reset_link = f"/reset_password/{token}"
    
    # Log the activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')
    log_activity(
        user_id=user['user_id'],
        action='request_password_reset',
        entity_type='user',
        entity_id=user['user_id'],
        ip_address=ip_address,
        user_agent=user_agent,
        details=f"Password reset requested for email: {email}"
    )
    
    return jsonify({
        "message": "If the email exists, a reset link has been sent",
        "reset_link": reset_link  # Remove this in production
    })

@app.route('/reset_password/<token>', methods=['GET'])
def verify_reset_token(token):
    """Verify password reset token and render reset page"""
    from Database import get_password_reset_token
    from datetime import datetime
    
    # Check if this is an API request (AJAX) or browser request
    if request.headers.get('Content-Type') == 'application/json' or request.is_json:
        # API request - return JSON
        reset_request = get_password_reset_token(token)
        
        if not reset_request:
            return jsonify({"error": "Invalid or expired reset token"}), 400
        
        # Check if token is expired
        if reset_request['expires_at'] < datetime.now():
            return jsonify({"error": "Reset token has expired"}), 400
        
        # Check if token was already used
        if reset_request['used']:
            return jsonify({"error": "Reset token has already been used"}), 400
        
        return jsonify({
            "message": "Token is valid",
            "email": reset_request['email']
        })
    else:
        # Browser request - render template
        return render_template('reset_password.html', token=token)

@app.route('/reset_password', methods=['POST'])
def reset_password():
    """Reset password using token"""
    data = request.json
    token = data.get('token')
    new_password = data.get('new_password')
    confirm_password = data.get('confirm_password')
    
    if not token or not new_password or not confirm_password:
        return jsonify({"error": "All fields are required"}), 400
    
    # Verify passwords match
    if new_password != confirm_password:
        return jsonify({"error": "Passwords do not match"}), 400
    
    # Validate password strength
    import re
    
    if len(new_password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400
    
    if not re.search(r'[A-Z]', new_password):
        return jsonify({"error": "Password must contain at least one uppercase letter"}), 400
    
    if not re.search(r'[a-z]', new_password):
        return jsonify({"error": "Password must contain at least one lowercase letter"}), 400
    
    if not re.search(r'[0-9]', new_password):
        return jsonify({"error": "Password must contain at least one number"}), 400
    
    from Database import get_password_reset_token, mark_reset_token_used, update_user_password
    from datetime import datetime
    
    # Verify token
    reset_request = get_password_reset_token(token)
    
    if not reset_request:
        return jsonify({"error": "Invalid or expired reset token"}), 400
    
    # Check if token is expired
    if reset_request['expires_at'] < datetime.now():
        return jsonify({"error": "Reset token has expired"}), 400
    
    # Check if token was already used
    if reset_request['used']:
        return jsonify({"error": "Reset token has already been used"}), 400
    
    # Update password
    update_user_password(reset_request['user_id'], new_password)
    
    # Mark token as used
    mark_reset_token_used(token)
    
    # Log the activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')
    log_activity(
        user_id=reset_request['user_id'],
        action='reset_password',
        entity_type='user',
        entity_id=reset_request['user_id'],
        ip_address=ip_address,
        user_agent=user_agent,
        details="Password reset successfully"
    )
    
    return jsonify({"message": "Password reset successfully"})


# ============================================================================
# Mindmap Sharing Endpoints (Task 14.2 - US-031)
# ============================================================================

@app.route('/mindmap/<int:summary_id>/share', methods=['POST'])
def share_mindmap(summary_id):
    """Create a shareable link for a mindmap - US-031"""
    try:
        user_id = session.get('user_id')
        
        if not user_id:
            return jsonify({"error": "Not logged in"}), 401
        
        data = request.get_json()
        
        # Validate that the summary exists and belongs to the user
        summary_data = get_mindmap_data_for_share(summary_id)
        if not summary_data:
            return jsonify({"error": "Summary not found"}), 404
        
        # Get parameters from request
        is_public = data.get('is_public', True)
        expiration = data.get('expiration', 'never')  # '1d', '7d', '30d', 'never'
        
        # Calculate expiration timestamp
        expires_at = None
        if expiration != 'never':
            from datetime import datetime, timedelta
            if expiration == '1d':
                expires_at = datetime.now() + timedelta(days=1)
            elif expiration == '7d':
                expires_at = datetime.now() + timedelta(days=7)
            elif expiration == '30d':
                expires_at = datetime.now() + timedelta(days=30)
        
        # Create shared link
        link = create_shared_link(
            user_id=user_id,
            entity_type='mindmap',
            entity_id=summary_id,
            is_public=is_public,
            expires_at=expires_at
        )
        
        if not link:
            return jsonify({"error": "Failed to create shared link"}), 500
        
        # Log activity
        log_activity(
            user_id=user_id,
            action='share_mindmap',
            entity_type='summary',
            entity_id=summary_id,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            details=f"Created {'public' if is_public else 'private'} share link with expiration: {expiration}"
        )
        
        # Generate full shareable URL
        share_url = f"{request.host_url}shared/mindmap/{link['token']}"
        
        return jsonify({
            "message": "Share link created successfully",
            "link_id": link['link_id'],
            "token": link['token'],
            "share_url": share_url,
            "is_public": is_public,
            "expires_at": link['expires_at'].isoformat() if link['expires_at'] else None
        })
        
    except Exception as e:
        print(f"Error sharing mindmap: {e}")
        return jsonify({"error": f"Failed to share mindmap: {str(e)}"}), 500


@app.route('/shared/mindmap/<token>', methods=['GET'])
def view_shared_mindmap(token):
    """View a shared mindmap (public endpoint, no auth required) - US-031"""
    try:
        # Get shared link details
        link = get_shared_link(token)
        
        if not link:
            return render_template('error.html', 
                                 error_message="This link is invalid, expired, or has been revoked."), 404
        
        # Check if link is private and user is not logged in
        if not link['is_public'] and 'user_id' not in session:
            return redirect(url_for('user_login', next=request.url))
        
        # Get mindmap data
        summary_data = get_mindmap_data_for_share(link['entity_id'])
        
        if not summary_data:
            return render_template('error.html', 
                                 error_message="The shared content is no longer available."), 404
        
        # Generate mindmap from summary
        from model import generate_mindmap
        mindmap_data = generate_mindmap(summary_data['summary_text'])
        
        # Render shared mindmap view
        return render_template('shared_mindmap.html',
                             book_title=summary_data['book_title'],
                             summary_text=summary_data['summary_text'],
                             mindmap_data=mindmap_data,
                             creator_name=link['creator_name'],
                             created_at=summary_data['created_at'],
                             view_count=link['view_count'])
        
    except Exception as e:
        print(f"Error viewing shared mindmap: {e}")
        return render_template('error.html', 
                             error_message="An error occurred while loading the shared mindmap."), 500


@app.route('/mindmap/share/<int:link_id>/revoke', methods=['POST'])
@login_required
def revoke_mindmap_share(link_id):
    """Revoke a shared mindmap link - US-031"""
    try:
        user_id = session.get('user_id')
        
        # Revoke the link
        success = revoke_shared_link(link_id, user_id)
        
        if not success:
            return jsonify({"error": "Failed to revoke link. Link not found or you don't have permission."}), 404
        
        # Log activity
        log_activity(
            user_id=user_id,
            action='revoke_share_link',
            entity_type='shared_link',
            entity_id=link_id,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            details="Revoked mindmap share link"
        )
        
        return jsonify({"message": "Share link revoked successfully"})
        
    except Exception as e:
        print(f"Error revoking share link: {e}")
        return jsonify({"error": f"Failed to revoke link: {str(e)}"}), 500


@app.route('/mindmap/shares', methods=['GET'])
@login_required
def get_mindmap_shares():
    """Get all shared links created by the user - US-031"""
    try:
        user_id = session.get('user_id')
        
        # Get all mindmap shares for this user
        shares = get_user_shared_links(user_id, entity_type='mindmap')
        
        # Format the response
        formatted_shares = []
        for share in shares:
            formatted_shares.append({
                'link_id': share['link_id'],
                'entity_id': share['entity_id'],
                'token': share['token'],
                'share_url': f"{request.host_url}shared/mindmap/{share['token']}",
                'is_public': share['is_public'],
                'expires_at': share['expires_at'].isoformat() if share['expires_at'] else None,
                'view_count': share['view_count'],
                'is_revoked': share['is_revoked'],
                'created_at': share['created_at'].isoformat()
            })
        
        return jsonify({"shares": formatted_shares})
        
    except Exception as e:
        print(f"Error getting mindmap shares: {e}")
        return jsonify({"error": f"Failed to get shares: {str(e)}"}), 500


# ============================================================================
# MINDMAP COLOR SCHEME MANAGEMENT - Task 15.1 (US-032)
# ============================================================================

@app.route('/mindmap/color-schemes', methods=['GET'])
def get_color_schemes():
    """Get all available color schemes (predefined + user's custom) - US-032"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import get_predefined_color_schemes, get_user_mindmap_color_scheme
    
    # Get all predefined schemes
    predefined_schemes = get_predefined_color_schemes()
    
    # Get user's current scheme
    current_scheme = get_user_mindmap_color_scheme(user_id)
    
    # Format response
    schemes_list = []
    for scheme_id, scheme_data in predefined_schemes.items():
        schemes_list.append({
            'id': scheme_id,
            'name': scheme_data['name'],
            'description': scheme_data['description'],
            'colors': scheme_data['colors']
        })
    
    return jsonify({
        "schemes": schemes_list,
        "current_scheme": current_scheme
    })


@app.route('/mindmap/color-scheme', methods=['GET'])
def get_user_color_scheme():
    """Get the user's current mindmap color scheme - US-032"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import get_user_mindmap_color_scheme
    
    # Get user's current scheme
    scheme = get_user_mindmap_color_scheme(user_id)
    
    return jsonify({"color_scheme": scheme})


@app.route('/mindmap/color-scheme', methods=['PUT'])
def update_color_scheme():
    """Update the user's mindmap color scheme - US-032"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import (
        update_user_mindmap_color_scheme,
        validate_custom_color_scheme,
        get_predefined_color_schemes
    )
    
    data = request.json
    
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    scheme_name = data.get('scheme_name')
    custom_colors = data.get('custom_colors')
    
    if not scheme_name:
        return jsonify({"error": "scheme_name is required"}), 400
    
    # Validate scheme name
    predefined_schemes = get_predefined_color_schemes()
    valid_scheme_names = list(predefined_schemes.keys()) + ['custom']
    
    if scheme_name not in valid_scheme_names:
        return jsonify({
            "error": f"Invalid scheme_name. Must be one of: {', '.join(valid_scheme_names)}"
        }), 400
    
    # If custom scheme, validate custom colors
    if scheme_name == 'custom':
        if not custom_colors:
            return jsonify({"error": "custom_colors is required when scheme_name is 'custom'"}), 400
        
        # Validate custom colors
        is_valid, error_message = validate_custom_color_scheme(custom_colors)
        
        if not is_valid:
            return jsonify({"error": f"Invalid custom colors: {error_message}"}), 400
    
    # Update the color scheme
    success = update_user_mindmap_color_scheme(user_id, scheme_name, custom_colors)
    
    if not success:
        return jsonify({"error": "Failed to update color scheme"}), 500
    
    # Log the activity
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')
    log_activity(
        user_id=user_id,
        action='update_mindmap_color_scheme',
        entity_type='user_profile',
        entity_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details=f"Changed mindmap color scheme to: {scheme_name}"
    )
    
    return jsonify({
        "message": "Color scheme updated successfully",
        "scheme_name": scheme_name
    })


@app.route('/mindmap/color-scheme/preview', methods=['POST'])
def preview_color_scheme():
    """Preview a color scheme without saving - US-032"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import get_predefined_color_schemes, validate_custom_color_scheme
    
    data = request.json
    
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    scheme_name = data.get('scheme_name')
    custom_colors = data.get('custom_colors')
    
    if not scheme_name:
        return jsonify({"error": "scheme_name is required"}), 400
    
    # Get predefined schemes
    predefined_schemes = get_predefined_color_schemes()
    
    # If it's a predefined scheme, return it
    if scheme_name in predefined_schemes:
        return jsonify({
            "preview": predefined_schemes[scheme_name]
        })
    
    # If it's custom, validate and return
    if scheme_name == 'custom':
        if not custom_colors:
            return jsonify({"error": "custom_colors is required for preview"}), 400
        
        # Validate custom colors
        is_valid, error_message = validate_custom_color_scheme(custom_colors)
        
        if not is_valid:
            return jsonify({"error": f"Invalid custom colors: {error_message}"}), 400
        
        return jsonify({
            "preview": {
                'name': 'Custom',
                'description': 'User-defined custom colors',
                'colors': custom_colors
            }
        })
    
    return jsonify({"error": "Invalid scheme_name"}), 400


# ============================================================================
# Mindmap Layout Endpoints (Task 15.2 - US-033)
# ============================================================================

@app.route('/mindmap/layout', methods=['GET'])
def get_user_layout():
    """Get the user's current mindmap layout preference - US-033"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import get_user_mindmap_layout
    
    layout = get_user_mindmap_layout(user_id)
    
    return jsonify({"layout": layout})


@app.route('/mindmap/layout', methods=['PUT'])
def update_layout():
    """Update the user's mindmap layout preference - US-033"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import update_user_mindmap_layout
    
    data = request.json
    
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    layout = data.get('layout')
    
    if not layout:
        return jsonify({"error": "layout is required"}), 400
    
    # Validate layout
    valid_layouts = ['radial', 'tree-vertical', 'tree-horizontal', 'force-directed', 'circular']
    if layout not in valid_layouts:
        return jsonify({"error": f"Invalid layout. Must be one of: {', '.join(valid_layouts)}"}), 400
    
    # Update layout preference
    success = update_user_mindmap_layout(user_id, layout)
    
    if success:
        return jsonify({
            "message": "Layout preference updated successfully",
            "layout": layout
        })
    else:
        return jsonify({"error": "Failed to update layout preference"}), 500


# ============================================================================
# MINDMAP EDITING - US-034
# ============================================================================

@app.route('/mindmap/<int:summary_id>/save', methods=['POST'])
def save_mindmap_edits(summary_id):
    """Save edited mindmap data to database - US-034"""
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    from Database import save_mindmap_data, get_summary_by_id
    
    # Verify the summary belongs to the user
    summary = get_summary_by_id(summary_id, user_id)
    if not summary:
        return jsonify({"error": "Summary not found or access denied"}), 404
    
    data = request.json
    
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    mindmap_data = data.get('mindmap_data')
    
    if not mindmap_data:
        return jsonify({"error": "mindmap_data is required"}), 400
    
    # Validate mindmap_data structure (basic validation)
    if not isinstance(mindmap_data, dict) or 'name' not in mindmap_data:
        return jsonify({"error": "Invalid mindmap_data structure"}), 400
    
    # Save mindmap data
    success = save_mindmap_data(summary_id, mindmap_data)
    
    if success:
        # Log activity
        from Database import log_activity
        log_activity(
            user_id=user_id,
            action='edit_mindmap',
            entity_type='summary',
            entity_id=summary_id,
            details='Edited and saved mindmap'
        )
        
        return jsonify({
            "success": True,
            "message": "Mindmap saved successfully"
        })
    else:
        return jsonify({
            "success": False,
            "error": "Failed to save mindmap"
        }), 500


# Diagnostic route for troubleshooting
@app.route('/session_check')
def session_check():
    """Diagnostic page to check session and test add_book"""
    return render_template('session_check.html')


# ============================================================================
# Quiz Endpoints (Task 16.2 - US-035, US-036)
# ============================================================================

@app.route('/quiz/generate', methods=['POST'])
def generate_quiz():
    """
    Generate and store a quiz from a summary - US-035, US-036
    
    Request body:
    {
        "summary_id": int,
        "num_questions": int (5, 10, 15, or 20),
        "difficulty": str ("easy", "medium", or "hard"),
        "question_types": list of str (["multiple_choice", "true_false", "fill_blank"])
    }
    
    Returns:
    {
        "quiz_id": int,
        "quiz": {quiz data with questions},
        "message": str
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    data = request.json
    
    # Get parameters
    summary_id = data.get('summary_id')
    num_questions = data.get('num_questions', 10)
    difficulty = data.get('difficulty', 'medium')
    question_types = data.get('question_types', ['multiple_choice'])
    
    # Validate required parameters
    if not summary_id:
        return jsonify({"error": "summary_id is required"}), 400
    
    # Validate num_questions
    if num_questions not in [5, 10, 15, 20]:
        return jsonify({"error": "num_questions must be 5, 10, 15, or 20"}), 400
    
    # Validate difficulty
    if difficulty not in ['easy', 'medium', 'hard']:
        return jsonify({"error": "difficulty must be 'easy', 'medium', or 'hard'"}), 400
    
    # Validate question_types
    valid_types = ['multiple_choice', 'true_false', 'fill_blank']
    if not isinstance(question_types, list) or not question_types:
        return jsonify({"error": "question_types must be a non-empty list"}), 400
    
    for qtype in question_types:
        if qtype not in valid_types:
            return jsonify({"error": f"Invalid question type: {qtype}"}), 400
    
    try:
        # Get the summary and verify user owns it
        summary = get_summary_by_id(summary_id, user_id)
        
        if not summary:
            return jsonify({"error": "Summary not found or access denied"}), 404
        
        # Generate quiz questions using the internal module function
        questions = generate_quiz_questions(
            summary_text=summary['summary_text'],
            num_questions=num_questions,
            difficulty=difficulty,
            question_types=question_types
        )
        
        if not questions:
            return jsonify({"error": "Failed to generate quiz questions"}), 500
        
        # Convert question_types list to comma-separated string for storage
        question_types_str = ','.join(question_types)
        
        # Save quiz to database
        quiz_id = save_quiz(
            summary_id=summary_id,
            user_id=user_id,
            num_questions=num_questions,
            difficulty=difficulty,
            question_types=question_types_str
        )
        
        if not quiz_id:
            return jsonify({"error": "Failed to save quiz"}), 500
        
        # Save each question
        for i, question in enumerate(questions):
            question_id = save_quiz_question(
                quiz_id=quiz_id,
                question_data=question,
                order=i + 1
            )
            
            if not question_id:
                # If saving a question fails, we should still return the quiz
                # but log the error
                print(f"Warning: Failed to save question {i+1} for quiz {quiz_id}")
        
        # Get the complete quiz with all questions
        quiz = get_quiz_by_id(quiz_id, user_id)
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='generate_quiz',
            entity_type='quiz',
            entity_id=quiz_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Generated quiz with {num_questions} questions, difficulty: {difficulty}"
        )
        
        return jsonify({
            "quiz_id": quiz_id,
            "quiz": quiz,
            "message": "Quiz generated successfully"
        }), 201
        
    except ValueError as e:
        # Handle quiz generation errors (e.g., summary too short)
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        print(f"Error generating quiz: {e}")
        return jsonify({"error": f"Failed to generate quiz: {str(e)}"}), 500


@app.route('/quiz/<int:quiz_id>', methods=['GET'])
def get_quiz(quiz_id):
    """
    Get a quiz by ID with all questions - US-035
    
    Returns:
    {
        "quiz": {quiz data with questions}
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    try:
        quiz = get_quiz_by_id(quiz_id, user_id)
        
        if not quiz:
            return jsonify({"error": "Quiz not found or access denied"}), 404
        
        return jsonify({"quiz": quiz})
        
    except Exception as e:
        print(f"Error getting quiz: {e}")
        return jsonify({"error": f"Failed to get quiz: {str(e)}"}), 500


@app.route('/summary/<int:summary_id>/quizzes', methods=['GET'])
def get_summary_quizzes(summary_id):
    """
    Get all quizzes for a specific summary - US-035
    
    Returns:
    {
        "quizzes": [list of quiz objects]
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    try:
        # Verify user owns the summary
        summary = get_summary_by_id(summary_id, user_id)
        
        if not summary:
            return jsonify({"error": "Summary not found or access denied"}), 404
        
        quizzes = get_quizzes_by_summary(summary_id, user_id)
        
        return jsonify({"quizzes": quizzes})
        
    except Exception as e:
        print(f"Error getting quizzes for summary: {e}")
        return jsonify({"error": f"Failed to get quizzes: {str(e)}"}), 500


@app.route('/quizzes', methods=['GET'])
def get_user_quizzes():
    """
    Get all quizzes for the current user with pagination - US-039
    
    Query parameters:
    - page: Page number (default: 1)
    - per_page: Items per page (default: 10)
    
    Returns:
    {
        "quizzes": [list of quiz objects],
        "pagination": {pagination metadata}
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Calculate offset
        offset = (page - 1) * per_page
        
        # Get quizzes with pagination
        quizzes = get_quizzes_by_user(user_id, limit=per_page, offset=offset)
        
        # Get total count for pagination
        all_quizzes = get_quizzes_by_user(user_id)
        total_count = len(all_quizzes)
        
        # Calculate pagination metadata
        from Database import calculate_pagination
        pagination = calculate_pagination(total_count, page, per_page)
        
        return jsonify({
            "quizzes": quizzes,
            "pagination": pagination
        })
        
    except Exception as e:
        print(f"Error getting user quizzes: {e}")
        return jsonify({"error": f"Failed to get quizzes: {str(e)}"}), 500


@app.route('/quiz/<int:quiz_id>', methods=['DELETE'])
def delete_quiz_route(quiz_id):
    """
    Delete a quiz - US-039
    
    Returns:
    {
        "message": "Quiz deleted successfully"
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    try:
        success = delete_quiz(quiz_id, user_id)
        
        if not success:
            return jsonify({"error": "Quiz not found or access denied"}), 404
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='delete_quiz',
            entity_type='quiz',
            entity_id=quiz_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Deleted quiz {quiz_id}"
        )
        
        return jsonify({"message": "Quiz deleted successfully"})
        
    except Exception as e:
        print(f"Error deleting quiz: {e}")
        return jsonify({"error": f"Failed to delete quiz: {str(e)}"}), 500


# ============================================================================
# QUIZ EDITING ENDPOINTS - Task 18.1
# Requirements: US-040
# ============================================================================

@app.route('/quiz/<int:quiz_id>/question/<int:question_id>', methods=['PUT'])
def edit_quiz_question(quiz_id, question_id):
    """
    Edit a quiz question - US-040
    
    Request body:
    {
        "question_text": "Updated question text?",
        "options": ["Option A", "Option B", "Option C", "Option D"],
        "correct_answer": "Option A",
        "explanation": "Updated explanation"
    }
    
    Returns:
    {
        "message": "Question updated successfully",
        "question_id": 123
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    try:
        from Database import update_quiz_question
        
        data = request.json
        question_text = data.get('question_text')
        options = data.get('options')
        correct_answer = data.get('correct_answer')
        explanation = data.get('explanation')
        
        # Validate that at least one field is being updated
        if not any([question_text, options, correct_answer, explanation]):
            return jsonify({"error": "No fields to update"}), 400
        
        # Update the question
        success = update_quiz_question(
            question_id=question_id,
            user_id=user_id,
            question_text=question_text,
            options=options,
            correct_answer=correct_answer,
            explanation=explanation
        )
        
        if not success:
            return jsonify({"error": "Question not found or access denied"}), 404
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='edit_quiz_question',
            entity_type='quiz_question',
            entity_id=question_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Edited question {question_id} in quiz {quiz_id}"
        )
        
        return jsonify({
            "message": "Question updated successfully",
            "question_id": question_id
        })
        
    except Exception as e:
        print(f"Error editing quiz question: {e}")
        return jsonify({"error": f"Failed to edit question: {str(e)}"}), 500


@app.route('/quiz/<int:quiz_id>/question/<int:question_id>/revert', methods=['POST'])
def revert_quiz_question(quiz_id, question_id):
    """
    Revert a quiz question to its original AI-generated version - US-040
    
    Returns:
    {
        "message": "Question reverted to original",
        "question_id": 123
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    try:
        from Database import revert_quiz_question_to_original
        
        success = revert_quiz_question_to_original(question_id, user_id)
        
        if not success:
            return jsonify({"error": "Question not found, access denied, or no original version available"}), 404
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='revert_quiz_question',
            entity_type='quiz_question',
            entity_id=question_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Reverted question {question_id} in quiz {quiz_id} to original"
        )
        
        return jsonify({
            "message": "Question reverted to original",
            "question_id": question_id
        })
        
    except Exception as e:
        print(f"Error reverting quiz question: {e}")
        return jsonify({"error": f"Failed to revert question: {str(e)}"}), 500


@app.route('/quiz/<int:quiz_id>/question/<int:question_id>/history', methods=['GET'])
def get_quiz_question_history(quiz_id, question_id):
    """
    Get edit history for a quiz question - US-040
    
    Returns:
    {
        "question_id": 123,
        "current_question_text": "Current question?",
        "current_options_list": ["A", "B", "C", "D"],
        "current_correct_answer": "A",
        "current_explanation": "Current explanation",
        "original_question_text": "Original question?",
        "original_options_list": ["A", "B", "C", "D"],
        "original_correct_answer": "A",
        "original_explanation": "Original explanation",
        "has_been_edited": true,
        "updated_at": "2024-02-22 10:30:00",
        "created_at": "2024-02-20 09:00:00"
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    try:
        from Database import get_quiz_question_edit_history
        
        history = get_quiz_question_edit_history(question_id, user_id)
        
        if not history:
            return jsonify({"error": "Question not found or access denied"}), 404
        
        return jsonify(history)
        
    except Exception as e:
        print(f"Error getting quiz question history: {e}")
        return jsonify({"error": f"Failed to get question history: {str(e)}"}), 500


# ============================================================================
# QUIZ TAKING AND SCORING ENDPOINTS - Task 17
# Requirements: US-037, US-038, US-039
# ============================================================================

@app.route('/quiz/<int:quiz_id>/take', methods=['GET'])
def take_quiz(quiz_id):
    """
    Get quiz for taking (render template or return JSON) - US-037
    
    Returns quiz data with questions for the quiz taking interface
    """
    user_id = session.get('user_id')
    
    if not user_id:
        # Check if this is an API request or page request
        if request.headers.get('Accept') == 'application/json':
            return jsonify({"error": "Not logged in"}), 401
        return redirect(url_for('user_login_page'))
    
    # Check if this is an API request (AJAX) or page request
    if request.headers.get('Accept') == 'application/json' or request.args.get('format') == 'json':
        # Return JSON for AJAX requests
        from Database import get_quiz_by_id
        
        quiz = get_quiz_by_id(quiz_id, user_id)
        
        if not quiz:
            return jsonify({"error": "Quiz not found or access denied"}), 404
        
        return jsonify(quiz)
    else:
        # Render the quiz taking page
        return render_template('quiz_take.html')


@app.route('/quiz/<int:quiz_id>/submit', methods=['POST'])
def submit_quiz(quiz_id):
    """
    Submit quiz answers and calculate score - US-038
    
    Request body:
    {
        "answers": {
            "question_id": "answer",
            ...
        },
        "time_taken": 300  // in seconds
    }
    
    Returns:
    {
        "attempt_id": 123,
        "score": 85.5,
        "correct": 17,
        "incorrect": 3,
        "total": 20,
        "time_taken": 300
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        return jsonify({"error": "Not logged in"}), 401
    
    try:
        from Database import get_quiz_by_id, save_quiz_attempt
        
        data = request.json
        user_answers = data.get('answers', {})
        time_taken = data.get('time_taken', 0)
        
        # Get quiz with questions
        quiz = get_quiz_by_id(quiz_id, user_id)
        
        if not quiz:
            return jsonify({"error": "Quiz not found or access denied"}), 404
        
        # Calculate score
        total_questions = len(quiz['questions'])
        correct_count = 0
        incorrect_count = 0
        
        for question in quiz['questions']:
            question_id = str(question['question_id'])
            user_answer = user_answers.get(question_id, '').strip()
            correct_answer = question['correct_answer'].strip()
            
            # Compare answers (case-insensitive for fill-in-the-blank)
            if question['question_type'] == 'fill_blank':
                if user_answer.lower() == correct_answer.lower():
                    correct_count += 1
                else:
                    incorrect_count += 1
            else:
                if user_answer == correct_answer:
                    correct_count += 1
                else:
                    incorrect_count += 1
        
        # Calculate percentage score
        score = (correct_count / total_questions * 100) if total_questions > 0 else 0
        
        # Save quiz attempt
        attempt_id = save_quiz_attempt(
            quiz_id=quiz_id,
            user_id=user_id,
            score=score,
            time_taken=time_taken,
            answers=user_answers
        )
        
        if not attempt_id:
            return jsonify({"error": "Failed to save quiz attempt"}), 500
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='submit_quiz',
            entity_type='quiz',
            entity_id=quiz_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Submitted quiz {quiz_id}, score: {score:.1f}%"
        )
        
        return jsonify({
            "attempt_id": attempt_id,
            "score": round(score, 2),
            "correct": correct_count,
            "incorrect": incorrect_count,
            "total": total_questions,
            "time_taken": time_taken
        })
        
    except Exception as e:
        print(f"Error submitting quiz: {e}")
        return jsonify({"error": f"Failed to submit quiz: {str(e)}"}), 500


@app.route('/quiz/<int:quiz_id>/results/<int:attempt_id>', methods=['GET'])
def quiz_results(quiz_id, attempt_id):
    """
    Display quiz results - US-038
    
    Renders the quiz results page showing score, time, and detailed breakdown
    """
    user_id = session.get('user_id')
    
    if not user_id:
        # Check if this is an API request or page request
        if request.headers.get('Accept') == 'application/json':
            return jsonify({"error": "Not logged in"}), 401
        return redirect(url_for('user_login_page'))
    
    # Check if this is an API request (AJAX) or page request
    if request.headers.get('Accept') == 'application/json' or request.args.get('format') == 'json':
        # Return JSON for AJAX requests
        from Database import get_quiz_attempt_by_id
        
        attempt = get_quiz_attempt_by_id(attempt_id, user_id)
        
        if not attempt:
            return jsonify({"error": "Quiz attempt not found or access denied"}), 404
        
        return jsonify(attempt)
    else:
        # Render the quiz results page
        return render_template('quiz_results.html', quiz_id=quiz_id, attempt_id=attempt_id)


@app.route('/quiz/history', methods=['GET'])
def quiz_history():
    """
    Get quiz history for the current user - US-039
    
    Query parameters:
    - sort: 'date', 'score', 'book' (default: 'date')
    - order: 'asc', 'desc' (default: 'desc')
    - book_id: filter by book
    - date_from: filter by date range
    - date_to: filter by date range
    - score_min: filter by minimum score
    - score_max: filter by maximum score
    - format: 'json' or 'csv' (default: 'json')
    
    Returns:
    {
        "attempts": [
            {
                "attempt_id": 123,
                "quiz_id": 45,
                "quiz_title": "Quiz - Medium - Multiple Choice",
                "book_title": "The Great Gatsby",
                "score": 85.5,
                "time_taken": 300,
                "created_at": "2024-02-22 10:30:00"
            },
            ...
        ]
    }
    """
    user_id = session.get('user_id')
    
    if not user_id:
        # Check if this is an API request or page request
        if request.headers.get('Accept') == 'application/json' or request.args.get('format') in ['json', 'csv']:
            return jsonify({"error": "Not logged in"}), 401
        return redirect(url_for('user_login_page'))
    
    export_format = request.args.get('format', 'json')
    
    # If not exporting, check if this is a page request
    if export_format not in ['json', 'csv'] or (export_format == 'json' and request.headers.get('Accept') != 'application/json'):
        # Render the quiz history page
        return render_template('quiz_history.html')
    
    try:
        from Database import get_quiz_history
        
        # Get query parameters
        sort_by = request.args.get('sort', 'date')
        order = request.args.get('order', 'desc')
        book_id = request.args.get('book_id', type=int)
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        score_min = request.args.get('score_min', type=float)
        score_max = request.args.get('score_max', type=float)
        
        # Get quiz history
        attempts = get_quiz_history(
            user_id=user_id,
            sort_by=sort_by,
            order=order,
            book_id=book_id,
            date_from=date_from,
            date_to=date_to,
            score_min=score_min,
            score_max=score_max
        )
        
        # Export as CSV if requested
        if export_format == 'csv':
            from Database import export_quiz_history_csv
            csv_path = export_quiz_history_csv(attempts, user_id)
            
            if csv_path:
                from flask import send_file
                return send_file(
                    csv_path,
                    as_attachment=True,
                    download_name=f'quiz_history_{user_id}.csv',
                    mimetype='text/csv'
                )
            else:
                return jsonify({"error": "Failed to export quiz history"}), 500
        
        return jsonify({"attempts": attempts})
        
    except Exception as e:
        print(f"Error getting quiz history: {e}")
        return jsonify({"error": f"Failed to get quiz history: {str(e)}"}), 500


# ============================================================================
# ADMIN ANALYTICS ENDPOINTS - Task 12.1
# Requirements: US-025
# ============================================================================

@app.route('/admin/analytics', methods=['GET'])
def admin_get_analytics():
    """
    Get usage analytics for admin dashboard - US-025
    
    Query Parameters:
        time_range: '7d', '30d', '90d', or 'all' (default: '30d')
        export: 'csv' or 'pdf' (optional)
    
    Returns:
    {
        "metrics": {
            "total_users": int,
            "active_users": int,
            "total_summaries": int,
            "total_books": int
        },
        "users_over_time": [{"date": str, "count": int}, ...],
        "summaries_per_day": [{"date": str, "count": int}, ...],
        "most_active_users": [{"user_id": int, "name": str, ...}, ...]
    }
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Admin access required"}), 403
    
    try:
        # Get time range parameter
        time_range = request.args.get('time_range', '30d')
        export_format = request.args.get('export')
        
        # Validate time range
        if time_range not in ['7d', '30d', '90d', 'all']:
            time_range = '30d'
        
        # Handle CSV export
        if export_format == 'csv':
            csv_data = export_analytics_csv(time_range)
            
            from flask import Response
            from datetime import datetime
            
            filename = f"analytics_{time_range}_{datetime.now().strftime('%Y%m%d')}.csv"
            
            return Response(
                csv_data,
                mimetype='text/csv',
                headers={'Content-Disposition': f'attachment; filename={filename}'}
            )
        
        # Get analytics data
        metrics = get_analytics_metrics(time_range)
        users_over_time = get_users_over_time(time_range)
        summaries_per_day = get_summaries_per_day(time_range)
        most_active_users = get_most_active_users(10)
        
        return jsonify({
            "metrics": metrics,
            "users_over_time": users_over_time,
            "summaries_per_day": summaries_per_day,
            "most_active_users": most_active_users,
            "time_range": time_range
        })
        
    except Exception as e:
        print(f"Error getting analytics: {e}")
        return jsonify({"error": f"Failed to get analytics: {str(e)}"}), 500


# ============================================================================
# ADMIN ACTIVITY LOGS ENDPOINTS - Task 12.2
# Requirements: US-026
# ============================================================================

@app.route('/admin/activity_logs', methods=['GET'])
def admin_get_activity_logs():
    """
    Get activity logs with filtering, search, and pagination - US-026
    
    Query Parameters:
        page: Page number (default: 1)
        per_page: Items per page (default: 50)
        search: Search term for user email or action
        user_id: Filter by specific user ID
        action: Filter by action type
        date_from: Filter by start date (YYYY-MM-DD)
        date_to: Filter by end date (YYYY-MM-DD)
        export: 'csv' to export as CSV
    
    Returns:
    {
        "logs": [
            {
                "log_id": int,
                "user_id": int,
                "user_name": str,
                "email": str,
                "action": str,
                "entity_type": str,
                "entity_id": int,
                "ip_address": str,
                "created_at": str,
                "details": str
            },
            ...
        ],
        "pagination": {
            "total_count": int,
            "total_pages": int,
            "current_page": int,
            "per_page": int,
            "has_next": bool,
            "has_prev": bool
        },
        "filters": {
            "search": str,
            "user_id": int,
            "action": str,
            "date_from": str,
            "date_to": str
        },
        "available_actions": [str, ...]
    }
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Admin access required"}), 403
    
    try:
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        search_term = request.args.get('search', '').strip()
        user_filter = request.args.get('user_id', type=int)
        action_filter = request.args.get('action', '').strip()
        date_from = request.args.get('date_from', '').strip()
        date_to = request.args.get('date_to', '').strip()
        export_format = request.args.get('export', '').strip()
        
        # Validate pagination
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 50
        
        # Calculate offset
        offset = (page - 1) * per_page
        
        # Handle CSV export
        if export_format == 'csv':
            csv_data = export_activity_logs_csv(
                search_term=search_term if search_term else None,
                user_filter=user_filter,
                action_filter=action_filter if action_filter else None,
                date_from=date_from if date_from else None,
                date_to=date_to if date_to else None
            )
            
            from flask import Response
            from datetime import datetime
            
            filename = f"activity_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            
            return Response(
                csv_data,
                mimetype='text/csv',
                headers={'Content-Disposition': f'attachment; filename={filename}'}
            )
        
        # Get activity logs with filters
        logs = search_activity_logs(
            search_term=search_term if search_term else None,
            user_filter=user_filter,
            action_filter=action_filter if action_filter else None,
            date_from=date_from if date_from else None,
            date_to=date_to if date_to else None,
            limit=per_page,
            offset=offset
        )
        
        # Get total count for pagination
        total_count = get_activity_logs_count(
            search_term=search_term if search_term else None,
            user_filter=user_filter,
            action_filter=action_filter if action_filter else None,
            date_from=date_from if date_from else None,
            date_to=date_to if date_to else None
        )
        
        # Calculate pagination metadata
        from Database import calculate_pagination
        pagination = calculate_pagination(total_count, page, per_page)
        
        # Get available action types for filtering
        available_actions = get_unique_action_types()
        
        # Log this admin action
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=session.get('user_id'),
            action='view_activity_logs',
            entity_type='admin',
            entity_id=None,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Viewed activity logs (page {page})"
        )
        
        return jsonify({
            "logs": logs,
            "pagination": pagination,
            "filters": {
                "search": search_term,
                "user_id": user_filter,
                "action": action_filter,
                "date_from": date_from,
                "date_to": date_to
            },
            "available_actions": available_actions
        })
        
    except Exception as e:
        print(f"Error getting activity logs: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to get activity logs: {str(e)}"}), 500


# ============================================================================
# ADMIN SYSTEM HEALTH MONITORING ENDPOINT - Task 12.3
# Requirements: US-027
# ============================================================================

@app.route('/admin/health', methods=['GET'])
def admin_get_system_health():
    """
    Get system health monitoring information - US-027
    
    Returns comprehensive health status including:
    - Server status
    - Database connectivity and stats
    - AI model availability
    - Disk usage
    - Memory usage
    - Response time metrics
    - Error rate tracking
    
    Returns:
    {
        "server": {
            "status": "healthy" | "unhealthy",
            "uptime_seconds": float,
            "timestamp": str
        },
        "database": {
            "status": "healthy" | "unhealthy",
            "response_time_ms": float,
            "stats": {
                "users_count": int,
                "books_count": int,
                "summaries_count": int,
                "activity_logs_count": int
            },
            "error": str (if unhealthy)
        },
        "ai_model": {
            "status": "healthy" | "unhealthy",
            "model_name": str,
            "error": str (if unhealthy)
        },
        "disk": {
            "total_gb": float,
            "used_gb": float,
            "free_gb": float,
            "usage_percent": float,
            "status": "healthy" | "warning" | "critical"
        },
        "memory": {
            "total_gb": float,
            "used_gb": float,
            "free_gb": float,
            "usage_percent": float,
            "status": "healthy" | "warning" | "critical"
        },
        "response_times": {
            "summarize": {"count": int, "avg_time_ms": float},
            "add_book": {"count": int, "avg_time_ms": float},
            ...
        },
        "error_rate": {
            "total_actions": int,
            "error_count": int,
            "error_rate": float,
            "recent_errors": [...]
        },
        "alerts": [
            {"level": "warning" | "critical", "message": str},
            ...
        ]
    }
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Admin access required"}), 403
    
    try:
        import psutil
        import time
        from datetime import datetime
        
        alerts = []
        
        # ===== SERVER STATUS =====
        server_status = {
            "status": "healthy",
            "uptime_seconds": time.time() - psutil.boot_time(),
            "timestamp": datetime.now().isoformat()
        }
        
        # ===== DATABASE STATUS =====
        db_health = check_database_health()
        db_stats = get_database_stats()
        
        database_status = {
            "status": db_health['status'],
            "response_time_ms": db_health['response_time_ms'],
            "stats": db_stats,
            "error": db_health['error']
        }
        
        # Alert if database is unhealthy
        if db_health['status'] == 'unhealthy':
            alerts.append({
                "level": "critical",
                "message": f"Database connection failed: {db_health['error']}"
            })
        
        # Alert if database response time is slow
        if db_health['response_time_ms'] > 100:
            alerts.append({
                "level": "warning",
                "message": f"Database response time is slow: {db_health['response_time_ms']}ms"
            })
        
        # ===== AI MODEL STATUS =====
        try:
            # Check if BART model is loaded
            from model import bart_model
            
            # Try a simple test
            test_result = bart_model("This is a test.", max_length=10, min_length=5)
            
            ai_model_status = {
                "status": "healthy",
                "model_name": "facebook/bart-large-cnn",
                "error": None
            }
        except Exception as e:
            ai_model_status = {
                "status": "unhealthy",
                "model_name": "facebook/bart-large-cnn",
                "error": str(e)
            }
            alerts.append({
                "level": "critical",
                "message": f"AI model failed: {str(e)}"
            })
        
        # ===== DISK USAGE =====
        disk = psutil.disk_usage('/')
        disk_total_gb = disk.total / (1024 ** 3)
        disk_used_gb = disk.used / (1024 ** 3)
        disk_free_gb = disk.free / (1024 ** 3)
        disk_percent = disk.percent
        
        # Determine disk status
        if disk_percent >= 90:
            disk_status = "critical"
            alerts.append({
                "level": "critical",
                "message": f"Disk usage critical: {disk_percent}% used"
            })
        elif disk_percent >= 80:
            disk_status = "warning"
            alerts.append({
                "level": "warning",
                "message": f"Disk usage high: {disk_percent}% used"
            })
        else:
            disk_status = "healthy"
        
        disk_info = {
            "total_gb": round(disk_total_gb, 2),
            "used_gb": round(disk_used_gb, 2),
            "free_gb": round(disk_free_gb, 2),
            "usage_percent": round(disk_percent, 2),
            "status": disk_status
        }
        
        # ===== MEMORY USAGE =====
        memory = psutil.virtual_memory()
        memory_total_gb = memory.total / (1024 ** 3)
        memory_used_gb = memory.used / (1024 ** 3)
        memory_free_gb = memory.available / (1024 ** 3)
        memory_percent = memory.percent
        
        # Determine memory status
        if memory_percent >= 90:
            memory_status = "critical"
            alerts.append({
                "level": "critical",
                "message": f"Memory usage critical: {memory_percent}% used"
            })
        elif memory_percent >= 80:
            memory_status = "warning"
            alerts.append({
                "level": "warning",
                "message": f"Memory usage high: {memory_percent}% used"
            })
        else:
            memory_status = "healthy"
        
        memory_info = {
            "total_gb": round(memory_total_gb, 2),
            "used_gb": round(memory_used_gb, 2),
            "free_gb": round(memory_free_gb, 2),
            "usage_percent": round(memory_percent, 2),
            "status": memory_status
        }
        
        # ===== CPU USAGE =====
        cpu_percent = psutil.cpu_percent(interval=1)
        
        if cpu_percent >= 90:
            alerts.append({
                "level": "critical",
                "message": f"CPU usage critical: {cpu_percent}%"
            })
        elif cpu_percent >= 80:
            alerts.append({
                "level": "warning",
                "message": f"CPU usage high: {cpu_percent}%"
            })
        
        # ===== RESPONSE TIME METRICS =====
        response_times = get_response_time_metrics()
        
        # ===== ERROR RATE TRACKING =====
        error_rate = get_error_rate_stats('24h')
        
        # Alert if error rate is high
        if error_rate['error_rate'] > 10:
            alerts.append({
                "level": "critical",
                "message": f"Error rate is high: {error_rate['error_rate']}%"
            })
        elif error_rate['error_rate'] > 5:
            alerts.append({
                "level": "warning",
                "message": f"Error rate elevated: {error_rate['error_rate']}%"
            })
        
        # Log this admin action
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=session.get('user_id'),
            action='view_system_health',
            entity_type='admin',
            entity_id=None,
            ip_address=ip_address,
            user_agent=user_agent,
            details="Viewed system health monitoring"
        )
        
        return jsonify({
            "server": server_status,
            "database": database_status,
            "ai_model": ai_model_status,
            "disk": disk_info,
            "memory": memory_info,
            "cpu_percent": round(cpu_percent, 2),
            "response_times": response_times,
            "error_rate": error_rate,
            "alerts": alerts,
            "overall_status": "critical" if any(a['level'] == 'critical' for a in alerts) else 
                            "warning" if any(a['level'] == 'warning' for a in alerts) else 
                            "healthy"
        })
        
    except Exception as e:
        print(f"Error getting system health: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to get system health: {str(e)}"}), 500


# ============================================================================
# ADMIN CONTENT MODERATION ENDPOINTS - Task 13.1
# ============================================================================

@app.route('/admin/content/<int:content_id>/flag', methods=['POST'])
def admin_flag_content(content_id):
    """
    Flag content as inappropriate
    Requirements: US-028
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        data = request.json
        content_type = data.get('content_type')  # 'book' or 'summary'
        reason = data.get('reason', '')
        
        if not content_type or content_type not in ['book', 'summary']:
            return jsonify({"error": "Invalid content type"}), 400
        
        result = Database.flag_content(content_id, content_type, session['user_id'], reason)
        
        if result['success']:
            # Log the action
            Database.log_activity(
                session['user_id'],
                'flag_content',
                content_type,
                content_id,
                f"Flagged {content_type} ID {content_id}: {reason}"
            )
            return jsonify(result), 200
        else:
            return jsonify(result), 400
    
    except Exception as e:
        print(f"Error flagging content: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to flag content: {str(e)}"}), 500


@app.route('/admin/content/<int:content_id>/unflag', methods=['POST'])
def admin_unflag_content(content_id):
    """
    Remove flag from content
    Requirements: US-028
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        data = request.json
        content_type = data.get('content_type')  # 'book' or 'summary'
        
        if not content_type or content_type not in ['book', 'summary']:
            return jsonify({"error": "Invalid content type"}), 400
        
        result = Database.unflag_content(content_id, content_type, session['user_id'])
        
        if result['success']:
            # Log the action
            Database.log_activity(
                session['user_id'],
                'unflag_content',
                content_type,
                content_id,
                f"Unflagged {content_type} ID {content_id}"
            )
            return jsonify(result), 200
        else:
            return jsonify(result), 400
    
    except Exception as e:
        print(f"Error unflagging content: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to unflag content: {str(e)}"}), 500


@app.route('/admin/content/<int:content_id>', methods=['DELETE'])
def admin_delete_content(content_id):
    """
    Delete content (book or summary)
    Requirements: US-028
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        data = request.json
        content_type = data.get('content_type')  # 'book' or 'summary'
        
        if not content_type or content_type not in ['book', 'summary']:
            return jsonify({"error": "Invalid content type"}), 400
        
        result = Database.delete_content(content_id, content_type, session['user_id'])
        
        if result['success']:
            # Log the action
            Database.log_activity(
                session['user_id'],
                'delete_content',
                content_type,
                content_id,
                f"Deleted {content_type} ID {content_id}"
            )
            
            # TODO: Notify the content owner (implement notification system)
            # For now, we just log it
            
            return jsonify(result), 200
        else:
            return jsonify(result), 400
    
    except Exception as e:
        print(f"Error deleting content: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to delete content: {str(e)}"}), 500


@app.route('/admin/content/flagged', methods=['GET'])
def admin_get_flagged_content():
    """
    Get all flagged content
    Requirements: US-028
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        content_type = request.args.get('content_type')  # Optional filter
        flagged_items = Database.get_flagged_content(content_type)
        
        return jsonify({
            "flagged_content": flagged_items,
            "count": len(flagged_items)
        }), 200
    
    except Exception as e:
        print(f"Error getting flagged content: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to get flagged content: {str(e)}"}), 500


@app.route('/admin/content/all', methods=['GET'])
def admin_get_all_content():
    """
    Get all content for moderation dashboard with pagination
    Requirements: US-028
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        content_type = request.args.get('content_type')  # Optional filter
        flagged_only = request.args.get('flagged_only', 'false').lower() == 'true'
        
        result = Database.get_all_content_for_moderation(
            page=page,
            per_page=per_page,
            content_type=content_type,
            flagged_only=flagged_only
        )
        
        return jsonify(result), 200
    
    except Exception as e:
        print(f"Error getting content: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to get content: {str(e)}"}), 500


# ============================================================================
# ADMIN SYSTEM SETTINGS ENDPOINTS - Task 13.2
# ============================================================================

@app.route('/admin/settings', methods=['GET'])
def admin_get_settings():
    """
    Get all system settings
    Requirements: US-029
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        settings = Database.get_system_settings()
        return jsonify({
            "success": True,
            "settings": settings
        }), 200
    
    except Exception as e:
        print(f"Error getting settings: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to get settings: {str(e)}"}), 500


@app.route('/admin/settings', methods=['PUT'])
def admin_update_settings():
    """
    Update system settings
    Requirements: US-029
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        data = request.json
        settings_to_update = data.get('settings', {})
        
        if not settings_to_update:
            return jsonify({"error": "No settings provided"}), 400
        
        # Validate all settings before updating
        validation_errors = []
        for key, value in settings_to_update.items():
            validation = Database.validate_setting_value(key, value)
            if not validation['valid']:
                validation_errors.append(f"{key}: {validation['message']}")
        
        if validation_errors:
            return jsonify({
                "success": False,
                "message": "Validation failed",
                "errors": validation_errors
            }), 400
        
        # Update settings
        result = Database.update_multiple_settings(settings_to_update, session['user_id'])
        
        if result['success']:
            # Log the action
            Database.log_activity(
                session['user_id'],
                'update_settings',
                'settings',
                None,
                f"Updated {len(settings_to_update)} system settings"
            )
            return jsonify(result), 200
        else:
            return jsonify(result), 400
    
    except Exception as e:
        print(f"Error updating settings: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to update settings: {str(e)}"}), 500


@app.route('/admin/settings/history', methods=['GET'])
def admin_get_settings_history():
    """
    Get settings change history
    Requirements: US-029
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        result = Database.get_settings_history(limit, offset)
        
        return jsonify({
            "success": True,
            "history": result['history'],
            "total": result['total'],
            "limit": limit,
            "offset": offset
        }), 200
    
    except Exception as e:
        print(f"Error getting settings history: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to get settings history: {str(e)}"}), 500


@app.route('/admin/settings/export', methods=['GET'])
def admin_export_settings():
    """
    Export settings as JSON
    Requirements: US-029
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        result = Database.export_settings_json()
        
        if result['success']:
            # Log the action
            Database.log_activity(
                session['user_id'],
                'export_settings',
                'settings',
                None,
                "Exported system settings as JSON"
            )
            return jsonify(result), 200
        else:
            return jsonify(result), 400
    
    except Exception as e:
        print(f"Error exporting settings: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to export settings: {str(e)}"}), 500


@app.route('/admin/settings/import', methods=['POST'])
def admin_import_settings():
    """
    Import settings from JSON
    Requirements: US-029
    """
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({"error": "Unauthorized"}), 403
    
    try:
        data = request.json
        settings_data = data.get('settings', {})
        
        if not settings_data:
            return jsonify({"error": "No settings provided"}), 400
        
        result = Database.import_settings_json(settings_data, session['user_id'])
        
        if result['success']:
            # Log the action
            Database.log_activity(
                session['user_id'],
                'import_settings',
                'settings',
                None,
                "Imported system settings from JSON"
            )
            return jsonify(result), 200
        else:
            return jsonify(result), 400
    
    except Exception as e:
        print(f"Error importing settings: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to import settings: {str(e)}"}), 500

# ============================================================================
# URL CONTENT FETCHING - Task 20.1
# Requirements: US-044
# ============================================================================

@app.route('/fetch_url', methods=['POST'])
@login_required
def fetch_url():
    """
    Fetch and extract text content from a URL - US-044
    
    Supports: Articles, Blog posts, Wikipedia pages
    Handles: Medium, WordPress, and other common article formats
    """
    from utils.url_scraper import scrape_url, URLScrapingError
    
    user_id = session.get('user_id')
    
    # Get URL from request
    data = request.json
    url = data.get('url')
    
    if not url:
        return jsonify({"error": "URL is required"}), 400
    
    try:
        # Scrape the URL
        extracted_text, metadata = scrape_url(url)
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='fetch_url',
            entity_type='url',
            entity_id=None,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Fetched content from: {url}"
        )
        
        return jsonify({
            "success": True,
            "message": "Content fetched successfully",
            "text": extracted_text,
            "metadata": {
                "url": metadata.get('url'),
                "title": metadata.get('title'),
                "description": metadata.get('description'),
                "author": metadata.get('author'),
                "word_count": metadata.get('word_count'),
                "content_type": metadata.get('content_type')
            }
        })
    
    except URLScrapingError as e:
        # Handle URL scraping specific errors
        return jsonify({
            "success": False,
            "error": str(e)
        }), 400
    
    except Exception as e:
        # Handle unexpected errors
        print(f"Error fetching URL: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": f"Failed to fetch URL: {str(e)}"
        }), 500

# ============================================================================
# CLOUD STORAGE INTEGRATION - Task 21
# Requirements: US-046, US-047
# ============================================================================

# Initialize cloud storage tables
from Database import init_cloud_storage_tables
init_cloud_storage_tables()

# ----------------------------------------------------------------------------
# Task 21.1: Cloud Storage Connections
# ----------------------------------------------------------------------------

@app.route('/cloud/auth/<service>', methods=['GET'])
@login_required
def cloud_auth(service):
    """
    Initiate OAuth flow for cloud storage service - US-046, US-047
    
    Supported services: google, dropbox, onedrive
    """
    from utils.cloud_storage import (
        get_google_auth_url,
        get_dropbox_auth_url,
        get_onedrive_auth_url
    )
    
    user_id = session.get('user_id')
    
    # Validate service
    if service not in ['google', 'dropbox', 'onedrive']:
        return jsonify({"error": "Invalid cloud service"}), 400
    
    # Generate state parameter for security (includes user_id)
    import secrets
    state = f"{user_id}:{secrets.token_urlsafe(32)}"
    session['cloud_oauth_state'] = state
    
    # Get authorization URL
    try:
        if service == 'google':
            auth_url = get_google_auth_url(state)
        elif service == 'dropbox':
            auth_url = get_dropbox_auth_url(state)
        elif service == 'onedrive':
            auth_url = get_onedrive_auth_url(state)
        
        return jsonify({
            "success": True,
            "auth_url": auth_url
        })
    except Exception as e:
        return jsonify({"error": f"Failed to generate auth URL: {str(e)}"}), 500

@app.route('/cloud/callback/<service>', methods=['GET'])
def cloud_callback(service):
    """
    OAuth callback endpoint for cloud storage services - US-046, US-047
    """
    from utils.cloud_storage import (
        exchange_google_code,
        exchange_dropbox_code,
        exchange_onedrive_code,
        OAuthError
    )
    from Database import save_cloud_connection
    
    # Get authorization code and state
    code = request.args.get('code')
    state = request.args.get('state')
    error = request.args.get('error')
    
    # Check for OAuth errors
    if error:
        return render_template('cloud_error.html', error=error)
    
    if not code or not state:
        return render_template('cloud_error.html', error="Missing authorization code or state")
    
    # Verify state parameter
    expected_state = session.get('cloud_oauth_state')
    if not expected_state or state != expected_state:
        return render_template('cloud_error.html', error="Invalid state parameter")
    
    # Extract user_id from state
    try:
        user_id = int(state.split(':')[0])
    except (ValueError, IndexError):
        return render_template('cloud_error.html', error="Invalid state format")
    
    # Exchange code for tokens
    try:
        if service == 'google':
            token_data = exchange_google_code(code)
        elif service == 'dropbox':
            token_data = exchange_dropbox_code(code)
        elif service == 'onedrive':
            token_data = exchange_onedrive_code(code)
        else:
            return render_template('cloud_error.html', error="Invalid service")
        
        # Save connection to database
        connection_id = save_cloud_connection(
            user_id=user_id,
            service_name=service,
            access_token=token_data['access_token'],
            refresh_token=token_data.get('refresh_token'),
            token_expires_at=token_data.get('expires_at'),
            account_email=token_data.get('account_email'),
            account_name=token_data.get('account_name')
        )
        
        if connection_id:
            # Log the activity
            log_activity(
                user_id=user_id,
                action='connect_cloud_storage',
                entity_type='cloud_connection',
                entity_id=connection_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                details=f"Connected {service} account: {token_data.get('account_email')}"
            )
            
            # Clear state from session
            session.pop('cloud_oauth_state', None)
            
            return render_template('cloud_success.html', 
                                 service=service.capitalize(),
                                 account_email=token_data.get('account_email'))
        else:
            return render_template('cloud_error.html', error="Failed to save connection")
    
    except OAuthError as e:
        return render_template('cloud_error.html', error=str(e))
    except Exception as e:
        print(f"Cloud callback error: {e}")
        import traceback
        traceback.print_exc()
        return render_template('cloud_error.html', error=f"Unexpected error: {str(e)}")

@app.route('/cloud/accounts', methods=['GET'])
@login_required
def get_cloud_accounts():
    """
    List all cloud storage connections for the user - US-046, US-047
    """
    from Database import get_user_cloud_connections
    
    user_id = session.get('user_id')
    
    try:
        connections = get_user_cloud_connections(user_id)
        
        # Format response (don't include tokens)
        accounts = []
        for conn in connections:
            accounts.append({
                'connection_id': conn['connection_id'],
                'service': conn['service_name'],
                'account_email': conn['account_email'],
                'account_name': conn['account_name'],
                'connected_at': str(conn['created_at']),
                'updated_at': str(conn['updated_at'])
            })
        
        return jsonify({
            "success": True,
            "accounts": accounts
        })
    except Exception as e:
        return jsonify({"error": f"Failed to get cloud accounts: {str(e)}"}), 500

@app.route('/cloud/accounts/<int:connection_id>', methods=['DELETE'])
@login_required
def disconnect_cloud_account(connection_id):
    """
    Disconnect a cloud storage account - US-046, US-047
    """
    from Database import delete_cloud_connection, get_cloud_connection
    
    user_id = session.get('user_id')
    
    try:
        # Get connection details before deleting
        connection = get_cloud_connection(connection_id, user_id)
        
        if not connection:
            return jsonify({"error": "Connection not found"}), 404
        
        # Delete the connection
        success = delete_cloud_connection(connection_id, user_id)
        
        if success:
            # Log the activity
            log_activity(
                user_id=user_id,
                action='disconnect_cloud_storage',
                entity_type='cloud_connection',
                entity_id=connection_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                details=f"Disconnected {connection['service_name']} account: {connection['account_email']}"
            )
            
            return jsonify({
                "success": True,
                "message": "Cloud account disconnected successfully"
            })
        else:
            return jsonify({"error": "Failed to disconnect account"}), 500
    except Exception as e:
        return jsonify({"error": f"Failed to disconnect account: {str(e)}"}), 500

# ----------------------------------------------------------------------------
# Task 21.2: Save to Cloud Storage
# ----------------------------------------------------------------------------

@app.route('/cloud/save', methods=['POST'])
@login_required
def save_to_cloud():
    """
    Save summary to cloud storage - US-046
    
    Request body:
    {
        "summary_id": 123,
        "cloud_service": "google",  // google, dropbox, onedrive
        "format": "pdf",  // pdf, docx
        "folder": "optional_folder_id"
    }
    """
    from Database import get_summary_by_id, get_cloud_connection_by_service, update_cloud_token
    from utils.export_handler import export_summary, ExportError
    from utils.cloud_storage import (
        upload_to_google_drive,
        upload_to_dropbox,
        upload_to_onedrive,
        refresh_google_token,
        refresh_onedrive_token,
        CloudAPIError,
        TokenExpiredError
    )
    from datetime import datetime
    
    user_id = session.get('user_id')
    
    # Get request parameters
    data = request.json
    summary_id = data.get('summary_id')
    cloud_service = data.get('cloud_service')
    export_format = data.get('format', 'pdf').lower()
    folder = data.get('folder')
    
    # Validate parameters
    if not summary_id or not cloud_service:
        return jsonify({"error": "summary_id and cloud_service are required"}), 400
    
    if cloud_service not in ['google', 'dropbox', 'onedrive']:
        return jsonify({"error": "Invalid cloud service"}), 400
    
    if export_format not in ['pdf', 'docx']:
        return jsonify({"error": "Invalid format. Supported: pdf, docx"}), 400
    
    try:
        # Get the summary
        summary = get_summary_by_id(summary_id, user_id)
        if not summary:
            return jsonify({"error": "Summary not found"}), 404
        
        # Get cloud connection
        connection = get_cloud_connection_by_service(user_id, cloud_service)
        if not connection:
            return jsonify({"error": f"No {cloud_service} account connected"}), 400
        
        # Check if token needs refresh
        access_token = connection['access_token']
        if connection['token_expires_at']:
            expires_at = connection['token_expires_at']
            if isinstance(expires_at, str):
                expires_at = datetime.fromisoformat(expires_at)
            
            # Refresh if token expires in less than 5 minutes
            if expires_at < datetime.now():
                if cloud_service == 'google' and connection['refresh_token']:
                    token_data = refresh_google_token(connection['refresh_token'])
                    update_cloud_token(
                        connection['connection_id'],
                        token_data['access_token'],
                        connection['refresh_token'],
                        token_data['expires_at']
                    )
                    access_token = token_data['access_token']
                elif cloud_service == 'onedrive' and connection['refresh_token']:
                    token_data = refresh_onedrive_token(connection['refresh_token'])
                    update_cloud_token(
                        connection['connection_id'],
                        token_data['access_token'],
                        token_data.get('refresh_token'),
                        token_data['expires_at']
                    )
                    access_token = token_data['access_token']
        
        # Export the summary to a temporary file
        metadata = {
            'created_at': str(summary.get('created_at', '')),
            'summary_type': summary.get('summary_type', 'default'),
            'word_count': summary.get('word_count', 0),
            'length_type': summary.get('length_type', 'standard')
        }
        
        temp_file_path = export_summary(
            book_title=summary['book_title'],
            summary_text=summary['summary_text'],
            export_format=export_format,
            metadata=metadata
        )
        
        # Generate file name
        import os
        from datetime import datetime
        date_str = datetime.now().strftime('%Y-%m-%d')
        safe_title = "".join(c for c in summary['book_title'] if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_title = safe_title.replace(' ', '_')
        file_name = f"{safe_title}_Summary_{date_str}.{export_format}"
        
        # Upload to cloud service
        if cloud_service == 'google':
            result = upload_to_google_drive(access_token, temp_file_path, file_name, folder)
        elif cloud_service == 'dropbox':
            result = upload_to_dropbox(access_token, temp_file_path, file_name, folder or '')
        elif cloud_service == 'onedrive':
            result = upload_to_onedrive(access_token, temp_file_path, file_name, folder)
        
        # Clean up temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        
        # Log the activity
        log_activity(
            user_id=user_id,
            action='save_to_cloud',
            entity_type='summary',
            entity_id=summary_id,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            details=f"Saved to {cloud_service}: {file_name}"
        )
        
        return jsonify({
            "success": True,
            "message": f"Summary saved to {cloud_service.capitalize()} successfully",
            "file_name": result['file_name'],
            "file_link": result['link']
        })
    
    except ExportError as e:
        return jsonify({"error": f"Export failed: {str(e)}"}), 500
    except CloudAPIError as e:
        return jsonify({"error": f"Cloud upload failed: {str(e)}"}), 500
    except Exception as e:
        print(f"Save to cloud error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to save to cloud: {str(e)}"}), 500

# ----------------------------------------------------------------------------
# Task 21.3: Import from Cloud Storage
# ----------------------------------------------------------------------------

@app.route('/cloud/files', methods=['GET'])
@login_required
def list_cloud_files():
    """
    List files from cloud storage - US-047
    
    Query parameters:
    - service: google, dropbox, onedrive (required)
    - folder: optional folder ID/path
    """
    from Database import get_cloud_connection_by_service, update_cloud_token
    from utils.cloud_storage import (
        list_google_drive_files,
        list_dropbox_files,
        list_onedrive_files,
        refresh_google_token,
        refresh_onedrive_token,
        CloudAPIError
    )
    from datetime import datetime
    
    user_id = session.get('user_id')
    
    # Get query parameters
    cloud_service = request.args.get('service')
    folder = request.args.get('folder')
    
    # Validate parameters
    if not cloud_service:
        return jsonify({"error": "service parameter is required"}), 400
    
    if cloud_service not in ['google', 'dropbox', 'onedrive']:
        return jsonify({"error": "Invalid cloud service"}), 400
    
    try:
        # Get cloud connection
        connection = get_cloud_connection_by_service(user_id, cloud_service)
        if not connection:
            return jsonify({"error": f"No {cloud_service} account connected"}), 400
        
        # Check if token needs refresh
        access_token = connection['access_token']
        if connection['token_expires_at']:
            expires_at = connection['token_expires_at']
            if isinstance(expires_at, str):
                expires_at = datetime.fromisoformat(expires_at)
            
            if expires_at < datetime.now():
                if cloud_service == 'google' and connection['refresh_token']:
                    token_data = refresh_google_token(connection['refresh_token'])
                    update_cloud_token(
                        connection['connection_id'],
                        token_data['access_token'],
                        connection['refresh_token'],
                        token_data['expires_at']
                    )
                    access_token = token_data['access_token']
                elif cloud_service == 'onedrive' and connection['refresh_token']:
                    token_data = refresh_onedrive_token(connection['refresh_token'])
                    update_cloud_token(
                        connection['connection_id'],
                        token_data['access_token'],
                        token_data.get('refresh_token'),
                        token_data['expires_at']
                    )
                    access_token = token_data['access_token']
        
        # List files from cloud service
        if cloud_service == 'google':
            files = list_google_drive_files(access_token, folder)
        elif cloud_service == 'dropbox':
            files = list_dropbox_files(access_token, folder or '')
        elif cloud_service == 'onedrive':
            files = list_onedrive_files(access_token, folder)
        
        return jsonify({
            "success": True,
            "service": cloud_service,
            "files": files
        })
    
    except CloudAPIError as e:
        return jsonify({"error": f"Failed to list files: {str(e)}"}), 500
    except Exception as e:
        print(f"List cloud files error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to list files: {str(e)}"}), 500

@app.route('/cloud/import', methods=['POST'])
@login_required
def import_from_cloud():
    """
    Import file from cloud storage - US-047
    
    Request body:
    {
        "service": "google",  // google, dropbox, onedrive
        "file_id": "abc123",  // For Google Drive and OneDrive
        "file_path": "/path/to/file",  // For Dropbox
        "file_name": "document.pdf"
    }
    """
    from Database import (
        get_cloud_connection_by_service,
        update_cloud_token,
        save_cloud_import_history
    )
    from utils.cloud_storage import (
        download_from_google_drive,
        download_from_dropbox,
        download_from_onedrive,
        refresh_google_token,
        refresh_onedrive_token,
        CloudAPIError
    )
    from utils.file_handler import extract_text_from_file, FileExtractionError
    from datetime import datetime
    import os
    import tempfile
    
    user_id = session.get('user_id')
    
    # Get request parameters
    data = request.json
    cloud_service = data.get('service')
    file_id = data.get('file_id')
    file_path = data.get('file_path')
    file_name = data.get('file_name')
    
    # Validate parameters
    if not cloud_service or not file_name:
        return jsonify({"error": "service and file_name are required"}), 400
    
    if cloud_service not in ['google', 'dropbox', 'onedrive']:
        return jsonify({"error": "Invalid cloud service"}), 400
    
    if cloud_service in ['google', 'onedrive'] and not file_id:
        return jsonify({"error": "file_id is required for Google Drive and OneDrive"}), 400
    
    if cloud_service == 'dropbox' and not file_path:
        return jsonify({"error": "file_path is required for Dropbox"}), 400
    
    try:
        # Get cloud connection
        connection = get_cloud_connection_by_service(user_id, cloud_service)
        if not connection:
            return jsonify({"error": f"No {cloud_service} account connected"}), 400
        
        # Check if token needs refresh
        access_token = connection['access_token']
        if connection['token_expires_at']:
            expires_at = connection['token_expires_at']
            if isinstance(expires_at, str):
                expires_at = datetime.fromisoformat(expires_at)
            
            if expires_at < datetime.now():
                if cloud_service == 'google' and connection['refresh_token']:
                    token_data = refresh_google_token(connection['refresh_token'])
                    update_cloud_token(
                        connection['connection_id'],
                        token_data['access_token'],
                        connection['refresh_token'],
                        token_data['expires_at']
                    )
                    access_token = token_data['access_token']
                elif cloud_service == 'onedrive' and connection['refresh_token']:
                    token_data = refresh_onedrive_token(connection['refresh_token'])
                    update_cloud_token(
                        connection['connection_id'],
                        token_data['access_token'],
                        token_data.get('refresh_token'),
                        token_data['expires_at']
                    )
                    access_token = token_data['access_token']
        
        # Create temporary file for download
        temp_dir = tempfile.gettempdir()
        temp_file_path = os.path.join(temp_dir, file_name)
        
        # Download file from cloud service
        if cloud_service == 'google':
            download_from_google_drive(access_token, file_id, temp_file_path)
        elif cloud_service == 'dropbox':
            download_from_dropbox(access_token, file_path, temp_file_path)
        elif cloud_service == 'onedrive':
            download_from_onedrive(access_token, file_id, temp_file_path)
        
        # Get file size
        file_size = os.path.getsize(temp_file_path)
        
        # Extract text from downloaded file
        extracted_text, file_info = extract_text_from_file(temp_file_path)
        
        # Save import history
        save_cloud_import_history(
            user_id=user_id,
            connection_id=connection['connection_id'],
            file_name=file_name,
            file_path=file_path or file_id,
            file_size_bytes=file_size
        )
        
        # Clean up temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        
        # Log the activity
        log_activity(
            user_id=user_id,
            action='import_from_cloud',
            entity_type='file',
            entity_id=None,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent'),
            details=f"Imported from {cloud_service}: {file_name}"
        )
        
        # Calculate text statistics
        from utils.file_handler import get_word_count, get_char_count
        word_count = get_word_count(extracted_text)
        char_count = get_char_count(extracted_text, include_spaces=True)
        
        return jsonify({
            "success": True,
            "message": "File imported successfully",
            "text": extracted_text,
            "file_info": {
                "filename": file_name,
                "extension": file_info['extension'],
                "size_mb": round(file_size / (1024 * 1024), 2)
            },
            "text_stats": {
                "word_count": word_count,
                "char_count": char_count
            }
        })
    
    except CloudAPIError as e:
        # Clean up temp file if it exists
        if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        return jsonify({"error": f"Cloud download failed: {str(e)}"}), 500
    except FileExtractionError as e:
        # Clean up temp file if it exists
        if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        return jsonify({"error": f"Text extraction failed: {str(e)}"}), 400
    except Exception as e:
        # Clean up temp file if it exists
        if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        print(f"Import from cloud error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Failed to import from cloud: {str(e)}"}), 500

@app.route('/cloud/import/history', methods=['GET'])
@login_required
def get_import_history():
    """
    Get cloud import history for the user - US-047
    """
    from Database import get_cloud_import_history
    
    user_id = session.get('user_id')
    
    # Get pagination parameters
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    offset = (page - 1) * per_page
    
    try:
        history = get_cloud_import_history(user_id, limit=per_page, offset=offset)
        
        # Format file sizes
        for item in history:
            item['file_size_mb'] = round(item['file_size_bytes'] / (1024 * 1024), 2)
            item['imported_at'] = str(item['imported_at'])
        
        return jsonify({
            "success": True,
            "history": history,
            "page": page,
            "per_page": per_page
        })
    except Exception as e:
        return jsonify({"error": f"Failed to get import history: {str(e)}"}), 500


if __name__ == '__main__':
    app.run(debug=True)


# ============================================================================
# QUIZ SHARING ENDPOINTS - Task 18.2
# Requirements: US-041
# ============================================================================

@app.route('/quiz/<int:quiz_id>/share', methods=['POST'])
@login_required
def share_quiz(quiz_id):
    """
    Create a shareable link for a quiz - US-041
    
    Request body:
    {
        "expires_in_days": 7  // Optional: 1, 7, 30, or null for never
    }
    
    Returns:
    {
        "success": true,
        "link_id": 123,
        "token": "abc123...",
        "share_url": "http://localhost:5000/shared/quiz/abc123...",
        "expires_at": "2024-03-01 10:30:00"
    }
    """
    user_id = session.get('user_id')
    
    try:
        data = request.json or {}
        expires_in_days = data.get('expires_in_days')
        
        # Validate expires_in_days
        if expires_in_days is not None:
            if expires_in_days not in [1, 7, 30]:
                return jsonify({"error": "expires_in_days must be 1, 7, 30, or null"}), 400
        
        # Create the share link
        link_data = create_quiz_share_link(quiz_id, user_id, expires_in_days)
        
        if not link_data:
            return jsonify({"error": "Failed to create share link. Quiz not found or access denied."}), 404
        
        # Build the share URL
        share_url = url_for('shared_quiz', token=link_data['token'], _external=True)
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='share_quiz',
            entity_type='quiz',
            entity_id=quiz_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Created share link with token: {link_data['token'][:10]}..."
        )
        
        return jsonify({
            "success": True,
            "link_id": link_data['link_id'],
            "token": link_data['token'],
            "share_url": share_url,
            "expires_at": str(link_data['expires_at']) if link_data['expires_at'] else None
        })
        
    except Exception as e:
        print(f"Error sharing quiz: {e}")
        return jsonify({"error": f"Failed to share quiz: {str(e)}"}), 500


@app.route('/shared/quiz/<token>', methods=['GET'])
def shared_quiz(token):
    """
    Public endpoint to view a shared quiz - US-041
    
    This endpoint does not require authentication.
    Anyone with the token can view and take the quiz.
    
    Returns:
        HTML page with the quiz interface
    """
    try:
        # Get the quiz by share token (no user_id required)
        quiz = get_quiz_by_share_token(token)
        
        if not quiz:
            return render_template('error.html', 
                                 error_message="Quiz not found, link expired, or access revoked."), 404
        
        # Render a special shared quiz page
        return render_template('quiz_take.html', 
                             quiz_id=quiz['quiz_id'],
                             is_shared=True,
                             share_token=token,
                             quiz_title=quiz['title'],
                             book_title=quiz['book_title'],
                             creator_name=quiz.get('creator_name', 'Unknown'))
        
    except Exception as e:
        print(f"Error accessing shared quiz: {e}")
        return render_template('error.html', 
                             error_message="An error occurred while loading the quiz."), 500


@app.route('/quiz/<int:quiz_id>/share/links', methods=['GET'])
@login_required
def get_quiz_share_links_route(quiz_id):
    """
    Get all share links for a quiz - US-041
    
    Returns:
    {
        "links": [
            {
                "link_id": 123,
                "token": "abc123...",
                "share_url": "http://localhost:5000/shared/quiz/abc123...",
                "is_public": true,
                "expires_at": "2024-03-01 10:30:00",
                "view_count": 15,
                "is_revoked": false,
                "created_at": "2024-02-22 10:30:00"
            },
            ...
        ]
    }
    """
    user_id = session.get('user_id')
    
    try:
        links = get_quiz_share_links(quiz_id, user_id)
        
        if links is None:
            return jsonify({"error": "Quiz not found or access denied"}), 404
        
        # Add share URLs to each link
        for link in links:
            link['share_url'] = url_for('shared_quiz', token=link['token'], _external=True)
            # Convert datetime to string
            if link['expires_at']:
                link['expires_at'] = str(link['expires_at'])
            if link['created_at']:
                link['created_at'] = str(link['created_at'])
        
        return jsonify({"links": links})
        
    except Exception as e:
        print(f"Error getting quiz share links: {e}")
        return jsonify({"error": f"Failed to get share links: {str(e)}"}), 500


@app.route('/quiz/share/<int:link_id>/revoke', methods=['POST'])
@login_required
def revoke_quiz_share_link(link_id):
    """
    Revoke a quiz share link - US-041
    
    Returns:
    {
        "success": true,
        "message": "Share link revoked successfully"
    }
    """
    user_id = session.get('user_id')
    
    try:
        success = revoke_shared_link(link_id, user_id)
        
        if not success:
            return jsonify({"error": "Failed to revoke link. Link not found or access denied."}), 404
        
        # Log the activity
        ip_address = request.remote_addr
        user_agent = request.headers.get('User-Agent')
        log_activity(
            user_id=user_id,
            action='revoke_quiz_share',
            entity_type='shared_link',
            entity_id=link_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=f"Revoked quiz share link ID: {link_id}"
        )
        
        return jsonify({
            "success": True,
            "message": "Share link revoked successfully"
        })
        
    except Exception as e:
        print(f"Error revoking quiz share link: {e}")
        return jsonify({"error": f"Failed to revoke link: {str(e)}"}), 500


@app.route('/quiz/<int:quiz_id>/share/stats', methods=['GET'])
@login_required
def get_quiz_share_stats_route(quiz_id):
    """
    Get statistics about shared quiz usage - US-041
    
    Returns:
    {
        "total_links": 3,
        "total_views": 45,
        "total_attempts": 12,
        "links": [
            {
                "link_id": 123,
                "token": "abc123...",
                "view_count": 15,
                "attempt_count": 4,
                "created_at": "2024-02-22 10:30:00"
            },
            ...
        ]
    }
    """
    user_id = session.get('user_id')
    
    try:
        stats = get_shared_quiz_stats(quiz_id, user_id)
        
        if stats is None:
            return jsonify({"error": "Quiz not found or access denied"}), 404
        
        # Convert datetime objects to strings
        for link in stats['links']:
            if link.get('created_at'):
                link['created_at'] = str(link['created_at'])
        
        return jsonify(stats)
        
    except Exception as e:
        print(f"Error getting quiz share stats: {e}")
        return jsonify({"error": f"Failed to get share stats: {str(e)}"}), 500


@app.route('/shared/quiz/<token>/submit', methods=['POST'])
def submit_shared_quiz(token):
    """
    Submit a shared quiz attempt (public endpoint, no login required) - US-041
    
    Request body:
    {
        "answers": {
            "1": "A",
            "2": "True",
            "3": "photosynthesis"
        }
    }
    
    Returns:
    {
        "success": true,
        "attempt_id": 456,
        "score": 85.5,
        "correct_count": 8,
        "total_questions": 10,
        "time_taken": 300,
        "results": [...]
    }
    """
    try:
        # Get the quiz by share token
        quiz = get_quiz_by_share_token(token)
        
        if not quiz:
            return jsonify({"error": "Quiz not found, link expired, or access revoked"}), 404
        
        quiz_id = quiz['quiz_id']
        
        # Get answers from request
        data = request.json or {}
        answers = data.get('answers', {})
        
        if not answers:
            return jsonify({"error": "No answers provided"}), 400
        
        # Calculate score
        questions = quiz['questions']
        correct_count = 0
        total_questions = len(questions)
        results = []
        
        for question in questions:
            question_id = str(question['question_id'])
            user_answer = answers.get(question_id, '')
            correct_answer = question['correct_answer']
            is_correct = user_answer.strip().lower() == correct_answer.strip().lower()
            
            if is_correct:
                correct_count += 1
            
            results.append({
                'question_id': question['question_id'],
                'question_text': question['question_text'],
                'user_answer': user_answer,
                'correct_answer': correct_answer,
                'is_correct': is_correct,
                'explanation': question.get('explanation', '')
            })
        
        score = (correct_count / total_questions * 100) if total_questions > 0 else 0
        time_taken = data.get('time_taken', 0)
        
        # Save the attempt (use a special user_id for anonymous attempts, or null)
        # For shared quizzes, we'll use user_id = 0 to indicate anonymous
        attempt_id = save_quiz_attempt(
            quiz_id=quiz_id,
            user_id=0,  # Anonymous user
            score=score,
            time_taken=time_taken,
            answers=answers
        )
        
        if not attempt_id:
            return jsonify({"error": "Failed to save quiz attempt"}), 500
        
        # Track this attempt for the shared link
        track_shared_quiz_attempt(token, attempt_id)
        
        return jsonify({
            "success": True,
            "attempt_id": attempt_id,
            "score": round(score, 1),
            "correct_count": correct_count,
            "total_questions": total_questions,
            "time_taken": time_taken,
            "results": results
        })
        
    except Exception as e:
        print(f"Error submitting shared quiz: {e}")
        return jsonify({"error": f"Failed to submit quiz: {str(e)}"}), 500
