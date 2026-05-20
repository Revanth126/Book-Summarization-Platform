/**
 * Keyboard Shortcuts Module - US-016
 * Implements global keyboard shortcuts for common actions
 * 
 * Shortcuts:
 * - Ctrl+S: Save/Add book
 * - Ctrl+Enter: Generate Summary
 * - Ctrl+K: Focus search (when available)
 * - Esc: Close modals
 * - ?: Show keyboard shortcuts help
 */

(function() {
    'use strict';

    // Track if help modal is open
    let helpModalOpen = false;

    /**
     * Initialize keyboard shortcuts
     */
    function initKeyboardShortcuts() {
        document.addEventListener('keydown', handleKeyboardShortcut);
        createHelpModal();
    }

    /**
     * Handle keyboard shortcut events
     */
    function handleKeyboardShortcut(event) {
        // Check for modals open
        const modalOpen = document.querySelector('.modal:not(.hidden)') !== null;

        // Ctrl+S: Save/Add book
        if (event.ctrlKey && event.key === 's') {
            event.preventDefault();
            handleSaveShortcut();
            return;
        }

        // Ctrl+Enter: Generate Summary
        if (event.ctrlKey && event.key === 'Enter') {
            event.preventDefault();
            handleSummarizeShortcut();
            return;
        }

        // Ctrl+K: Focus search
        if (event.ctrlKey && event.key === 'k') {
            event.preventDefault();
            handleSearchShortcut();
            return;
        }

        // Esc: Close modals
        if (event.key === 'Escape') {
            handleEscapeShortcut();
            return;
        }

        // ?: Show help modal
        if (event.key === '?' && !event.ctrlKey && !event.altKey && !event.metaKey) {
            // Only trigger if not typing in an input field
            const activeElement = document.activeElement;
            if (activeElement.tagName !== 'INPUT' && 
                activeElement.tagName !== 'TEXTAREA' && 
                !activeElement.isContentEditable) {
                event.preventDefault();
                toggleHelpModal();
            }
            return;
        }
    }

    /**
     * Handle Ctrl+S: Save/Add book
     */
    function handleSaveShortcut() {
        // Check if we're on a page with the add book functionality
        const addBookButton = document.querySelector('button[onclick*="addBook"]');
        const newBookInput = document.getElementById('newBookTitle');
        
        if (addBookButton && newBookInput) {
            // If input has text, add the book
            if (newBookInput.value.trim()) {
                if (typeof addBook === 'function') {
                    addBook();
                    showShortcutFeedback('Book saved!');
                }
            } else {
                // Focus the input to prompt user to enter a title
                newBookInput.focus();
                showShortcutFeedback('Enter a book title to save');
            }
        } else {
            showShortcutFeedback('Save shortcut not available on this page');
        }
    }

    /**
     * Handle Ctrl+Enter: Generate Summary
     */
    function handleSummarizeShortcut() {
        // Check if we're on a page with the summarize functionality
        const summarizeButton = document.querySelector('button[onclick*="summarize"]');
        const textInput = document.getElementById('textInput');
        
        if (summarizeButton && textInput) {
            // Check if there's text to summarize
            if (textInput.value.trim()) {
                if (typeof summarize === 'function') {
                    summarize();
                    showShortcutFeedback('Generating summary...');
                }
            } else {
                // Focus the text input
                textInput.focus();
                showShortcutFeedback('Enter text to summarize');
            }
        } else {
            showShortcutFeedback('Summarize shortcut not available on this page');
        }
    }

    /**
     * Handle Ctrl+K: Focus search
     */
    function handleSearchShortcut() {
        // Look for search input in header or page
        const searchInput = document.querySelector('input[type="search"], input[placeholder*="search" i], input[placeholder*="Search" i], #searchInput');
        
        if (searchInput) {
            searchInput.focus();
            searchInput.select();
            showShortcutFeedback('Search focused');
        } else {
            showShortcutFeedback('Search not available on this page');
        }
    }

    /**
     * Handle Esc: Close modals
     */
    function handleEscapeShortcut() {
        // Close help modal if open
        if (helpModalOpen) {
            closeHelpModal();
            return;
        }

        // Look for any open modals
        const openModals = document.querySelectorAll('.modal:not(.hidden)');
        
        if (openModals.length > 0) {
            // Close the last (topmost) modal
            const lastModal = openModals[openModals.length - 1];
            lastModal.classList.add('hidden');
            showShortcutFeedback('Modal closed');
        }
    }

    /**
     * Show visual feedback for shortcut activation
     */
    function showShortcutFeedback(message) {
        // Remove existing feedback
        const existingFeedback = document.getElementById('shortcutFeedback');
        if (existingFeedback) {
            existingFeedback.remove();
        }

        // Create feedback element
        const feedback = document.createElement('div');
        feedback.id = 'shortcutFeedback';
        feedback.className = 'shortcut-feedback';
        feedback.textContent = message;
        document.body.appendChild(feedback);

        // Trigger animation
        setTimeout(() => feedback.classList.add('show'), 10);

        // Remove after 2 seconds
        setTimeout(() => {
            feedback.classList.remove('show');
            setTimeout(() => feedback.remove(), 300);
        }, 2000);
    }

    /**
     * Create keyboard shortcuts help modal
     */
    function createHelpModal() {
        const modal = document.createElement('div');
        modal.id = 'keyboardShortcutsModal';
        modal.className = 'modal keyboard-shortcuts-modal hidden';
        modal.innerHTML = `
            <div class="modal-overlay" onclick="closeKeyboardShortcutsModal()"></div>
            <div class="modal-content keyboard-shortcuts-content">
                <div class="modal-header">
                    <h2 class="modal-title">⌨️ Keyboard Shortcuts</h2>
                    <button class="modal-close" onclick="closeKeyboardShortcutsModal()" aria-label="Close">×</button>
                </div>
                <div class="modal-body">
                    <div class="shortcuts-grid">
                        <div class="shortcut-item">
                            <div class="shortcut-keys">
                                <kbd>Ctrl</kbd> + <kbd>S</kbd>
                            </div>
                            <div class="shortcut-description">
                                <strong>Save Book</strong>
                                <p>Add a new book to your library</p>
                            </div>
                        </div>
                        
                        <div class="shortcut-item">
                            <div class="shortcut-keys">
                                <kbd>Ctrl</kbd> + <kbd>Enter</kbd>
                            </div>
                            <div class="shortcut-description">
                                <strong>Generate Summary</strong>
                                <p>Create AI summary from text</p>
                            </div>
                        </div>
                        
                        <div class="shortcut-item">
                            <div class="shortcut-keys">
                                <kbd>Ctrl</kbd> + <kbd>K</kbd>
                            </div>
                            <div class="shortcut-description">
                                <strong>Search</strong>
                                <p>Focus search input</p>
                            </div>
                        </div>
                        
                        <div class="shortcut-item">
                            <div class="shortcut-keys">
                                <kbd>Esc</kbd>
                            </div>
                            <div class="shortcut-description">
                                <strong>Close Modal</strong>
                                <p>Close any open modal or dialog</p>
                            </div>
                        </div>
                        
                        <div class="shortcut-item">
                            <div class="shortcut-keys">
                                <kbd>?</kbd>
                            </div>
                            <div class="shortcut-description">
                                <strong>Show This Help</strong>
                                <p>Display keyboard shortcuts</p>
                            </div>
                        </div>
                    </div>
                    
                    <div class="shortcuts-note">
                        <p><strong>Note:</strong> Shortcuts work across all pages where the feature is available.</p>
                    </div>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
    }

    /**
     * Toggle help modal visibility
     */
    function toggleHelpModal() {
        const modal = document.getElementById('keyboardShortcutsModal');
        if (modal) {
            if (helpModalOpen) {
                closeHelpModal();
            } else {
                openHelpModal();
            }
        }
    }

    /**
     * Open help modal
     */
    function openHelpModal() {
        const modal = document.getElementById('keyboardShortcutsModal');
        if (modal) {
            modal.classList.remove('hidden');
            helpModalOpen = true;
        }
    }

    /**
     * Close help modal
     */
    function closeHelpModal() {
        const modal = document.getElementById('keyboardShortcutsModal');
        if (modal) {
            modal.classList.add('hidden');
            helpModalOpen = false;
        }
    }

    // Expose functions globally for onclick handlers
    window.closeKeyboardShortcutsModal = closeHelpModal;
    window.openKeyboardShortcutsModal = openHelpModal;

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initKeyboardShortcuts);
    } else {
        initKeyboardShortcuts();
    }
})();
