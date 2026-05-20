/**
 * Unified Input JavaScript Module
 * Task 2.1 - Unified input with state management
 * Task 2.2 - Auto-resize textarea functionality
 * 
 * Provides unified input functionality for the simplified centered UI:
 * - State management for text, files, and UI state
 * - Event listeners for input, drag-drop, and buttons
 * - Auto-resize textarea based on content
 * - DOM element caching for performance
 * - Clean API for other modules to interact with
 * 
 * Requirements: 1.1, 1.2, 1.3, 1.4, 6.1
 */

(function() {
    'use strict';
    
    // Unified input state management
    const unifiedInputState = {
        text: '',
        files: [],
        isSubmitting: false,
        isDragging: false,
        initialized: false
    };
    
    // File validation constants
    // Requirement: 1.2, 2.1
    const FILE_VALIDATION = {
        maxSize: 10 * 1024 * 1024, // 10MB in bytes
        allowedTypes: ['.txt', '.pdf', '.docx', '.rtf'],
        allowedMimeTypes: [
            'text/plain',
            'application/pdf',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/msword',
            'application/rtf',
            'text/rtf'
        ]
    };
    
    // DOM element references
    let elements = {};
    
    /**
     * Initialize unified input functionality
     * Called when DOM is ready
     */
    function initUnifiedInput() {
        if (unifiedInputState.initialized) {
            return;
        }
        
        // Cache DOM elements
        cacheElements();
        
        // Verify required elements exist
        if (!verifyElements()) {
            console.warn('UnifiedInput: Required DOM elements not found. Initialization skipped.');
            return;
        }
        
        // Set up event listeners
        setupEventListeners();
        
        // Initialize textarea
        initializeTextarea();
        
        unifiedInputState.initialized = true;
        console.log('UnifiedInput: Initialized successfully');
    }
    
    /**
     * Cache DOM element references
     * Requirement: 1.1, 1.2, 1.3
     */
    function cacheElements() {
        elements = {
            // Support both the simplified-centered-ui IDs and the actual dashboard IDs
            container: document.getElementById('unifiedInputContainer') || document.getElementById('input-bar'),
            textarea: document.getElementById('unifiedTextInput') || document.getElementById('chat-input'),
            sendBtn: document.getElementById('unifiedSendBtn') || document.getElementById('send-btn'),
            filePickerBtn: document.getElementById('unifiedFilePickerBtn') || document.getElementById('attach-file-btn'),
            fileInput: document.getElementById('unifiedFileInput') || document.getElementById('attach-file-input'),
            fileChipsContainer: document.getElementById('fileChipsContainer') || document.getElementById('file-chips-container')
        };
    }
    
    /**
     * Verify that required DOM elements exist
     * 
     * @returns {boolean} True if all required elements exist
     */
    function verifyElements() {
        const required = ['container', 'textarea', 'sendBtn', 'filePickerBtn', 'fileInput', 'fileChipsContainer'];
        
        for (const key of required) {
            if (!elements[key]) {
                console.error(`UnifiedInput: Required element '${key}' not found`);
                return false;
            }
        }
        
        return true;
    }
    
    /**
     * Set up event listeners
     * Requirement: 1.1, 1.2, 1.3, 8.1
     */
    function setupEventListeners() {
        // Textarea input event - Requirement 1.1
        if (elements.textarea) {
            elements.textarea.addEventListener('input', handleTextInput);
            elements.textarea.addEventListener('keydown', handleKeyDown);
        }
        
        // File picker button click - Requirement 1.3
        if (elements.filePickerBtn) {
            elements.filePickerBtn.addEventListener('click', handleFilePickerClick);
            elements.filePickerBtn.addEventListener('keydown', handleFilePickerKeyDown);
        }
        
        // File input change - Requirement 1.3
        if (elements.fileInput) {
            elements.fileInput.addEventListener('change', handleFileSelection);
        }
        
        // Send button click
        if (elements.sendBtn) {
            elements.sendBtn.addEventListener('click', handleSend);
            elements.sendBtn.addEventListener('keydown', handleSendKeyDown);
        }
        
        // Drag and drop events - Requirement 1.2
        if (elements.container) {
            elements.container.addEventListener('dragover', handleDragOver);
            elements.container.addEventListener('dragleave', handleDragLeave);
            elements.container.addEventListener('drop', handleDrop);
        }
    }
    
    /**
     * Initialize textarea with proper settings
     */
    function initializeTextarea() {
        if (elements.textarea) {
            // Set initial height
            elements.textarea.style.height = 'auto';
            elements.textarea.style.overflowY = 'hidden';
            
            // Update send button state
            updateSendButton();
        }
    }
    
    /**
     * Auto-resize textarea based on content
     * Requirement: 1.4, 6.1
     * 
     * Maintains minimum 1 row and maximum reasonable height.
     * Uses requestAnimationFrame for smooth performance.
     * 
     * @param {HTMLTextAreaElement} textarea - The textarea element to resize
     */
    function autoResizeTextarea(textarea) {
        if (!textarea) return;
        
        // Use requestAnimationFrame for smooth performance - Requirement 6.1
        requestAnimationFrame(() => {
            // Define height constraints
            const minHeight = 40; // Minimum height for 1 row (approximately)
            const maxHeight = 200; // Maximum height before scrolling (approximately 8-10 rows)
            
            // Reset height to auto to get accurate scrollHeight
            textarea.style.height = 'auto';
            
            // Calculate new height based on content
            let newHeight = textarea.scrollHeight;
            
            // Apply minimum height constraint
            if (newHeight < minHeight) {
                newHeight = minHeight;
            }
            
            // Apply maximum height constraint and enable scrolling if needed
            if (newHeight > maxHeight) {
                newHeight = maxHeight;
                textarea.style.overflowY = 'auto';
            } else {
                textarea.style.overflowY = 'hidden';
            }
            
            // Set the calculated height
            textarea.style.height = newHeight + 'px';
        });
    }
    
    /**
     * Handle text input event
     * Requirement: 1.1, 1.4
     * 
     * @param {Event} event - The input event
     */
    function handleTextInput(event) {
        const textarea = event.target;
        
        // Update state
        unifiedInputState.text = textarea.value;
        
        // Auto-resize textarea - Requirement 1.4
        autoResizeTextarea(textarea);
        
        // Update send button state
        updateSendButton();
    }
    
    /**
     * Handle keyboard shortcuts
     * Requirement: 5.7, 5.8, 8.1
     * 
     * @param {KeyboardEvent} event - The keyboard event
     */
    function handleKeyDown(event) {
        // Enter without Shift to submit - Requirement 5.7
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            if (!elements.sendBtn.disabled) {
                handleSend();
            }
        }
        // Shift+Enter inserts newline (default behavior) - Requirement 5.8
        
        // Ctrl/Cmd + U to focus file picker - Requirement 8.1
        if ((event.ctrlKey || event.metaKey) && event.key === 'u') {
            event.preventDefault();
            if (elements.filePickerBtn) {
                elements.filePickerBtn.focus();
            }
        }
    }
    
    /**
     * Handle file picker button click
     * Requirement: 1.3, 8.1
     */
    function handleFilePickerClick() {
        if (elements.fileInput) {
            elements.fileInput.click();
        }
    }
    
    /**
     * Handle file picker button keyboard events
     * Requirement: 8.1
     * 
     * @param {KeyboardEvent} event - The keyboard event
     */
    function handleFilePickerKeyDown(event) {
        // Space or Enter to activate
        if (event.key === ' ' || event.key === 'Enter') {
            event.preventDefault();
            handleFilePickerClick();
        }
    }
    
    /**
     * Handle send button keyboard events
     * Requirement: 8.1
     * 
     * @param {KeyboardEvent} event - The keyboard event
     */
    function handleSendKeyDown(event) {
        // Space or Enter to activate
        if (event.key === ' ' || event.key === 'Enter') {
            event.preventDefault();
            if (!elements.sendBtn.disabled) {
                handleSend();
            }
        }
    }
    
    /**
     * Validate file type and size
     * Requirement: 1.2, 2.1
     * 
     * @param {File} file - The file to validate
     * @returns {Object} Validation result with valid flag and error message
     */
    function validateFile(file) {
        // Check file size
        if (file.size > FILE_VALIDATION.maxSize) {
            return {
                valid: false,
                error: `File size exceeds maximum allowed size of ${formatFileSize(FILE_VALIDATION.maxSize)}. Your file is ${formatFileSize(file.size)}.`
            };
        }
        
        // Check file type by extension
        const fileName = file.name.toLowerCase();
        const hasValidExtension = FILE_VALIDATION.allowedTypes.some(ext => 
            fileName.endsWith(ext)
        );
        
        // Check MIME type
        const hasValidMimeType = FILE_VALIDATION.allowedMimeTypes.includes(file.type);
        
        if (!hasValidExtension && !hasValidMimeType) {
            return {
                valid: false,
                error: `Invalid file type. Please upload one of the following: ${FILE_VALIDATION.allowedTypes.join(', ')}`
            };
        }
        
        return { valid: true };
    }
    
    /**
     * Format file size for display
     * Uses global formatFileSize if available, otherwise provides fallback
     * 
     * @param {number} bytes - File size in bytes
     * @returns {string} Formatted file size
     */
    function formatFileSize(bytes) {
        if (typeof window.formatFileSize === 'function') {
            return window.formatFileSize(bytes);
        }
        
        // Fallback implementation
        if (!bytes || bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
    
    /**
     * Show file validation error message
     * 
     * @param {string} message - Error message to display
     */
    function showFileError(message) {
        // Use global showToast if available
        if (typeof window.showToast === 'function') {
            window.showToast(message, 'error');
        } else {
            // Fallback to alert
            alert(message);
        }
    }
    
    /**
     * Handle file selection from file picker
     * Requirement: 1.3
     * 
     * @param {Event} event - The file input change event
     */
    function handleFileSelection(event) {
        const files = Array.from(event.target.files);
        
        if (files.length === 0) {
            return;
        }
        
        // Validate and filter files
        const validFiles = [];
        const errors = [];
        
        files.forEach(file => {
            const validation = validateFile(file);
            if (validation.valid) {
                validFiles.push(file);
            } else {
                errors.push(`${file.name}: ${validation.error}`);
            }
        });
        
        // Show errors if any
        if (errors.length > 0) {
            showFileError(errors.join('\n'));
        }
        
        // Add valid files to state
        if (validFiles.length > 0) {
            addFiles(validFiles);
        }
        
        // Clear file input to allow selecting the same file again
        if (elements.fileInput) {
            elements.fileInput.value = '';
        }
    }
    
    /**
     * Handle drag over event
     * Requirement: 1.2, 1.5
     * 
     * @param {DragEvent} event - The drag event
     */
    function handleDragOver(event) {
        event.preventDefault();
        event.stopPropagation();
        
        // Update drag state
        if (!unifiedInputState.isDragging) {
            unifiedInputState.isDragging = true;
            updateDragVisualFeedback(true);
        }
        
        // Set drop effect
        event.dataTransfer.dropEffect = 'copy';
    }
    
    /**
     * Handle drag leave event
     * Requirement: 1.5
     * 
     * @param {DragEvent} event - The drag event
     */
    function handleDragLeave(event) {
        event.preventDefault();
        event.stopPropagation();
        
        // Only update if actually leaving the container
        // Check if relatedTarget is outside the container
        const relatedTarget = event.relatedTarget;
        
        if (!relatedTarget || !elements.container.contains(relatedTarget)) {
            unifiedInputState.isDragging = false;
            updateDragVisualFeedback(false);
        }
    }
    
    /**
     * Handle drop event
     * Requirement: 1.2, 2.1
     * 
     * @param {DragEvent} event - The drop event
     */
    function handleDrop(event) {
        event.preventDefault();
        event.stopPropagation();
        
        // Update drag state
        unifiedInputState.isDragging = false;
        updateDragVisualFeedback(false);
        
        // Get dropped files
        const files = Array.from(event.dataTransfer.files);
        
        if (files.length === 0) {
            return;
        }
        
        // Validate and filter files
        const validFiles = [];
        const errors = [];
        
        files.forEach(file => {
            const validation = validateFile(file);
            if (validation.valid) {
                validFiles.push(file);
            } else {
                errors.push(`${file.name}: ${validation.error}`);
            }
        });
        
        // Show errors if any
        if (errors.length > 0) {
            showFileError(errors.join('\n'));
        }
        
        // Add valid files to state
        if (validFiles.length > 0) {
            addFiles(validFiles);
        }
    }
    
    /**
     * Update visual feedback for drag state
     * Requirement: 1.5
     * 
     * @param {boolean} isDragging - Whether files are being dragged
     */
    function updateDragVisualFeedback(isDragging) {
        if (!elements.container) return;
        
        if (isDragging) {
            elements.container.classList.add('dragging');
        } else {
            elements.container.classList.remove('dragging');
        }
    }
    
    /**
     * Add files to state
     * 
     * @param {File[]} files - Array of files to add
     */
    function addFiles(files) {
        // Add files to state
        files.forEach(file => {
            unifiedInputState.files.push(file);
        });
        
        // Update send button state
        updateSendButton();
        
        // Trigger event for other modules to handle file preview
        const event = new CustomEvent('unifiedInputFilesAdded', {
            detail: { files: files }
        });
        document.dispatchEvent(event);
    }
    
    /**
     * Remove file from state
     * 
     * @param {number} index - Index of file to remove
     */
    function removeFile(index) {
        if (index >= 0 && index < unifiedInputState.files.length) {
            const removedFile = unifiedInputState.files.splice(index, 1)[0];
            
            // Update send button state
            updateSendButton();
            
            // Trigger event for other modules
            const event = new CustomEvent('unifiedInputFileRemoved', {
                detail: { file: removedFile, index: index }
            });
            document.dispatchEvent(event);
        }
    }
    
    /**
     * Update send button enabled/disabled state
     * Button is enabled when there's text content OR files attached
     * Requirement: 5.4, 5.5
     */
    function updateSendButton() {
        if (!elements.sendBtn) return;
        
        const hasContent = unifiedInputState.text.trim().length > 0;
        const hasFiles = unifiedInputState.files.length > 0;
        
        // Enable button if there's text or files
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
     * Handle send button click
     * Requirement: 5.6
     */
    function handleSend() {
        // Prevent double submission
        if (unifiedInputState.isSubmitting) {
            return;
        }
        
        // Check if there's content to submit
        const hasContent = unifiedInputState.text.trim().length > 0;
        const hasFiles = unifiedInputState.files.length > 0;
        
        if (!hasContent && !hasFiles) {
            return;
        }
        
        // Set submitting state
        unifiedInputState.isSubmitting = true;
        elements.sendBtn.disabled = true;
        
        // Prepare submission data
        const submissionData = {
            text: unifiedInputState.text.trim(),
            files: [...unifiedInputState.files],
            timestamp: new Date().toISOString()
        };
        
        // Trigger submission event
        const event = new CustomEvent('unifiedInputSubmit', {
            detail: submissionData
        });
        document.dispatchEvent(event);
        
        // Note: clearInput() will be called after successful submission
        // by the submission flow handler
    }
    
    /**
     * Clear input after successful submission
     * Requirement: 5.6
     */
    function clearInput() {
        // Clear text
        if (elements.textarea) {
            elements.textarea.value = '';
            unifiedInputState.text = '';
            
            // Reset textarea height to minimum - Requirement 1.4
            elements.textarea.style.height = 'auto';
            autoResizeTextarea(elements.textarea);
        }
        
        // Clear files
        unifiedInputState.files = [];
        
        // Clear file input
        if (elements.fileInput) {
            elements.fileInput.value = '';
        }
        
        // Reset submitting state
        unifiedInputState.isSubmitting = false;
        
        // Update send button
        updateSendButton();
        
        // Trigger event for other modules to clear file previews
        const event = new CustomEvent('unifiedInputCleared');
        document.dispatchEvent(event);
        
        // Focus back on textarea
        if (elements.textarea) {
            elements.textarea.focus();
        }
    }
    
    /**
     * Get current unified input state
     * 
     * @returns {Object} Current unified input state
     */
    function getState() {
        return {
            text: unifiedInputState.text,
            files: [...unifiedInputState.files],
            isSubmitting: unifiedInputState.isSubmitting,
            isDragging: unifiedInputState.isDragging
        };
    }
    
    /**
     * Set text content programmatically
     * 
     * @param {string} text - Text to set
     */
    function setText(text) {
        if (elements.textarea) {
            elements.textarea.value = text;
            unifiedInputState.text = text;
            
            // Auto-resize textarea - Requirement 1.4
            autoResizeTextarea(elements.textarea);
            
            // Trigger input event to update UI
            const event = new Event('input', { bubbles: true });
            elements.textarea.dispatchEvent(event);
        }
    }
    
    /**
     * Focus on the unified input
     */
    function focus() {
        if (elements.textarea) {
            elements.textarea.focus();
        }
    }
    
    /**
     * Enable/disable unified input
     * 
     * @param {boolean} enabled - Whether to enable the input
     */
    function setEnabled(enabled) {
        if (elements.textarea) {
            elements.textarea.disabled = !enabled;
        }
        if (elements.filePickerBtn) {
            elements.filePickerBtn.disabled = !enabled;
        }
        if (elements.sendBtn && enabled) {
            updateSendButton();
        } else if (elements.sendBtn) {
            elements.sendBtn.disabled = true;
        }
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initUnifiedInput);
    } else {
        initUnifiedInput();
    }
    
    // Export public API
    window.UnifiedInput = {
        init: initUnifiedInput,
        clearInput: clearInput,
        getState: getState,
        setState: setText,
        setText: setText,
        focus: focus,
        setEnabled: setEnabled,
        removeFile: removeFile
    };
    
})();
