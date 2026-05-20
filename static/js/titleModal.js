/**
 * Title Modal JavaScript Module
 * Task 13.1 - Title prompt modal interactions
 * 
 * Provides title prompt modal functionality for the ChatGPT-style UI:
 * - Show/hide modal with proper animations
 * - Auto-focus on title input when modal opens
 * - Keyboard shortcuts (Enter to save, Escape to skip)
 * - Click outside modal to skip (close)
 * - Integration with chat input submission event
 * - Call book creation API with title or trigger auto-generation
 * - Display success/error feedback
 * - Clear chat input after successful creation
 * 
 * Requirements: 1.5, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7
 */

(function() {
    'use strict';
    
    // Title modal state management
    const titleModalState = {
        isVisible: false,
        pendingBookData: null,
        initialized: false
    };
    
    // DOM element references
    let elements = {};
    
    /**
     * Initialize title modal functionality
     * Called when DOM is ready
     */
    function initTitleModal() {
        if (titleModalState.initialized) {
            return;
        }
        
        // Cache DOM elements
        cacheElements();
        
        // Set up event listeners
        setupEventListeners();
        
        titleModalState.initialized = true;
    }
    
    /**
     * Cache DOM element references
     */
    function cacheElements() {
        elements = {
            modal: document.getElementById('titlePromptModal'),
            modalOverlay: document.querySelector('.title-prompt-modal .modal-overlay'),
            modalContent: document.querySelector('.title-prompt-modal .modal-content'),
            titleInput: document.getElementById('bookTitleInput'),
            skipBtn: document.getElementById('skipTitleBtn'),
            saveBtn: document.getElementById('saveTitleBtn'),
            errorEl: document.getElementById('titleModalError')
        };
    }
    
    /**
     * Set up event listeners
     * Requirement: 1.5, 8.2, 8.3
     */
    function setupEventListeners() {
        // Listen for chat input submit event
        document.addEventListener('chatInputSubmit', handleChatInputSubmit);
        
        // Skip button
        if (elements.skipBtn) {
            elements.skipBtn.addEventListener('click', handleSkip);
        }
        
        // Save button
        if (elements.saveBtn) {
            elements.saveBtn.addEventListener('click', handleSave);
        }
        
        // Click outside modal to skip
        if (elements.modalOverlay) {
            elements.modalOverlay.addEventListener('click', handleClickOutside);
        }
        
        // Keyboard shortcuts
        if (elements.titleInput) {
            elements.titleInput.addEventListener('keydown', handleKeyDown);
        }
    }
    
    /**
     * Handle chat input submit event
     * Show modal after content submission
     * Requirement: 8.2
     * 
     * @param {CustomEvent} event - Chat input submit event
     */
    function handleChatInputSubmit(event) {
        const submissionData = event.detail;
        
        // Store pending book data
        titleModalState.pendingBookData = {
            text: submissionData.text,
            file: submissionData.file,
            timestamp: submissionData.timestamp
        };
        
        // Show modal
        showTitleModal();
    }
    
    /**
     * Show title modal
     * Auto-focus title input when modal opens
     * Requirement: 1.5, 8.2, 8.3
     */
    function showTitleModal() {
        if (!elements.modal) return;
        
        // Show modal
        elements.modal.style.display = 'flex';
        titleModalState.isVisible = true;
        
        // Set ARIA attributes
        elements.modal.setAttribute('aria-hidden', 'false');
        
        // Clear previous input
        if (elements.titleInput) {
            elements.titleInput.value = '';
        }
        
        // Clear any previous error
        hideModalError();
        
        // Auto-focus title input
        setTimeout(() => {
            if (elements.titleInput) {
                elements.titleInput.focus();
            }
        }, 100);
        
        // Prevent body scroll
        document.body.style.overflow = 'hidden';
    }
    
    /**
     * Hide title modal
     * Requirement: 8.3
     */
    function hideTitleModal() {
        if (!elements.modal) return;
        
        // Hide modal
        elements.modal.style.display = 'none';
        titleModalState.isVisible = false;
        
        // Set ARIA attributes
        elements.modal.setAttribute('aria-hidden', 'true');
        
        // Restore body scroll
        document.body.style.overflow = '';
        
        // Clear pending data
        titleModalState.pendingBookData = null;
    }
    
    /**
     * Handle keyboard shortcuts
     * Enter key to save title, Escape key to skip
     * Requirement: 8.3
     * 
     * @param {KeyboardEvent} event - Keyboard event
     */
    function handleKeyDown(event) {
        if (event.key === 'Enter') {
            event.preventDefault();
            handleSave();
        } else if (event.key === 'Escape') {
            event.preventDefault();
            handleSkip();
        }
    }
    
    /**
     * Handle click outside modal to skip
     * Requirement: 8.3
     * 
     * @param {MouseEvent} event - Click event
     */
    function handleClickOutside(event) {
        // Only close if clicking directly on overlay (not on modal content)
        if (event.target === elements.modalOverlay) {
            handleSkip();
        }
    }
    
    /**
     * Handle skip button click
     * Create book with auto-generated title
     * Requirement: 8.3, 8.5
     */
    function handleSkip() {
        // Create book with empty title (will auto-generate)
        createBook('');
    }
    
    /**
     * Handle save button click
     * Create book with user-provided title
     * Requirement: 8.3, 8.4
     */
    function handleSave() {
        const title = elements.titleInput ? elements.titleInput.value.trim() : '';
        
        // Create book with provided title (or empty for auto-generation)
        createBook(title);
    }
    
    /**
     * Create book via API.addBook
     * Requirement: 8.4, 8.5, 8.6, 8.7
     * 
     * @param {string} title - Book title (empty for auto-generation)
     */
    async function createBook(title) {
        if (!titleModalState.pendingBookData) {
            showModalError('No pending book data found.');
            return;
        }
        
        // Disable buttons during submission
        setButtonsEnabled(false);
        hideModalError();
        
        try {
            const data = await window.API.addBook({ title: title || '' });
            
            // Success — data contains book_id
            const bookId = data.book_id;
            
            // Hide modal
            hideTitleModal();
            
            // Clear chat input
            if (window.ChatInput && typeof window.ChatInput.clearInput === 'function') {
                window.ChatInput.clearInput();
            }
            
            // Dispatch bookCreated event with book_id
            document.dispatchEvent(new CustomEvent('bookCreated', {
                detail: { bookId: bookId, book_id: bookId, title: title, isAutoGenerated: !title }
            }));
            
        } catch (error) {
            // API error — show inside modal, do NOT close
            const message = (error && error.error) ? error.error : 'Failed to create book. Please try again.';
            showModalError(message);
            setButtonsEnabled(true);
        }
    }
    
    /**
     * Show error message inside the modal
     * 
     * @param {string} message - Error message
     */
    function showModalError(message) {
        if (elements.errorEl) {
            elements.errorEl.textContent = message;
            elements.errorEl.style.display = 'block';
        }
    }
    
    /**
     * Hide the inline modal error
     */
    function hideModalError() {
        if (elements.errorEl) {
            elements.errorEl.textContent = '';
            elements.errorEl.style.display = 'none';
        }
    }
    
    /**
     * Enable/disable modal buttons
     * 
     * @param {boolean} enabled - Whether buttons should be enabled
     */
    function setButtonsEnabled(enabled) {
        if (elements.skipBtn) {
            elements.skipBtn.disabled = !enabled;
        }
        if (elements.saveBtn) {
            elements.saveBtn.disabled = !enabled;
        }
        if (elements.titleInput) {
            elements.titleInput.disabled = !enabled;
        }
    }
    
    /**
     * Get current modal state
     * 
     * @returns {Object} Current modal state
     */
    function getState() {
        return { ...titleModalState };
    }
    
    /**
     * Check if modal is visible
     * 
     * @returns {boolean} True if modal is visible
     */
    function isVisible() {
        return titleModalState.isVisible;
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initTitleModal);
    } else {
        initTitleModal();
    }
    
    // Export public API
    window.TitleModal = {
        init: initTitleModal,
        show: showTitleModal,
        hide: hideTitleModal,
        getState: getState,
        isVisible: isVisible
    };
    
})();
