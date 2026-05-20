/**
 * Utility Functions Module
 * Task 25.1 - Create utility functions module
 * 
 * Provides common utility functions used throughout the application:
 * - debounce: Debounce function calls for search and input handling
 * - formatDate: Format dates for display
 * - formatFileSize: Format file sizes in human-readable format
 * - showToast: Show notification toasts
 * - confirmDialog: Show confirmation dialogs
 */

/**
 * Debounce function to limit the rate of function calls
 * Useful for search inputs and API calls
 * 
 * @param {Function} func - Function to debounce
 * @param {number} wait - Wait time in milliseconds
 * @param {boolean} immediate - Execute immediately on first call
 * @returns {Function} Debounced function
 */
function debounce(func, wait, immediate = false) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            timeout = null;
            if (!immediate) func.apply(this, args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func.apply(this, args);
    };
}

/**
 * Format date for display in various formats
 * 
 * @param {Date|string} date - Date to format
 * @param {string} format - Format type: 'short', 'long', 'relative', 'time'
 * @returns {string} Formatted date string
 */
function formatDate(date, format = 'short') {
    if (!date) return '';
    
    const dateObj = date instanceof Date ? date : new Date(date);
    
    if (isNaN(dateObj.getTime())) {
        return 'Invalid Date';
    }
    
    const now = new Date();
    const diffMs = now - dateObj;
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    
    switch (format) {
        case 'short':
            return dateObj.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric'
            });
            
        case 'long':
            return dateObj.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'long',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
            });
            
        case 'time':
            return dateObj.toLocaleTimeString('en-US', {
                hour: '2-digit',
                minute: '2-digit'
            });
            
        case 'relative':
            if (diffDays === 0) {
                const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
                const diffMinutes = Math.floor(diffMs / (1000 * 60));
                
                if (diffHours === 0) {
                    if (diffMinutes === 0) return 'Just now';
                    return `${diffMinutes} minute${diffMinutes !== 1 ? 's' : ''} ago`;
                }
                return `${diffHours} hour${diffHours !== 1 ? 's' : ''} ago`;
            } else if (diffDays === 1) {
                return 'Yesterday';
            } else if (diffDays < 7) {
                return `${diffDays} days ago`;
            } else if (diffDays < 30) {
                const weeks = Math.floor(diffDays / 7);
                return `${weeks} week${weeks !== 1 ? 's' : ''} ago`;
            } else {
                return formatDate(dateObj, 'short');
            }
            
        default:
            return dateObj.toLocaleDateString();
    }
}

/**
 * Format file size in human-readable format
 * 
 * @param {number} bytes - File size in bytes
 * @param {number} decimals - Number of decimal places
 * @returns {string} Formatted file size
 */
function formatFileSize(bytes, decimals = 2) {
    if (!bytes || bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB'];
    
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

/**
 * Show toast notification
 * 
 * @param {string} message - Message to display
 * @param {string} type - Toast type: 'success', 'error', 'warning', 'info'
 * @param {number} duration - Duration in milliseconds (0 = permanent)
 * @param {Object} options - Additional options
 */
function showToast(message, type = 'info', duration = 4000, options = {}) {
    const {
        position = 'top-right',
        closable = true,
        action = null,
        actionText = 'Action'
    } = options;
    
    // Create toast container if it doesn't exist
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = `toast-container toast-${position}`;
        document.body.appendChild(container);
    }
    
    // Create toast element
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    // Toast content
    const content = document.createElement('div');
    content.className = 'toast-content';
    
    // Icon based on type
    const icon = document.createElement('span');
    icon.className = 'toast-icon';
    const icons = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ'
    };
    icon.textContent = icons[type] || icons.info;
    
    // Message
    const messageEl = document.createElement('span');
    messageEl.className = 'toast-message';
    messageEl.textContent = message;
    
    content.appendChild(icon);
    content.appendChild(messageEl);
    
    // Action button
    if (action && typeof action === 'function') {
        const actionBtn = document.createElement('button');
        actionBtn.className = 'toast-action';
        actionBtn.textContent = actionText;
        actionBtn.onclick = (e) => {
            e.stopPropagation();
            action();
            removeToast(toast);
        };
        content.appendChild(actionBtn);
    }
    
    // Close button
    if (closable) {
        const closeBtn = document.createElement('button');
        closeBtn.className = 'toast-close';
        closeBtn.innerHTML = '×';
        closeBtn.onclick = (e) => {
            e.stopPropagation();
            removeToast(toast);
        };
        content.appendChild(closeBtn);
    }
    
    toast.appendChild(content);
    
    // Add to container
    container.appendChild(toast);
    
    // Animate in
    setTimeout(() => toast.classList.add('toast-show'), 10);
    
    // Auto remove
    if (duration > 0) {
        setTimeout(() => removeToast(toast), duration);
    }
    
    // Click to dismiss
    if (closable) {
        toast.onclick = () => removeToast(toast);
    }
    
    return toast;
}

/**
 * Remove toast notification
 * 
 * @param {HTMLElement} toast - Toast element to remove
 */
function removeToast(toast) {
    if (!toast || !toast.parentNode) return;
    
    toast.classList.add('toast-hide');
    setTimeout(() => {
        if (toast.parentNode) {
            toast.parentNode.removeChild(toast);
        }
    }, 300);
}

/**
 * Show confirmation dialog
 * 
 * @param {string} message - Confirmation message
 * @param {Object} options - Dialog options
 * @returns {Promise<boolean>} Promise that resolves to true if confirmed
 */
function confirmDialog(message, options = {}) {
    const {
        title = 'Confirm Action',
        confirmText = 'Confirm',
        cancelText = 'Cancel',
        type = 'warning',
        html = false
    } = options;
    
    return new Promise((resolve) => {
        // Create overlay
        const overlay = document.createElement('div');
        overlay.className = 'confirm-overlay';
        
        // Create dialog
        const dialog = document.createElement('div');
        dialog.className = `confirm-dialog confirm-${type}`;
        
        // Dialog header
        const header = document.createElement('div');
        header.className = 'confirm-header';
        
        const titleEl = document.createElement('h3');
        titleEl.textContent = title;
        header.appendChild(titleEl);
        
        // Dialog body
        const body = document.createElement('div');
        body.className = 'confirm-body';
        
        const messageEl = document.createElement('p');
        if (html) {
            messageEl.innerHTML = message;
        } else {
            messageEl.textContent = message;
        }
        body.appendChild(messageEl);
        
        // Dialog footer
        const footer = document.createElement('div');
        footer.className = 'confirm-footer';
        
        const cancelBtn = document.createElement('button');
        cancelBtn.className = 'btn btn-secondary confirm-cancel';
        cancelBtn.textContent = cancelText;
        
        const confirmBtn = document.createElement('button');
        confirmBtn.className = `btn btn-${type === 'danger' ? 'danger' : 'primary'} confirm-confirm`;
        confirmBtn.textContent = confirmText;
        
        footer.appendChild(cancelBtn);
        footer.appendChild(confirmBtn);
        
        // Assemble dialog
        dialog.appendChild(header);
        dialog.appendChild(body);
        dialog.appendChild(footer);
        overlay.appendChild(dialog);
        
        // Event handlers
        const cleanup = () => {
            overlay.classList.add('confirm-hide');
            setTimeout(() => {
                if (overlay.parentNode) {
                    overlay.parentNode.removeChild(overlay);
                }
            }, 300);
        };
        
        cancelBtn.onclick = () => {
            cleanup();
            resolve(false);
        };
        
        confirmBtn.onclick = () => {
            cleanup();
            resolve(true);
        };
        
        // Close on overlay click
        overlay.onclick = (e) => {
            if (e.target === overlay) {
                cleanup();
                resolve(false);
            }
        };
        
        // Close on Escape key
        const handleKeydown = (e) => {
            if (e.key === 'Escape') {
                cleanup();
                resolve(false);
                document.removeEventListener('keydown', handleKeydown);
            }
        };
        document.addEventListener('keydown', handleKeydown);
        
        // Add to page
        document.body.appendChild(overlay);
        
        // Animate in
        setTimeout(() => overlay.classList.add('confirm-show'), 10);
        
        // Focus confirm button
        setTimeout(() => confirmBtn.focus(), 100);
    });
}

/**
 * Utility function to safely parse JSON
 * 
 * @param {string} jsonString - JSON string to parse
 * @param {*} defaultValue - Default value if parsing fails
 * @returns {*} Parsed object or default value
 */
function safeJsonParse(jsonString, defaultValue = null) {
    try {
        return JSON.parse(jsonString);
    } catch (e) {
        console.warn('Failed to parse JSON:', e);
        return defaultValue;
    }
}

/**
 * Utility function to generate unique IDs
 * 
 * @param {string} prefix - Optional prefix for the ID
 * @returns {string} Unique ID
 */
function generateId(prefix = 'id') {
    return `${prefix}-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * Utility function to escape HTML to prevent XSS
 * 
 * @param {string} text - Text to escape
 * @returns {string} Escaped text
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Utility function to copy text to clipboard
 * 
 * @param {string} text - Text to copy
 * @returns {Promise<boolean>} Promise that resolves to true if successful
 */
async function copyToClipboard(text) {
    try {
        if (navigator.clipboard && window.isSecureContext) {
            await navigator.clipboard.writeText(text);
            return true;
        } else {
            // Fallback for older browsers
            const textArea = document.createElement('textarea');
            textArea.value = text;
            textArea.style.position = 'fixed';
            textArea.style.left = '-999999px';
            textArea.style.top = '-999999px';
            document.body.appendChild(textArea);
            textArea.focus();
            textArea.select();
            
            const result = document.execCommand('copy');
            document.body.removeChild(textArea);
            return result;
        }
    } catch (error) {
        console.error('Failed to copy to clipboard:', error);
        return false;
    }
}

/**
 * Utility function to validate email format
 * 
 * @param {string} email - Email to validate
 * @returns {boolean} True if valid email format
 */
function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

/**
 * Utility function to throttle function calls
 * 
 * @param {Function} func - Function to throttle
 * @param {number} limit - Time limit in milliseconds
 * @returns {Function} Throttled function
 */
function throttle(func, limit) {
    let inThrottle;
    return function(...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

/**
 * CSRF Token Management - Task 27.2
 * Provides CSRF token functionality for secure form submissions
 */

// Global CSRF token storage
let csrfToken = null;

/**
 * Get CSRF token from server
 * 
 * @returns {Promise<string>} Promise that resolves to CSRF token
 */
async function getCsrfToken() {
    if (csrfToken) {
        return csrfToken;
    }
    
    try {
        const response = await fetch('/csrf_token');
        const data = await response.json();
        csrfToken = data.csrf_token;
        return csrfToken;
    } catch (error) {
        console.error('Failed to get CSRF token:', error);
        throw error;
    }
}

/**
 * Make secure fetch request with CSRF token
 * 
 * @param {string} url - Request URL
 * @param {Object} options - Fetch options
 * @returns {Promise<Response>} Fetch response
 */
async function secureFetch(url, options = {}) {
    const token = await getCsrfToken();
    
    const headers = {
        'Content-Type': 'application/json',
        'X-CSRFToken': token,
        ...options.headers
    };
    
    return fetch(url, {
        ...options,
        headers
    });
}

/**
 * Submit form data securely with CSRF protection
 * 
 * @param {string} url - Form action URL
 * @param {Object} data - Form data object
 * @param {Object} options - Additional options
 * @returns {Promise<Object>} Response data
 */
async function submitSecureForm(url, data, options = {}) {
    try {
        const response = await secureFetch(url, {
            method: 'POST',
            body: JSON.stringify(data),
            ...options
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('Secure form submission failed:', error);
        throw error;
    }
}

/**
 * Initialize CSRF token on page load
 */
function initializeCsrf() {
    // Pre-fetch CSRF token
    getCsrfToken().catch(error => {
        console.warn('Failed to initialize CSRF token:', error);
    });
}

// Initialize CSRF when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeCsrf);
} else {
    initializeCsrf();
}

// Export functions for use in other modules
window.Utils = {
    debounce,
    formatDate,
    formatFileSize,
    showToast,
    removeToast,
    confirmDialog,
    safeJsonParse,
    generateId,
    escapeHtml,
    copyToClipboard,
    isValidEmail,
    throttle,
    getCsrfToken,
    secureFetch,
    submitSecureForm
};

// Also export individual functions for backward compatibility
window.debounce = debounce;
window.formatDate = formatDate;
window.formatFileSize = formatFileSize;
window.showToast = showToast;
window.confirmDialog = confirmDialog;
window.getCsrfToken = getCsrfToken;
window.secureFetch = secureFetch;
window.submitSecureForm = submitSecureForm;