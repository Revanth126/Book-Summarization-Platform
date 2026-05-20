"""
File Handling Utilities Module
Task 2.2 - Requirements: 7.1

This module provides utilities for extracting text from various file formats:
- PDF files (using PyPDF2)
- DOCX files (using python-docx)
- RTF files (using striprtf)
- TXT files (plain text)

Also includes file validation and size checking.
"""

import os
from typing import Tuple, Optional
import mimetypes

# File extraction libraries
try:
    from PyPDF2 import PdfReader
except ImportError:
    PdfReader = None

try:
    from docx import Document
except ImportError:
    Document = None

try:
    from striprtf.striprtf import rtf_to_text
except ImportError:
    rtf_to_text = None


# Configuration
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB in bytes
ALLOWED_EXTENSIONS = {'.txt', '.pdf', '.docx', '.rtf'}
ALLOWED_MIME_TYPES = {
    'text/plain',
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/msword',
    'application/rtf',
    'text/rtf'
}


class FileValidationError(Exception):
    """Custom exception for file validation errors"""
    pass


class FileExtractionError(Exception):
    """Custom exception for file extraction errors"""
    pass


def validate_file(file_path: str, max_size: int = MAX_FILE_SIZE) -> Tuple[bool, str]:
    """
    Validate file before processing
    
    Args:
        file_path: Path to the file
        max_size: Maximum allowed file size in bytes
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check if file exists
    if not os.path.exists(file_path):
        return False, "File does not exist"
    
    # Check if it's a file (not directory)
    if not os.path.isfile(file_path):
        return False, "Path is not a file"
    
    # Check file size
    file_size = os.path.getsize(file_path)
    if file_size > max_size:
        max_mb = max_size / (1024 * 1024)
        return False, f"File size exceeds maximum allowed size of {max_mb}MB"
    
    if file_size == 0:
        return False, "File is empty"
    
    # Check file extension
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"File type '{ext}' is not supported. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
    
    return True, ""


def get_file_info(file_path: str) -> dict:
    """
    Get file information
    
    Args:
        file_path: Path to the file
    
    Returns:
        Dictionary with file information
    """
    file_size = os.path.getsize(file_path)
    filename = os.path.basename(file_path)
    _, ext = os.path.splitext(filename)
    
    mime_type, _ = mimetypes.guess_type(file_path)
    
    return {
        'filename': filename,
        'extension': ext.lower(),
        'size_bytes': file_size,
        'size_mb': round(file_size / (1024 * 1024), 2),
        'mime_type': mime_type
    }


def extract_text_from_txt(file_path: str) -> str:
    """
    Extract text from TXT file
    
    Args:
        file_path: Path to the TXT file
    
    Returns:
        Extracted text content
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        return text.strip()
    except UnicodeDecodeError:
        # Try with different encoding
        try:
            with open(file_path, 'r', encoding='latin-1') as f:
                text = f.read()
            return text.strip()
        except Exception as e:
            raise FileExtractionError(f"Failed to read TXT file: {str(e)}")
    except Exception as e:
        raise FileExtractionError(f"Failed to read TXT file: {str(e)}")


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from PDF file using PyPDF2
    
    Args:
        file_path: Path to the PDF file
    
    Returns:
        Extracted text content
    """
    if PdfReader is None:
        raise FileExtractionError("PyPDF2 library is not installed. Install with: pip install PyPDF2")
    
    try:
        reader = PdfReader(file_path)
        text_parts = []
        
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)
        
        full_text = '\n\n'.join(text_parts)
        
        if not full_text.strip():
            raise FileExtractionError("No text could be extracted from PDF. The file might be image-based or corrupted.")
        
        return full_text.strip()
    
    except FileExtractionError:
        raise
    except Exception as e:
        raise FileExtractionError(f"Failed to extract text from PDF: {str(e)}")


def extract_text_from_docx(file_path: str) -> str:
    """
    Extract text from DOCX file using python-docx
    
    Args:
        file_path: Path to the DOCX file
    
    Returns:
        Extracted text content
    """
    if Document is None:
        raise FileExtractionError("python-docx library is not installed. Install with: pip install python-docx")
    
    try:
        doc = Document(file_path)
        text_parts = []
        
        # Extract text from paragraphs
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)
        
        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text_parts.append(cell.text)
        
        full_text = '\n\n'.join(text_parts)
        
        if not full_text.strip():
            raise FileExtractionError("No text could be extracted from DOCX file.")
        
        return full_text.strip()
    
    except FileExtractionError:
        raise
    except Exception as e:
        raise FileExtractionError(f"Failed to extract text from DOCX: {str(e)}")


def extract_text_from_rtf(file_path: str) -> str:
    """
    Extract text from RTF file using striprtf
    
    Args:
        file_path: Path to the RTF file
    
    Returns:
        Extracted text content
    """
    if rtf_to_text is None:
        raise FileExtractionError("striprtf library is not installed. Install with: pip install striprtf")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            rtf_content = f.read()
        
        text = rtf_to_text(rtf_content)
        
        if not text.strip():
            raise FileExtractionError("No text could be extracted from RTF file.")
        
        return text.strip()
    
    except FileExtractionError:
        raise
    except UnicodeDecodeError:
        # Try with different encoding
        try:
            with open(file_path, 'r', encoding='latin-1') as f:
                rtf_content = f.read()
            text = rtf_to_text(rtf_content)
            return text.strip()
        except Exception as e:
            raise FileExtractionError(f"Failed to extract text from RTF: {str(e)}")
    except Exception as e:
        raise FileExtractionError(f"Failed to extract text from RTF: {str(e)}")


def extract_text_from_file(file_path: str, validate: bool = True) -> Tuple[str, dict]:
    """
    Main function to extract text from any supported file format
    
    Args:
        file_path: Path to the file
        validate: Whether to validate file before extraction
    
    Returns:
        Tuple of (extracted_text, file_info)
    
    Raises:
        FileValidationError: If file validation fails
        FileExtractionError: If text extraction fails
    """
    # Validate file
    if validate:
        is_valid, error_msg = validate_file(file_path)
        if not is_valid:
            raise FileValidationError(error_msg)
    
    # Get file info
    file_info = get_file_info(file_path)
    
    # Extract text based on file extension
    ext = file_info['extension']
    
    if ext == '.txt':
        text = extract_text_from_txt(file_path)
    elif ext == '.pdf':
        text = extract_text_from_pdf(file_path)
    elif ext == '.docx':
        text = extract_text_from_docx(file_path)
    elif ext == '.rtf':
        text = extract_text_from_rtf(file_path)
    else:
        raise FileExtractionError(f"Unsupported file type: {ext}")
    
    # Validate extracted text
    if not text or len(text.strip()) < 10:
        raise FileExtractionError("Extracted text is too short or empty")
    
    return text, file_info


def save_uploaded_file(file_obj, upload_dir: str = 'uploads') -> str:
    """
    Save uploaded file to disk
    
    Args:
        file_obj: File object from Flask request.files
        upload_dir: Directory to save uploaded files
    
    Returns:
        Path to saved file
    
    Raises:
        FileValidationError: If file validation fails
    """
    # Create upload directory if it doesn't exist
    os.makedirs(upload_dir, exist_ok=True)
    
    # Get filename and validate extension
    filename = file_obj.filename
    _, ext = os.path.splitext(filename)
    ext = ext.lower()
    
    if ext not in ALLOWED_EXTENSIONS:
        raise FileValidationError(f"File type '{ext}' is not supported")
    
    # Generate safe filename
    import time
    import hashlib
    timestamp = str(int(time.time()))
    hash_obj = hashlib.md5(filename.encode())
    safe_filename = f"{timestamp}_{hash_obj.hexdigest()[:8]}{ext}"
    
    file_path = os.path.join(upload_dir, safe_filename)
    
    # Save file
    file_obj.save(file_path)
    
    # Validate saved file
    is_valid, error_msg = validate_file(file_path)
    if not is_valid:
        # Remove invalid file
        if os.path.exists(file_path):
            os.remove(file_path)
        raise FileValidationError(error_msg)
    
    return file_path


def cleanup_file(file_path: str) -> bool:
    """
    Delete a file from disk
    
    Args:
        file_path: Path to the file to delete
    
    Returns:
        True if file was deleted, False otherwise
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False
    except Exception:
        return False


def get_word_count(text: str) -> int:
    """
    Count words in text
    
    Args:
        text: Text to count words in
    
    Returns:
        Number of words
    """
    return len(text.split())


def get_char_count(text: str, include_spaces: bool = True) -> int:
    """
    Count characters in text
    
    Args:
        text: Text to count characters in
        include_spaces: Whether to include spaces in count
    
    Returns:
        Number of characters
    """
    if include_spaces:
        return len(text)
    else:
        return len(text.replace(' ', '').replace('\n', '').replace('\t', ''))


def estimate_reading_time(text: str, words_per_minute: int = 200) -> int:
    """
    Estimate reading time in minutes
    
    Args:
        text: Text to estimate reading time for
        words_per_minute: Average reading speed
    
    Returns:
        Estimated reading time in minutes
    """
    word_count = get_word_count(text)
    minutes = word_count / words_per_minute
    return max(1, round(minutes))  # At least 1 minute
