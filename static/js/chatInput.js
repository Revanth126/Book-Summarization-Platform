/**
 * Chat Input JavaScript Module
 * Task 6.3 - Input bar behavior for ChatGPT/Netflix UI Cleanup
 * 
 * Provides chat input functionality:
 * - Auto-resize textarea on input up to 200px max height (Requirement 3.2)
 * - Enable/disable send button based on content and files (Requirements 3.5, 3.6)
 * - Handle Enter to submit and Shift+Enter for newline (Requirements 3.7, 3.8)
 * 
 * Requirements: 3.2, 3.5, 3.6, 3.7, 3.8
 */

(function() {
    'use strict';
    
    // Chat input state management
    const chatInputState = {
        text: '',
        files: [],
        isSubmitting: false,
        initialized: false
    };
    
    // DOM element references
    let elements = {};
    
    /**
     * Initialize chat input functionality
     * Called when DOM is ready
     */
    function initChatInput() {
        if (chatInputState.initialized) {
            return;
        }
        
        // Cache DOM elements
        cacheElements();
        
        // Set up event listeners
        setupEventListeners();
        
        // Initialize textarea
        initializeTextarea();
        
        chatInputState.initialized = true;
        console.log('Chat input initialized');
    }
    
    /**
     * Cache DOM element references
     */
    function cacheElements() {
        elements = {
            chatInput: document.getElementById('chat-input'),
            sendBtn: document.getElementById('send-btn'),
            attachFileBtn: document.getElementById('attach-file-btn'),
            fileInput: document.getElementById('attach-file-input'),
            fileChipsContainer: document.getElementById('file-chips-container'),
            inputBar: document.getElementById('input-bar')
        };
    }
    
    /**
     * Set up event listeners
     */
    function setupEventListeners() {
        // Textarea input event
        if (elements.chatInput) {
            elements.chatInput.addEventListener('input', handleTextInput);
            elements.chatInput.addEventListener('keydown', handleKeyDown);
        }
        
        // Attach file button
        if (elements.attachFileBtn) {
            elements.attachFileBtn.addEventListener('click', () => {
                if (elements.fileInput) {
                    elements.fileInput.click();
                }
            });
        }
        
        // File input change
        if (elements.fileInput) {
            elements.fileInput.addEventListener('change', handleFileSelection);
        }
        
        // Send button
        if (elements.sendBtn) {
            elements.sendBtn.addEventListener('click', handleSubmit);
        }
    }
    
    /**
     * Initialize textarea with proper settings
     */
    function initializeTextarea() {
        if (elements.chatInput) {
            // Set initial height
            elements.chatInput.style.height = 'auto';
            elements.chatInput.style.overflowY = 'hidden';
            
            // Update submit button state
            updateSubmitButton();
        }
    }
    
    /**
     * Handle text input event
     * Implements auto-resize
     * Requirement: 3.2
     */
    function handleTextInput(event) {
        const textarea = event.target;
        
        // Update state
        chatInputState.text = textarea.value;
        
        // Auto-resize textarea
        autoResizeTextarea(textarea);
        
        // Update submit button state
        updateSubmitButton();
    }
    
    /**
     * Auto-resize textarea based on content
     * Maintains min 40px with max-height of 200px
     * Requirement: 3.2
     * 
     * @param {HTMLTextAreaElement} textarea - The textarea element
     */
    function autoResizeTextarea(textarea) {
        if (!textarea) return;
        
        // Reset height to auto to get the correct scrollHeight
        textarea.style.height = 'auto';
        
        // Calculate new height based on content
        const scrollHeight = textarea.scrollHeight;
        const minHeight = 40; // Minimum height in pixels
        const maxHeight = 200; // Max 200px as per Requirement 3.2
        
        // Set new height within bounds
        let newHeight = Math.max(minHeight, scrollHeight);
        newHeight = Math.min(maxHeight, newHeight);
        
        textarea.style.height = newHeight + 'px';
        
        // Enable scrolling if content exceeds max height
        if (scrollHeight > maxHeight) {
            textarea.style.overflowY = 'auto';
        } else {
            textarea.style.overflowY = 'hidden';
        }
    }
    
    /**
     * Update submit button enabled/disabled state
     * Button is enabled when there's text content OR files attached
     * Requirements: 3.5, 3.6
     */
    function updateSubmitButton() {
        if (!elements.sendBtn) return;
        
        const hasContent = chatInputState.text.trim().length > 0;
        const hasFiles = chatInputState.files.length > 0;
        
        // Enable button if there's text or files (Requirement 3.5, 3.6)
        const shouldEnable = hasContent || hasFiles;
        
        elements.sendBtn.disabled = !shouldEnable;
        
        // Update aria-label for accessibility
        if (shouldEnable) {
            elements.sendBtn.setAttribute('aria-label', 'Send message');
        } else {
            elements.sendBtn.setAttribute('aria-label', 'Send message (disabled - add text or files)');
        }
    }
    
    /**
     * Handle keyboard shortcuts
     * Enter to submit, Shift+Enter for newline
     * Requirements: 3.7, 3.8
     * 
     * @param {KeyboardEvent} event - The keyboard event
     */
    function handleKeyDown(event) {
        // Enter without Shift to submit (Requirement 3.7)
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            if (!elements.sendBtn.disabled) {
                handleSubmit();
            }
        }
        // Shift+Enter inserts newline (Requirement 3.8)
        // This is the default behavior, so we don't need to do anything
    }
    
    /**
     * Handle file selection event
     * 
     * @param {Event} event - The file input change event
     */
    function handleFileSelection(event) {
        const files = Array.from(event.target.files);
        
        if (files.length === 0) {
            return;
        }
        
        // Add files to state
        chatInputState.files = [...chatInputState.files, ...files];
        
        // Dispatch event for fileChips.js to handle rendering
        const filesAddedEvent = new CustomEvent('unifiedInputFilesAdded', {
            detail: { files: files }
        });
        document.dispatchEvent(filesAddedEvent);
        
        // Update submit button state
        updateSubmitButton();
        
        // Clear file input for next selection
        if (elements.fileInput) {
            elements.fileInput.value = '';
        }
    }
    
    /**
     * Display file chips in the container
     * NOTE: This function is deprecated. File chip rendering is now handled by fileChips.js
     * which listens for unifiedInputFilesAdded events.
     */
    function displayFileChips() {
        // Deprecated - fileChips.js handles rendering
        console.log('displayFileChips called - delegating to fileChips.js module');
    }
    
    /**
     * Create a file chip element
     * NOTE: This function is deprecated. File chip creation is now handled by fileChips.js
     * 
     * @param {File} file - The file object
     * @param {number} index - The file index
     * @returns {HTMLElement} The chip element
     */
    function createFileChip(file, index) {
        // Deprecated - fileChips.js handles chip creation
        console.log('createFileChip called - delegating to fileChips.js module');
        return document.createElement('div');
    }
    
    /**
     * Remove a file from the list
     * 
     * @param {number} index - The file index to remove
     */
    function removeFile(index) {
        chatInputState.files.splice(index, 1);
        
        // Dispatch event for fileChips.js to handle removal
        const fileRemovedEvent = new CustomEvent('unifiedInputFileRemoved', {
            detail: { index: index }
        });
        document.dispatchEvent(fileRemovedEvent);
        
        updateSubmitButton();
    }
    
    /**
     * Handle submit button click
     */
    function handleSubmit() {
        // Prevent double submission
        if (chatInputState.isSubmitting) {
            return;
        }
        
        // Check if there's content to submit
        const hasContent = chatInputState.text.trim().length > 0;
        const hasFiles = chatInputState.files.length > 0;
        
        if (!hasContent && !hasFiles) {
            return;
        }
        
        // Set submitting state
        chatInputState.isSubmitting = true;
        elements.sendBtn.disabled = true;
        
        // Prepare submission data
        const submissionData = {
            text: chatInputState.text.trim(),
            files: chatInputState.files,
            timestamp: new Date().toISOString()
        };
        
        // Trigger submission event
        const event = new CustomEvent('chatInputSubmit', {
            detail: submissionData
        });
        document.dispatchEvent(event);
        
        console.log('Chat input submitted:', submissionData);
        
        // Clear input after submission
        clearInput();
    }
    
    /**
     * Clear input after successful submission
     */
    function clearInput() {
        // Clear text
        if (elements.chatInput) {
            elements.chatInput.value = '';
            chatInputState.text = '';
            
            // Reset textarea height
            elements.chatInput.style.height = 'auto';
            autoResizeTextarea(elements.chatInput);
        }
        
        // Clear files
        chatInputState.files = [];
        
        // Dispatch event for fileChips.js to clear chips
        const inputClearedEvent = new CustomEvent('unifiedInputCleared');
        document.dispatchEvent(inputClearedEvent);
        
        // Reset submitting state
        chatInputState.isSubmitting = false;
        
        // Update submit button
        updateSubmitButton();
        
        // Focus back on textarea
        if (elements.chatInput) {
            elements.chatInput.focus();
        }
    }
    
    /**
     * Get current chat input state
     * 
     * @returns {Object} Current chat input state
     */
    function getState() {
        return { ...chatInputState };
    }
    
    /**
     * Set text content programmatically
     * 
     * @param {string} text - Text to set
     */
    function setText(text) {
        if (elements.chatInput) {
            elements.chatInput.value = text;
            chatInputState.text = text;
            
            // Trigger input event to update UI
            const event = new Event('input', { bubbles: true });
            elements.chatInput.dispatchEvent(event);
        }
    }
    
    /**
     * Focus on the chat input
     */
    function focus() {
        if (elements.chatInput) {
            elements.chatInput.focus();
        }
    }
    
    /**
     * Enable/disable chat input
     * 
     * @param {boolean} enabled - Whether to enable the input
     */
    function setEnabled(enabled) {
        if (elements.chatInput) {
            elements.chatInput.disabled = !enabled;
        }
        if (elements.attachFileBtn) {
            elements.attachFileBtn.disabled = !enabled;
        }
        if (elements.sendBtn && enabled) {
            updateSubmitButton();
        } else if (elements.sendBtn) {
            elements.sendBtn.disabled = true;
        }
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initChatInput);
    } else {
        initChatInput();
    }
    
    // Export public API
    window.ChatInput = {
        init: initChatInput,
        clearInput: clearInput,
        getState: getState,
        setText: setText,
        focus: focus,
        setEnabled: setEnabled,
        removeFile: removeFile
    };
    
})();
