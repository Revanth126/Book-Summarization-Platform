/**
 * File Chips JavaScript Module
 * Task 2.5 - File chip preview and removal
 * 
 * Provides file chip preview functionality for the unified input:
 * - Listens to unifiedInputFilesAdded custom event
 * - Creates File_Chip HTML elements dynamically
 * - Displays thumbnail for image files (jpg, jpeg, png, gif)
 * - Displays file type icon for non-image files (pdf, txt, docx, rtf)
 * - Shows filename and file size
 * - Adds remove button with click handler
 * - Calls UnifiedInput.removeFile(index) when remove button is clicked
 * - Listens to unifiedInputCleared event to clear all chips
 * 
 * Requirements: 2.3, 2.4, 2.5, 2.6, 2.7, 2.8
 */

(function() {
    'use strict';
    
    // File type detection
    const IMAGE_TYPES = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif'];
    const FILE_TYPE_ICONS = {
        'application/pdf': '📄',
        'text/plain': '📝',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document': '📘',
        'application/msword': '📘',
        'application/rtf': '📘',
        'text/rtf': '📘'
    };
    
    // DOM element references
    let elements = {};
    
    // Track file chips by index
    let fileChips = [];
    
    /**
     * Initialize file chips functionality
     * Called when DOM is ready
     */
    function initFileChips() {
        // Cache DOM elements
        cacheElements();
        
        // Verify required elements exist
        if (!verifyElements()) {
            console.warn('FileChips: Required DOM elements not found. Initialization skipped.');
            return;
        }
        
        // Set up event listeners
        setupEventListeners();
        
        console.log('FileChips: Initialized successfully');
    }
    
    /**
     * Cache DOM element references
     */
    function cacheElements() {
        elements = {
            fileChipsContainer: document.getElementById('file-chips-container')
        };
    }
    
    /**
     * Verify that required DOM elements exist
     * 
     * @returns {boolean} True if all required elements exist
     */
    function verifyElements() {
        if (!elements.fileChipsContainer) {
            console.error('FileChips: Required element fileChipsContainer not found');
            return false;
        }
        
        return true;
    }
    
    /**
     * Set up event listeners
     * Requirement: 2.3, 2.6, 10.3, 10.4, 10.5
     */
    function setupEventListeners() {
        // Listen for files added event
        document.addEventListener('unifiedInputFilesAdded', handleFilesAdded);
        
        // Listen for file removed event
        document.addEventListener('unifiedInputFileRemoved', handleFileRemoved);
        
        // Listen for input cleared event
        document.addEventListener('unifiedInputCleared', handleInputCleared);
        
        // Listen for upload events - Requirement 10.3, 10.4, 10.5
        document.addEventListener('uploadStarted', handleUploadStarted);
        document.addEventListener('uploadProgress', handleUploadProgress);
        document.addEventListener('uploadCompleted', handleUploadCompleted);
        document.addEventListener('uploadFailed', handleUploadFailed);
        document.addEventListener('uploadRetry', handleUploadRetry);
    }
    
    /**
     * Handle files added event
     * Requirement: 2.3
     * 
     * @param {CustomEvent} event - The custom event with files detail
     */
    function handleFilesAdded(event) {
        const files = event.detail.files;
        
        if (!files || files.length === 0) {
            return;
        }
        
        // Get current state to determine starting index
        // Prefer UnifiedInput (primary module for this integration), fallback to ChatInput
        let state;
        if (window.UnifiedInput && typeof window.UnifiedInput.getState === 'function') {
            state = window.UnifiedInput.getState();
        } else if (window.ChatInput && typeof window.ChatInput.getState === 'function') {
            state = window.ChatInput.getState();
        } else {
            console.error('FileChips: No input module found');
            return;
        }
        
        const startIndex = state.files.length - files.length;
        
        // Create chip for each file
        files.forEach((file, offset) => {
            const index = startIndex + offset;
            createFileChip(file, index);
        });
    }
    
    /**
     * Handle file removed event
     * Requirement: 2.6
     * 
     * @param {CustomEvent} event - The custom event with file and index detail
     */
    function handleFileRemoved(event) {
        const index = event.detail.index;
        
        // Remove chip from DOM
        if (fileChips[index]) {
            fileChips[index].remove();
            fileChips[index] = null;
        }
        
        // Rebuild chips to update indices
        rebuildFileChips();
    }
    
    /**
     * Handle input cleared event
     */
    function handleInputCleared() {
        clearAllChips();
    }
    
    /**
     * Create a file chip element
     * Requirement: 2.3, 2.4, 2.5, 2.7, 2.8, 10.3, 10.4, 10.5
     * 
     * @param {File} file - The file to create a chip for
     * @param {number} index - The index of the file in the state
     */
    function createFileChip(file, index) {
        // Create chip container
        const chip = document.createElement('div');
        chip.className = 'file-chip';
        chip.setAttribute('data-file-index', index);
        chip.setAttribute('role', 'group');
        chip.setAttribute('aria-label', `File: ${file.name}`);
        
        // Create preview container (thumbnail or icon)
        const preview = document.createElement('div');
        preview.className = 'file-chip-preview';
        
        // Check if file is an image - Requirement 2.7, 2.8
        if (isImageFile(file)) {
            createImageThumbnail(file, preview);
        } else {
            createFileIcon(file, preview);
        }
        
        // Create info container
        const info = document.createElement('div');
        info.className = 'file-chip-info';
        
        // Create filename element - Requirement 2.4
        const filename = document.createElement('div');
        filename.className = 'file-chip-filename';
        filename.textContent = file.name;
        filename.title = file.name; // Tooltip for long names
        
        // Create file size element - Requirement 2.4
        const filesize = document.createElement('div');
        filesize.className = 'file-chip-size';
        filesize.textContent = formatFileSize(file.size);
        
        info.appendChild(filename);
        info.appendChild(filesize);
        
        // Create status container - Requirement 10.3, 10.4, 10.5
        const statusContainer = document.createElement('div');
        statusContainer.className = 'file-chip-status';
        statusContainer.setAttribute('aria-live', 'polite');
        
        // Create progress bar - Requirement 10.3
        const progressBar = document.createElement('div');
        progressBar.className = 'file-chip-progress';
        progressBar.style.display = 'none';
        
        const progressFill = document.createElement('div');
        progressFill.className = 'file-chip-progress-fill';
        progressFill.style.width = '0%';
        
        progressBar.appendChild(progressFill);
        statusContainer.appendChild(progressBar);
        
        // Create status message - Requirement 10.4, 10.5
        const statusMessage = document.createElement('div');
        statusMessage.className = 'file-chip-status-message';
        statusMessage.style.display = 'none';
        
        statusContainer.appendChild(statusMessage);
        
        // Create retry button - Requirement 10.4
        const retryBtn = document.createElement('button');
        retryBtn.className = 'file-chip-retry';
        retryBtn.setAttribute('type', 'button');
        retryBtn.setAttribute('aria-label', `Retry upload for ${file.name}`);
        retryBtn.textContent = 'Retry';
        retryBtn.style.display = 'none';
        
        // Add retry click handler
        retryBtn.addEventListener('click', () => handleRetryClick(file, index));
        
        statusContainer.appendChild(retryBtn);
        
        // Create remove button - Requirement 2.5, 8.7
        const removeBtn = document.createElement('button');
        removeBtn.className = 'file-chip-remove';
        removeBtn.setAttribute('type', 'button');
        removeBtn.setAttribute('aria-label', `Remove ${file.name}`);
        removeBtn.innerHTML = '&times;';
        
        // Add click handler - Requirement 2.6
        removeBtn.addEventListener('click', () => handleRemoveClick(index));
        
        // Add keyboard handler - Requirement 8.7
        removeBtn.addEventListener('keydown', (event) => handleRemoveKeyDown(event, index));
        
        // Assemble chip
        chip.appendChild(preview);
        chip.appendChild(info);
        chip.appendChild(statusContainer);
        chip.appendChild(removeBtn);
        
        // Add to container
        elements.fileChipsContainer.appendChild(chip);
        
        // Track chip
        fileChips[index] = chip;
        
        // Announce to screen readers - Requirement 8.3
        announceFileAdded(file.name);
    }
    
    /**
     * Check if file is an image
     * Requirement: 2.7
     * 
     * @param {File} file - The file to check
     * @returns {boolean} True if file is an image
     */
    function isImageFile(file) {
        return IMAGE_TYPES.includes(file.type);
    }
    
    /**
     * Create image thumbnail preview
     * Requirement: 2.7, 6.2
     * 
     * @param {File} file - The image file
     * @param {HTMLElement} container - The preview container element
     */
    function createImageThumbnail(file, container) {
        // Create image element
        const img = document.createElement('img');
        img.className = 'file-chip-thumbnail';
        img.alt = file.name;
        
        // Use FileReader to create data URL - Requirement 6.2
        const reader = new FileReader();
        
        reader.onload = function(e) {
            img.src = e.target.result;
        };
        
        reader.onerror = function() {
            // Fallback to icon if thumbnail fails
            createFileIcon(file, container);
        };
        
        // Read file as data URL
        reader.readAsDataURL(file);
        
        container.appendChild(img);
    }
    
    /**
     * Create file type icon
     * Requirement: 2.8
     * 
     * @param {File} file - The file
     * @param {HTMLElement} container - The preview container element
     */
    function createFileIcon(file, container) {
        const icon = document.createElement('div');
        icon.className = 'file-chip-icon';
        
        // Get icon for file type
        const iconText = FILE_TYPE_ICONS[file.type] || '📎';
        icon.textContent = iconText;
        
        container.appendChild(icon);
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
     * Handle remove button click
     * Requirement: 2.6
     * 
     * @param {number} index - The index of the file to remove
     */
    function handleRemoveClick(index) {
        // Call UnifiedInput.removeFile (primary module for this integration)
        // Fallback to ChatInput if UnifiedInput is not available
        if (window.UnifiedInput && typeof window.UnifiedInput.removeFile === 'function') {
            window.UnifiedInput.removeFile(index);
        } else if (window.ChatInput && typeof window.ChatInput.removeFile === 'function') {
            window.ChatInput.removeFile(index);
        } else {
            console.error('FileChips: No input module found for file removal');
        }
    }
    
    /**
     * Handle remove button keyboard events
     * Requirement: 8.7
     * 
     * @param {KeyboardEvent} event - The keyboard event
     * @param {number} index - The index of the file to remove
     */
    function handleRemoveKeyDown(event, index) {
        // Space or Enter to activate
        if (event.key === ' ' || event.key === 'Enter') {
            event.preventDefault();
            handleRemoveClick(index);
        }
    }
    
    /**
     * Rebuild all file chips with updated indices
     * Called after a file is removed to ensure indices are correct
     */
    function rebuildFileChips() {
        // Clear all chips
        clearAllChips();
        
        // Get current state from the appropriate input module
        // Prefer UnifiedInput (primary module for this integration), fallback to ChatInput
        let state;
        if (window.UnifiedInput && typeof window.UnifiedInput.getState === 'function') {
            state = window.UnifiedInput.getState();
        } else if (window.ChatInput && typeof window.ChatInput.getState === 'function') {
            state = window.ChatInput.getState();
        } else {
            console.error('FileChips: No input module found for rebuilding chips');
            return;
        }
        
        // Recreate chips with correct indices
        state.files.forEach((file, index) => {
            createFileChip(file, index);
        });
    }
    
    /**
     * Clear all file chips
     */
    function clearAllChips() {
        if (elements.fileChipsContainer) {
            elements.fileChipsContainer.innerHTML = '';
        }
        fileChips = [];
    }
    
    /**
     * Announce file added to screen readers
     * Requirement: 8.3
     * 
     * @param {string} filename - The name of the file added
     */
    function announceFileAdded(filename) {
        // The container has aria-live="polite" so changes will be announced
        // We can also create a temporary announcement element if needed
        const announcement = document.createElement('div');
        announcement.className = 'sr-only';
        announcement.setAttribute('role', 'status');
        announcement.setAttribute('aria-live', 'polite');
        announcement.textContent = `File added: ${filename}`;
        
        document.body.appendChild(announcement);
        
        // Remove after announcement
        setTimeout(() => {
            announcement.remove();
        }, 1000);
    }
    
    /**
     * Handle upload started event
     * Requirement: 10.3
     * 
     * @param {CustomEvent} event - Upload started event
     */
    function handleUploadStarted(event) {
        const { fileId, file } = event.detail;
        
        // Find chip by file name (since we don't have fileId stored yet)
        const chip = findChipByFileName(file.name);
        
        if (!chip) return;
        
        // Store fileId on chip for future reference
        chip.setAttribute('data-file-id', fileId);
        
        // Show progress bar
        const progressBar = chip.querySelector('.file-chip-progress');
        if (progressBar) {
            progressBar.style.display = 'block';
        }
        
        // Add uploading state
        chip.classList.add('file-chip-uploading');
        
        // Update status message
        const statusMessage = chip.querySelector('.file-chip-status-message');
        if (statusMessage) {
            statusMessage.textContent = 'Uploading...';
            statusMessage.style.display = 'block';
            statusMessage.className = 'file-chip-status-message file-chip-status-uploading';
        }
    }
    
    /**
     * Handle upload progress event
     * Requirement: 10.3
     * 
     * @param {CustomEvent} event - Upload progress event
     */
    function handleUploadProgress(event) {
        const { fileId, progress } = event.detail;
        
        // Find chip by fileId
        const chip = findChipByFileId(fileId);
        
        if (!chip) return;
        
        // Update progress bar
        const progressFill = chip.querySelector('.file-chip-progress-fill');
        if (progressFill) {
            progressFill.style.width = `${progress}%`;
        }
        
        // Update status message
        const statusMessage = chip.querySelector('.file-chip-status-message');
        if (statusMessage) {
            statusMessage.textContent = `Uploading... ${progress}%`;
        }
    }
    
    /**
     * Handle upload completed event
     * Requirement: 10.5
     * 
     * @param {CustomEvent} event - Upload completed event
     */
    function handleUploadCompleted(event) {
        const { fileId, file } = event.detail;
        
        // Find chip by fileId
        const chip = findChipByFileId(fileId);
        
        if (!chip) return;
        
        // Remove uploading state
        chip.classList.remove('file-chip-uploading');
        
        // Add success state
        chip.classList.add('file-chip-success');
        
        // Hide progress bar
        const progressBar = chip.querySelector('.file-chip-progress');
        if (progressBar) {
            progressBar.style.display = 'none';
        }
        
        // Update status message
        const statusMessage = chip.querySelector('.file-chip-status-message');
        if (statusMessage) {
            statusMessage.textContent = '✓ Uploaded';
            statusMessage.style.display = 'block';
            statusMessage.className = 'file-chip-status-message file-chip-status-success';
        }
        
        // Announce success to screen readers
        announceUploadStatus(file.name, 'completed');
        
        // Auto-hide success message after 3 seconds
        setTimeout(() => {
            if (statusMessage) {
                statusMessage.style.display = 'none';
            }
            chip.classList.remove('file-chip-success');
        }, 3000);
    }
    
    /**
     * Handle upload failed event
     * Requirement: 10.4
     * 
     * @param {CustomEvent} event - Upload failed event
     */
    function handleUploadFailed(event) {
        const { fileId, file, error } = event.detail;
        
        // Find chip by fileId
        const chip = findChipByFileId(fileId);
        
        if (!chip) return;
        
        // Remove uploading state
        chip.classList.remove('file-chip-uploading');
        
        // Add error state
        chip.classList.add('file-chip-error');
        
        // Hide progress bar
        const progressBar = chip.querySelector('.file-chip-progress');
        if (progressBar) {
            progressBar.style.display = 'none';
        }
        
        // Update status message
        const statusMessage = chip.querySelector('.file-chip-status-message');
        if (statusMessage) {
            statusMessage.textContent = `✗ ${error || 'Upload failed'}`;
            statusMessage.style.display = 'block';
            statusMessage.className = 'file-chip-status-message file-chip-status-error';
        }
        
        // Show retry button
        const retryBtn = chip.querySelector('.file-chip-retry');
        if (retryBtn) {
            retryBtn.style.display = 'inline-block';
        }
        
        // Announce error to screen readers
        announceUploadStatus(file.name, 'failed', error);
    }
    
    /**
     * Handle upload retry event
     * Requirement: 10.4
     * 
     * @param {CustomEvent} event - Upload retry event
     */
    function handleUploadRetry(event) {
        const { fileId, file, retryCount, maxRetries } = event.detail;
        
        // Find chip by fileId
        const chip = findChipByFileId(fileId);
        
        if (!chip) return;
        
        // Remove error state
        chip.classList.remove('file-chip-error');
        
        // Add uploading state
        chip.classList.add('file-chip-uploading');
        
        // Hide retry button
        const retryBtn = chip.querySelector('.file-chip-retry');
        if (retryBtn) {
            retryBtn.style.display = 'none';
        }
        
        // Show progress bar
        const progressBar = chip.querySelector('.file-chip-progress');
        if (progressBar) {
            progressBar.style.display = 'block';
        }
        
        // Reset progress
        const progressFill = chip.querySelector('.file-chip-progress-fill');
        if (progressFill) {
            progressFill.style.width = '0%';
        }
        
        // Update status message
        const statusMessage = chip.querySelector('.file-chip-status-message');
        if (statusMessage) {
            statusMessage.textContent = `Retrying... (${retryCount}/${maxRetries})`;
            statusMessage.style.display = 'block';
            statusMessage.className = 'file-chip-status-message file-chip-status-uploading';
        }
        
        // Announce retry to screen readers
        announceUploadStatus(file.name, 'retrying', `Attempt ${retryCount} of ${maxRetries}`);
    }
    
    /**
     * Handle retry button click
     * Requirement: 10.4
     * 
     * @param {File} file - The file to retry
     * @param {number} index - The file index
     */
    function handleRetryClick(file, index) {
        // Call FileUpload.uploadFile to retry
        if (window.FileUpload && typeof window.FileUpload.uploadFile === 'function') {
            window.FileUpload.uploadFile(file)
                .catch(error => {
                    console.error('FileChips: Retry failed', error);
                });
        }
    }
    
    /**
     * Find chip by file ID
     * 
     * @param {string} fileId - The file ID
     * @returns {HTMLElement|null} The chip element or null
     */
    function findChipByFileId(fileId) {
        if (!fileId) return null;
        
        return elements.fileChipsContainer.querySelector(`[data-file-id="${fileId}"]`);
    }
    
    /**
     * Find chip by file name
     * 
     * @param {string} fileName - The file name
     * @returns {HTMLElement|null} The chip element or null
     */
    function findChipByFileName(fileName) {
        if (!fileName) return null;
        
        const chips = elements.fileChipsContainer.querySelectorAll('.file-chip');
        
        for (const chip of chips) {
            const filenameElement = chip.querySelector('.file-chip-filename');
            if (filenameElement && filenameElement.textContent === fileName) {
                return chip;
            }
        }
        
        return null;
    }
    
    /**
     * Announce upload status to screen readers
     * 
     * @param {string} filename - The file name
     * @param {string} status - The status (completed, failed, retrying)
     * @param {string} detail - Additional detail
     */
    function announceUploadStatus(filename, status, detail = '') {
        const announcement = document.createElement('div');
        announcement.className = 'sr-only';
        announcement.setAttribute('role', 'status');
        announcement.setAttribute('aria-live', 'polite');
        
        let message = '';
        
        switch (status) {
            case 'completed':
                message = `Upload completed for ${filename}`;
                break;
            case 'failed':
                message = `Upload failed for ${filename}. ${detail}`;
                break;
            case 'retrying':
                message = `Retrying upload for ${filename}. ${detail}`;
                break;
            default:
                message = `Upload status changed for ${filename}`;
        }
        
        announcement.textContent = message;
        
        document.body.appendChild(announcement);
        
        // Remove after announcement
        setTimeout(() => {
            announcement.remove();
        }, 1000);
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initFileChips);
    } else {
        initFileChips();
    }
    
    // Export public API
    window.FileChips = {
        init: initFileChips,
        clearAllChips: clearAllChips
    };
    
})();
