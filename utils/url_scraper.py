"""
URL Scraping Utility Module
Task 2.4 - Requirements: 7.2

This module provides utilities for scraping text content from web pages:
- Extract main content from articles using BeautifulSoup4
- Handle common article formats
- Error handling for blocked/invalid URLs
- Support for various content structures
"""

import re
from typing import Tuple, Optional, Dict
from urllib.parse import urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    requests = None
    BeautifulSoup = None


# Configuration
REQUEST_TIMEOUT = 30  # seconds
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10MB
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'

# Common article content selectors (in order of priority)
ARTICLE_SELECTORS = [
    'article',
    '[role="main"]',
    'main',
    '.article-content',
    '.post-content',
    '.entry-content',
    '.content',
    '#content',
    '.story-body',
    '.article-body',
    '.post-body',
]

# Elements to remove (navigation, ads, etc.)
REMOVE_SELECTORS = [
    'nav',
    'header',
    'footer',
    'aside',
    '.advertisement',
    '.ad',
    '.sidebar',
    '.menu',
    '.navigation',
    '.comments',
    '.social-share',
    '.related-posts',
    'script',
    'style',
    'iframe',
    'noscript',
]


class URLScrapingError(Exception):
    """Custom exception for URL scraping errors"""
    pass


def validate_url(url: str) -> Tuple[bool, str]:
    """
    Validate URL format
    
    Args:
        url: URL to validate
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not url:
        return False, "URL is empty"
    
    # Check if URL has a scheme
    if not url.startswith(('http://', 'https://')):
        return False, "URL must start with http:// or https://"
    
    # Parse URL
    try:
        parsed = urlparse(url)
        
        if not parsed.netloc:
            return False, "Invalid URL format"
        
        # Extract hostname (without port)
        hostname = parsed.hostname
        if hostname:
            hostname_lower = hostname.lower()
            # Check for localhost or private IPs (security)
            if hostname_lower in ['localhost', '127.0.0.1', '0.0.0.0']:
                return False, "Cannot scrape localhost URLs"
        
        return True, ""
    
    except Exception as e:
        return False, f"Invalid URL: {str(e)}"


def fetch_url_content(url: str, timeout: int = REQUEST_TIMEOUT) -> Tuple[str, Dict]:
    """
    Fetch HTML content from URL
    
    Args:
        url: URL to fetch
        timeout: Request timeout in seconds
    
    Returns:
        Tuple of (html_content, metadata)
    
    Raises:
        URLScrapingError: If fetching fails
    """
    if requests is None:
        raise URLScrapingError("requests library is not installed. Install with: pip install requests")
    
    # Validate URL first (this will catch localhost URLs)
    is_valid, error_msg = validate_url(url)
    if not is_valid:
        raise URLScrapingError(error_msg)
    
    try:
        # Set headers to mimic a browser
        headers = {
            'User-Agent': USER_AGENT,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        # Make request
        response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        
        # Check response status
        if response.status_code == 403:
            raise URLScrapingError("Access forbidden (403). The website may be blocking automated requests.")
        elif response.status_code == 404:
            raise URLScrapingError("Page not found (404).")
        elif response.status_code == 429:
            raise URLScrapingError("Too many requests (429). Please try again later.")
        elif response.status_code >= 400:
            raise URLScrapingError(f"HTTP error {response.status_code}")
        
        # Check content length
        content_length = len(response.content)
        if content_length > MAX_CONTENT_LENGTH:
            raise URLScrapingError(f"Content too large ({content_length} bytes)")
        
        # Check content type
        content_type = response.headers.get('Content-Type', '').lower()
        if 'text/html' not in content_type and 'application/xhtml' not in content_type:
            raise URLScrapingError(f"Invalid content type: {content_type}. Expected HTML.")
        
        # Get metadata
        metadata = {
            'url': response.url,  # Final URL after redirects
            'status_code': response.status_code,
            'content_type': content_type,
            'content_length': content_length,
        }
        
        return response.text, metadata
    
    except requests.exceptions.Timeout:
        raise URLScrapingError(f"Request timed out after {timeout} seconds")
    except requests.exceptions.ConnectionError:
        raise URLScrapingError("Connection error. Please check your internet connection.")
    except requests.exceptions.TooManyRedirects:
        raise URLScrapingError("Too many redirects")
    except requests.exceptions.RequestException as e:
        raise URLScrapingError(f"Request failed: {str(e)}")
    except URLScrapingError:
        raise
    except Exception as e:
        raise URLScrapingError(f"Failed to fetch URL: {str(e)}")


def clean_text(text: str) -> str:
    """
    Clean extracted text
    
    Args:
        text: Raw text to clean
    
    Returns:
        Cleaned text
    """
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    # Remove multiple newlines
    text = re.sub(r'\n\s*\n', '\n\n', text)
    
    return text


def extract_article_content(html: str, url: str) -> Tuple[str, Dict]:
    """
    Extract main article content from HTML
    
    Args:
        html: HTML content
        url: Source URL (for metadata)
    
    Returns:
        Tuple of (extracted_text, metadata)
    
    Raises:
        URLScrapingError: If extraction fails
    """
    if BeautifulSoup is None:
        raise URLScrapingError("beautifulsoup4 library is not installed. Install with: pip install beautifulsoup4")
    
    try:
        # Parse HTML
        soup = BeautifulSoup(html, 'html.parser')
        
        # Extract metadata
        metadata = {
            'url': url,
            'title': None,
            'description': None,
            'author': None,
        }
        
        # Get title
        title_tag = soup.find('title')
        if title_tag:
            metadata['title'] = title_tag.get_text().strip()
        
        # Get meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            metadata['description'] = meta_desc.get('content').strip()
        
        # Get author
        meta_author = soup.find('meta', attrs={'name': 'author'})
        if meta_author and meta_author.get('content'):
            metadata['author'] = meta_author.get('content').strip()
        
        # Remove unwanted elements
        for selector in REMOVE_SELECTORS:
            for element in soup.select(selector):
                element.decompose()
        
        # Try to find main article content
        article_content = None
        
        for selector in ARTICLE_SELECTORS:
            article_content = soup.select_one(selector)
            if article_content:
                break
        
        # If no article content found, use body
        if not article_content:
            article_content = soup.find('body')
        
        if not article_content:
            raise URLScrapingError("Could not find main content in the page")
        
        # Extract text from paragraphs
        paragraphs = article_content.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        
        if not paragraphs:
            # Fallback: get all text
            text = article_content.get_text(separator='\n', strip=True)
        else:
            text_parts = []
            for para in paragraphs:
                text = para.get_text(strip=True)
                if text and len(text) > 20:  # Filter out very short paragraphs
                    text_parts.append(text)
            
            text = '\n\n'.join(text_parts)
        
        # Clean text
        text = clean_text(text)
        
        # Validate extracted text
        if not text or len(text) < 100:
            raise URLScrapingError("Extracted text is too short. The page may not contain readable content.")
        
        # Add word count to metadata
        metadata['word_count'] = len(text.split())
        
        return text, metadata
    
    except URLScrapingError:
        raise
    except Exception as e:
        raise URLScrapingError(f"Failed to extract content: {str(e)}")


def scrape_url(url: str, timeout: int = REQUEST_TIMEOUT) -> Tuple[str, Dict]:
    """
    Main function to scrape text content from a URL
    
    Args:
        url: URL to scrape
        timeout: Request timeout in seconds
    
    Returns:
        Tuple of (extracted_text, metadata)
    
    Raises:
        URLScrapingError: If scraping fails
    """
    # Fetch HTML content
    html, fetch_metadata = fetch_url_content(url, timeout)
    
    # Extract article content
    text, extract_metadata = extract_article_content(html, url)
    
    # Combine metadata
    metadata = {**fetch_metadata, **extract_metadata}
    
    return text, metadata


def scrape_multiple_urls(urls: list, timeout: int = REQUEST_TIMEOUT) -> Dict[str, Dict]:
    """
    Scrape multiple URLs
    
    Args:
        urls: List of URLs to scrape
        timeout: Request timeout in seconds per URL
    
    Returns:
        Dictionary mapping URLs to results (text and metadata) or errors
    """
    results = {}
    
    for url in urls:
        try:
            text, metadata = scrape_url(url, timeout)
            results[url] = {
                'success': True,
                'text': text,
                'metadata': metadata
            }
        except URLScrapingError as e:
            results[url] = {
                'success': False,
                'error': str(e)
            }
        except Exception as e:
            results[url] = {
                'success': False,
                'error': f"Unexpected error: {str(e)}"
            }
    
    return results


def is_url_accessible(url: str, timeout: int = 10) -> Tuple[bool, str]:
    """
    Check if a URL is accessible without fetching full content
    
    Args:
        url: URL to check
        timeout: Request timeout in seconds
    
    Returns:
        Tuple of (is_accessible, message)
    """
    if requests is None:
        return False, "requests library is not installed"
    
    # Validate URL format
    is_valid, error_msg = validate_url(url)
    if not is_valid:
        return False, error_msg
    
    try:
        headers = {'User-Agent': USER_AGENT}
        response = requests.head(url, headers=headers, timeout=timeout, allow_redirects=True)
        
        if response.status_code < 400:
            return True, "URL is accessible"
        else:
            return False, f"HTTP error {response.status_code}"
    
    except requests.exceptions.Timeout:
        return False, "Request timed out"
    except requests.exceptions.ConnectionError:
        return False, "Connection error"
    except Exception as e:
        return False, str(e)


def extract_links_from_html(html: str, base_url: str) -> list:
    """
    Extract all links from HTML content
    
    Args:
        html: HTML content
        base_url: Base URL for resolving relative links
    
    Returns:
        List of absolute URLs
    """
    if BeautifulSoup is None:
        return []
    
    try:
        from urllib.parse import urljoin
        
        soup = BeautifulSoup(html, 'html.parser')
        links = []
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # Convert relative URLs to absolute
            absolute_url = urljoin(base_url, href)
            
            # Validate URL
            is_valid, _ = validate_url(absolute_url)
            if is_valid:
                links.append(absolute_url)
        
        return list(set(links))  # Remove duplicates
    
    except Exception:
        return []


def get_page_title(url: str, timeout: int = 10) -> Optional[str]:
    """
    Get page title without extracting full content
    
    Args:
        url: URL to get title from
        timeout: Request timeout in seconds
    
    Returns:
        Page title or None if not found
    """
    try:
        html, _ = fetch_url_content(url, timeout)
        soup = BeautifulSoup(html, 'html.parser')
        
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text().strip()
        
        return None
    
    except Exception:
        return None
