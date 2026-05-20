"""
Input Validation Module - Task 27.3
Requirements: NFR-006

Provides comprehensive input validation functions for security and data integrity.
Includes validation for:
- Email addresses
- Passwords
- Text content
- File uploads
- User input sanitization
- SQL injection prevention
- XSS prevention
"""

import re
import html
import bleach
from typing import Optional, List, Dict, Any, Union
import os
from werkzeug.utils import secure_filename

# Email validation regex (RFC 5322 compliant)
EMAIL_REGEX = re.compile(
    r'^[a-zA-Z0-9.!#$%&\'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$'
)

# Password strength requirements
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128

# Text content limits
MAX_TEXT_LENGTH = 50000  # 50KB of text
MIN_TEXT_LENGTH = 1
MAX_TITLE_LENGTH = 200
MAX_NAME_LENGTH = 100

# File upload limits
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'docx', 'rtf', 'jpg', 'jpeg', 'png', 'gif'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# HTML sanitization settings
ALLOWED_HTML_TAGS = [
    'p', 'br', 'strong', 'em', 'u', 'ol', 'ul', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'blockquote', 'code', 'pre', 'a', 'img'
]
ALLOWED_HTML_ATTRIBUTES = {
    'a': ['href', 'title'],
    'img': ['src', 'alt', 'title', 'width', 'height'],
    '*': ['class']
}

class ValidationError(Exception):
    """Custom exception for validation errors"""
    def __init__(self, message: str, field: str = None):
        self.message = message
        self.field = field
        super().__init__(self.message)

def validate_email(email: str) -> str:
    """
    Validate email address format
    
    Args:
        email: Email address to validate
        
    Returns:
        Cleaned email address
        
    Raises:
        ValidationError: If email is invalid
    """
    if not email:
        raise ValidationError("Email is required", "email")
    
    email = email.strip().lower()
    
    if len(email) > 254:  # RFC 5321 limit
        raise ValidationError("Email address is too long", "email")
    
    if not EMAIL_REGEX.match(email):
        raise ValidationError("Invalid email address format", "email")
    
    return email

def validate_password(password: str, confirm_password: str = None) -> str:
    """
    Validate password strength and requirements
    
    Args:
        password: Password to validate
        confirm_password: Optional password confirmation
        
    Returns:
        Original password (not hashed)
        
    Raises:
        ValidationError: If password doesn't meet requirements
    """
    if not password:
        raise ValidationError("Password is required", "password")
    
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValidationError(f"Password must be at least {PASSWORD_MIN_LENGTH} characters long", "password")
    
    if len(password) > PASSWORD_MAX_LENGTH:
        raise ValidationError(f"Password must be no more than {PASSWORD_MAX_LENGTH} characters long", "password")
    
    # Check for required character types
    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
    
    if not has_upper:
        raise ValidationError("Password must contain at least one uppercase letter", "password")
    
    if not has_lower:
        raise ValidationError("Password must contain at least one lowercase letter", "password")
    
    if not has_digit:
        raise ValidationError("Password must contain at least one number", "password")
    
    # Check password confirmation if provided
    if confirm_password is not None and password != confirm_password:
        raise ValidationError("Passwords do not match", "confirm_password")
    
    return password

def validate_name(name: str, field_name: str = "name") -> str:
    """
    Validate user name
    
    Args:
        name: Name to validate
        field_name: Field name for error messages
        
    Returns:
        Cleaned name
        
    Raises:
        ValidationError: If name is invalid
    """
    if not name:
        raise ValidationError(f"{field_name.capitalize()} is required", field_name)
    
    name = name.strip()
    
    if len(name) < 2:
        raise ValidationError(f"{field_name.capitalize()} must be at least 2 characters long", field_name)
    
    if len(name) > MAX_NAME_LENGTH:
        raise ValidationError(f"{field_name.capitalize()} must be no more than {MAX_NAME_LENGTH} characters long", field_name)
    
    # Check for valid characters (letters, spaces, hyphens, apostrophes)
    if not re.match(r"^[a-zA-Z\s\-'\.]+$", name):
        raise ValidationError(f"{field_name.capitalize()} contains invalid characters", field_name)
    
    return name

def validate_title(title: str, field_name: str = "title") -> str:
    """
    Validate book/content title
    
    Args:
        title: Title to validate
        field_name: Field name for error messages
        
    Returns:
        Cleaned title
        
    Raises:
        ValidationError: If title is invalid
    """
    if not title:
        raise ValidationError(f"{field_name.capitalize()} is required", field_name)
    
    title = title.strip()
    
    if len(title) < 1:
        raise ValidationError(f"{field_name.capitalize()} cannot be empty", field_name)
    
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError(f"{field_name.capitalize()} must be no more than {MAX_TITLE_LENGTH} characters long", field_name)
    
    # Sanitize HTML and remove potentially dangerous content
    title = sanitize_html(title, strip_tags=True)
    
    return title

def validate_text_content(text: str, field_name: str = "text") -> str:
    """
    Validate text content for summarization
    
    Args:
        text: Text content to validate
        field_name: Field name for error messages
        
    Returns:
        Cleaned text content
        
    Raises:
        ValidationError: If text is invalid
    """
    if not text:
        raise ValidationError(f"{field_name.capitalize()} is required", field_name)
    
    text = text.strip()
    
    if len(text) < MIN_TEXT_LENGTH:
        raise ValidationError(f"{field_name.capitalize()} must be at least {MIN_TEXT_LENGTH} characters long", field_name)
    
    if len(text) > MAX_TEXT_LENGTH:
        raise ValidationError(f"{field_name.capitalize()} must be no more than {MAX_TEXT_LENGTH} characters long", field_name)
    
    # Basic content validation - check for suspicious patterns
    if re.search(r'<script[^>]*>.*?</script>', text, re.IGNORECASE | re.DOTALL):
        raise ValidationError("Text content contains potentially dangerous scripts", field_name)
    
    return text

def validate_file_upload(file, allowed_extensions: set = None) -> Dict[str, Any]:
    """
    Validate uploaded file
    
    Args:
        file: Werkzeug FileStorage object
        allowed_extensions: Set of allowed file extensions
        
    Returns:
        Dictionary with file validation info
        
    Raises:
        ValidationError: If file is invalid
    """
    if not file:
        raise ValidationError("No file provided", "file")
    
    if file.filename == '':
        raise ValidationError("No file selected", "file")
    
    # Use provided extensions or default
    extensions = allowed_extensions or ALLOWED_EXTENSIONS
    
    # Validate filename
    filename = secure_filename(file.filename)
    if not filename:
        raise ValidationError("Invalid filename", "file")
    
    # Check file extension
    if '.' not in filename:
        raise ValidationError("File must have an extension", "file")
    
    extension = filename.rsplit('.', 1)[1].lower()
    if extension not in extensions:
        raise ValidationError(f"File type not allowed. Allowed types: {', '.join(extensions)}", "file")
    
    # Check file size (if we can determine it)
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)  # Reset file pointer
    
    if file_size > MAX_FILE_SIZE:
        raise ValidationError(f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB", "file")
    
    if file_size == 0:
        raise ValidationError("File is empty", "file")
    
    return {
        'filename': filename,
        'extension': extension,
        'size': file_size,
        'size_mb': round(file_size / (1024 * 1024), 2)
    }

def sanitize_html(text: str, strip_tags: bool = False) -> str:
    """
    Sanitize HTML content to prevent XSS attacks
    
    Args:
        text: HTML text to sanitize
        strip_tags: If True, remove all HTML tags
        
    Returns:
        Sanitized HTML text
    """
    if not text:
        return ""
    
    if strip_tags:
        # Remove all HTML tags
        return bleach.clean(text, tags=[], attributes={}, strip=True)
    else:
        # Allow safe HTML tags only
        return bleach.clean(
            text,
            tags=ALLOWED_HTML_TAGS,
            attributes=ALLOWED_HTML_ATTRIBUTES,
            strip=True
        )

def escape_sql_like(text: str) -> str:
    """
    Escape special characters in SQL LIKE patterns
    
    Args:
        text: Text to escape
        
    Returns:
        Escaped text safe for SQL LIKE queries
    """
    if not text:
        return ""
    
    # Escape SQL LIKE wildcards
    text = text.replace('\\', '\\\\')  # Escape backslashes first
    text = text.replace('%', '\\%')    # Escape percent signs
    text = text.replace('_', '\\_')    # Escape underscores
    
    return text

def validate_search_query(query: str) -> str:
    """
    Validate and sanitize search query
    
    Args:
        query: Search query to validate
        
    Returns:
        Cleaned search query
        
    Raises:
        ValidationError: If query is invalid
    """
    if not query:
        raise ValidationError("Search query is required", "query")
    
    query = query.strip()
    
    if len(query) < 3:
        raise ValidationError("Search query must be at least 3 characters long", "query")
    
    if len(query) > 100:
        raise ValidationError("Search query must be no more than 100 characters long", "query")
    
    # Remove potentially dangerous characters
    query = re.sub(r'[<>"\']', '', query)
    
    return query

def validate_pagination(page: Union[str, int], per_page: Union[str, int]) -> Dict[str, int]:
    """
    Validate pagination parameters
    
    Args:
        page: Page number
        per_page: Items per page
        
    Returns:
        Dictionary with validated pagination values
        
    Raises:
        ValidationError: If pagination parameters are invalid
    """
    try:
        page = int(page) if page else 1
        per_page = int(per_page) if per_page else 10
    except (ValueError, TypeError):
        raise ValidationError("Invalid pagination parameters", "pagination")
    
    if page < 1:
        raise ValidationError("Page number must be at least 1", "page")
    
    if page > 10000:  # Reasonable upper limit
        raise ValidationError("Page number too large", "page")
    
    if per_page < 1:
        raise ValidationError("Items per page must be at least 1", "per_page")
    
    if per_page > 100:  # Reasonable upper limit
        raise ValidationError("Items per page cannot exceed 100", "per_page")
    
    return {
        'page': page,
        'per_page': per_page,
        'offset': (page - 1) * per_page
    }

def validate_id(id_value: Union[str, int], field_name: str = "id") -> int:
    """
    Validate ID parameter
    
    Args:
        id_value: ID value to validate
        field_name: Field name for error messages
        
    Returns:
        Validated integer ID
        
    Raises:
        ValidationError: If ID is invalid
    """
    try:
        id_int = int(id_value)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid {field_name}", field_name)
    
    if id_int < 1:
        raise ValidationError(f"{field_name.capitalize()} must be a positive integer", field_name)
    
    if id_int > 2147483647:  # MySQL INT max value
        raise ValidationError(f"{field_name.capitalize()} too large", field_name)
    
    return id_int

def validate_enum(value: str, allowed_values: List[str], field_name: str) -> str:
    """
    Validate enumeration value
    
    Args:
        value: Value to validate
        allowed_values: List of allowed values
        field_name: Field name for error messages
        
    Returns:
        Validated value
        
    Raises:
        ValidationError: If value is not in allowed list
    """
    if not value:
        raise ValidationError(f"{field_name.capitalize()} is required", field_name)
    
    if value not in allowed_values:
        raise ValidationError(
            f"Invalid {field_name}. Must be one of: {', '.join(allowed_values)}", 
            field_name
        )
    
    return value

def validate_json_data(data: Dict[str, Any], required_fields: List[str]) -> Dict[str, Any]:
    """
    Validate JSON request data
    
    Args:
        data: JSON data dictionary
        required_fields: List of required field names
        
    Returns:
        Validated data dictionary
        
    Raises:
        ValidationError: If required fields are missing
    """
    if not isinstance(data, dict):
        raise ValidationError("Invalid JSON data format", "data")
    
    missing_fields = []
    for field in required_fields:
        if field not in data or data[field] is None or data[field] == '':
            missing_fields.append(field)
    
    if missing_fields:
        raise ValidationError(
            f"Missing required fields: {', '.join(missing_fields)}", 
            "required_fields"
        )
    
    return data

# Validation decorator for Flask routes
def validate_request(validation_rules: Dict[str, callable]):
    """
    Decorator to validate Flask request data
    
    Args:
        validation_rules: Dictionary mapping field names to validation functions
        
    Returns:
        Decorator function
    """
    def decorator(f):
        def wrapper(*args, **kwargs):
            from flask import request, jsonify
            
            try:
                # Get request data
                if request.is_json:
                    data = request.get_json() or {}
                else:
                    data = request.form.to_dict()
                
                # Apply validation rules
                validated_data = {}
                for field, validator in validation_rules.items():
                    if field in data:
                        validated_data[field] = validator(data[field])
                
                # Add validated data to request context
                request.validated_data = validated_data
                
                return f(*args, **kwargs)
                
            except ValidationError as e:
                return jsonify({
                    "error": e.message,
                    "field": e.field
                }), 400
            except Exception as e:
                return jsonify({
                    "error": "Validation failed",
                    "details": str(e)
                }), 400
        
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator