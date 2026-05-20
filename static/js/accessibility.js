/* ============================================================================
   ACCESSIBILITY CONTROLS - Task 8.4 (US-021)
   JavaScript for managing accessibility features
   ============================================================================ */

class AccessibilityManager {
    constructor() {
        this.settings = {
            fontSize: 'medium',
            highContrast: false
        };
        
        // Load saved settings from localStorage
        this.loadSettings();
        
        // Apply saved settings
        this.applySettings();
        
        // Initialize event listeners
        this.initEventListeners();
    }
    
    /**
     * Load settings from localStorage
     */
    loadSettings() {
        const saved = localStorage.getItem('accessibility_settings');
        if (saved) {
            try {
                this.settings = JSON.parse(saved);
            } catch (e) {
                console.error('Failed to load accessibility settings:', e);
            }
        }
    }
    
    /**
     * Save settings to localStorage
     */
    saveSettings() {
        try {
            localStorage.setItem('accessibility_settings', JSON.stringify(this.settings));
        } catch (e) {
            console.error('Failed to save accessibility settings:', e);
        }
    }
    
    /**
     * Apply current settings to the page
     */
    applySettings() {
        // Apply font size
        this.setFontSize(this.settings.fontSize, false);
        
        // Apply high contrast
        this.setHighContrast(this.settings.highContrast, false);
    }
    
    /**
     * Initialize event listeners
     */
    initEventListeners() {
        // Font size buttons
        document.querySelectorAll('[data-font-size]').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const size = e.target.dataset.fontSize;
                this.setFontSize(size);
            });
        });
        
        // High contrast toggle
        const highContrastToggle = document.getElementById('highContrastToggle');
        if (highContrastToggle) {
            highContrastToggle.addEventListener('change', (e) => {
                this.setHighContrast(e.target.checked);
            });
        }
        
        // Panel toggle button
        const toggleBtn = document.querySelector('.accessibility-toggle-btn');
        if (toggleBtn) {
            toggleBtn.addEventListener('click', () => {
                this.togglePanel();
            });
        }
        
        // Panel close button
        const closeBtn = document.querySelector('.accessibility-panel-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => {
                this.closePanel();
            });
        }
        
        // Close panel on Escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closePanel();
            }
        });
        
        // Keyboard shortcut: Alt+A to toggle accessibility panel
        document.addEventListener('keydown', (e) => {
            if (e.altKey && e.key === 'a') {
                e.preventDefault();
                this.togglePanel();
            }
        });
    }
    
    /**
     * Set font size
     * @param {string} size - 'small', 'medium', or 'large'
     * @param {boolean} save - Whether to save the setting
     */
    setFontSize(size, save = true) {
        // Remove all font size classes
        document.body.classList.remove('font-size-small', 'font-size-medium', 'font-size-large');
        
        // Add new font size class
        document.body.classList.add(`font-size-${size}`);
        
        // Update active button
        document.querySelectorAll('[data-font-size]').forEach(btn => {
            btn.classList.remove('active');
            if (btn.dataset.fontSize === size) {
                btn.classList.add('active');
            }
        });
        
        // Update settings
        this.settings.fontSize = size;
        
        // Save if requested
        if (save) {
            this.saveSettings();
            this.showNotification(`Font size changed to ${size}`);
        }
    }
    
    /**
     * Set high contrast mode
     * @param {boolean} enabled - Whether to enable high contrast
     * @param {boolean} save - Whether to save the setting
     */
    setHighContrast(enabled, save = true) {
        if (enabled) {
            document.body.classList.add('high-contrast');
        } else {
            document.body.classList.remove('high-contrast');
        }
        
        // Update toggle
        const toggle = document.getElementById('highContrastToggle');
        if (toggle) {
            toggle.checked = enabled;
        }
        
        // Update settings
        this.settings.highContrast = enabled;
        
        // Save if requested
        if (save) {
            this.saveSettings();
            this.showNotification(`High contrast mode ${enabled ? 'enabled' : 'disabled'}`);
        }
    }
    
    /**
     * Toggle accessibility panel
     */
    togglePanel() {
        const panel = document.querySelector('.accessibility-panel');
        if (panel) {
            panel.classList.toggle('open');
            
            // Set focus to first interactive element when opening
            if (panel.classList.contains('open')) {
                const firstBtn = panel.querySelector('button, [tabindex="0"]');
                if (firstBtn) {
                    setTimeout(() => firstBtn.focus(), 100);
                }
            }
        }
    }
    
    /**
     * Close accessibility panel
     */
    closePanel() {
        const panel = document.querySelector('.accessibility-panel');
        if (panel && panel.classList.contains('open')) {
            panel.classList.remove('open');
        }
    }
    
    /**
     * Show notification
     * @param {string} message - Notification message
     */
    showNotification(message) {
        // Create notification element if it doesn't exist
        let notification = document.querySelector('.accessibility-notification');
        if (!notification) {
            notification = document.createElement('div');
            notification.className = 'accessibility-notification';
            notification.setAttribute('role', 'status');
            notification.setAttribute('aria-live', 'polite');
            document.body.appendChild(notification);
        }
        
        // Set message
        notification.textContent = message;
        notification.classList.add('show');
        
        // Hide after 3 seconds
        setTimeout(() => {
            notification.classList.remove('show');
        }, 3000);
    }
    
    /**
     * Reset all settings to default
     */
    resetSettings() {
        this.settings = {
            fontSize: 'medium',
            highContrast: false
        };
        
        this.applySettings();
        this.saveSettings();
        this.showNotification('Accessibility settings reset to default');
    }
}

// Initialize accessibility manager when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.accessibilityManager = new AccessibilityManager();
});

/* ============================================================================
   KEYBOARD NAVIGATION ENHANCEMENTS
   ============================================================================ */

/**
 * Trap focus within modal dialogs
 * @param {HTMLElement} modal - Modal element
 */
function trapFocus(modal) {
    const focusableElements = modal.querySelectorAll(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );
    
    const firstFocusable = focusableElements[0];
    const lastFocusable = focusableElements[focusableElements.length - 1];
    
    modal.addEventListener('keydown', (e) => {
        if (e.key === 'Tab') {
            if (e.shiftKey) {
                // Shift + Tab
                if (document.activeElement === firstFocusable) {
                    e.preventDefault();
                    lastFocusable.focus();
                }
            } else {
                // Tab
                if (document.activeElement === lastFocusable) {
                    e.preventDefault();
                    firstFocusable.focus();
                }
            }
        }
    });
}

/**
 * Make book cards keyboard navigable
 */
function enhanceBookCardAccessibility() {
    document.querySelectorAll('.book-card').forEach(card => {
        // Make card focusable
        if (!card.hasAttribute('tabindex')) {
            card.setAttribute('tabindex', '0');
        }
        
        // Add keyboard event listeners
        card.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                card.click();
            }
        });
    });
}

/**
 * Announce dynamic content changes to screen readers
 * @param {string} message - Message to announce
 * @param {string} priority - 'polite' or 'assertive'
 */
function announceToScreenReader(message, priority = 'polite') {
    const announcement = document.createElement('div');
    announcement.setAttribute('role', 'status');
    announcement.setAttribute('aria-live', priority);
    announcement.setAttribute('aria-atomic', 'true');
    announcement.className = 'sr-only';
    announcement.textContent = message;
    
    document.body.appendChild(announcement);
    
    // Remove after announcement
    setTimeout(() => {
        document.body.removeChild(announcement);
    }, 1000);
}

/**
 * Initialize modal accessibility
 */
function initModalAccessibility() {
    document.querySelectorAll('.modal').forEach(modal => {
        // Trap focus when modal is open
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                if (mutation.attributeName === 'class') {
                    if (!modal.classList.contains('hidden')) {
                        // Modal opened
                        trapFocus(modal);
                        
                        // Set focus to first focusable element
                        const firstFocusable = modal.querySelector(
                            'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
                        );
                        if (firstFocusable) {
                            setTimeout(() => firstFocusable.focus(), 100);
                        }
                        
                        // Announce modal opening
                        const modalTitle = modal.querySelector('h2, .modal-title');
                        if (modalTitle) {
                            announceToScreenReader(`${modalTitle.textContent} dialog opened`, 'assertive');
                        }
                    }
                }
            });
        });
        
        observer.observe(modal, { attributes: true });
    });
}

// Initialize enhancements when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    enhanceBookCardAccessibility();
    initModalAccessibility();
});

// Re-enhance book cards when they are dynamically added
const bookListObserver = new MutationObserver(() => {
    enhanceBookCardAccessibility();
});

document.addEventListener('DOMContentLoaded', () => {
    const booksList = document.getElementById('booksList');
    if (booksList) {
        bookListObserver.observe(booksList, { childList: true, subtree: true });
    }
});

/* ============================================================================
   NOTIFICATION STYLES (injected dynamically)
   ============================================================================ */

// Add notification styles
const notificationStyles = document.createElement('style');
notificationStyles.textContent = `
    .accessibility-notification {
        position: fixed;
        bottom: 30px;
        left: 50%;
        transform: translateX(-50%) translateY(100px);
        background: #222;
        color: #fff;
        padding: 12px 24px;
        border-radius: 6px;
        border-left: 3px solid #e50914;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.5);
        font-size: 14px;
        font-weight: 500;
        z-index: 10002;
        opacity: 0;
        transition: all 0.3s ease;
        pointer-events: none;
    }
    
    .accessibility-notification.show {
        opacity: 1;
        transform: translateX(-50%) translateY(0);
    }
`;
document.head.appendChild(notificationStyles);
