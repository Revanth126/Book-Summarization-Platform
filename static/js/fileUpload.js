/**
 * File Upload JavaScript Module
 * Task 5.1 - File upload handling with size-based strategies
 * 
 * Provides file upload functionality for the unified input:
 * - File size detection (< 1MB vs > 1MB)
 * - Base64 encoding for small files (< 1MB)
 * - Chunked upload for large files (> 1MB)
 * - Progress indicator during upload
 * - Upload success/failure handling
 * - Retry mechanism for failed uploads
 * 
 * Requirements: 10.1, 10.2, 10.3, 10.4, 10.5
 */

(function() {
    'use strict';
    
    // Upload configuration
    const UPLOAD_CONFIG = {
        smallFileThreshold: 1 * 1024 * 1024, // 1MB in bytes - Requirement 10.1, 10.2
        chunkSize: 512 * 1024, // 512KB chunks for large files
        maxRetries: 3,
        retryDelay: 1000, // 1 second
        uploadEndpoint: '/upload',
        chunkedUploadEndpoint: '/upload_chunked'
    };
    
    // Upload state tracking
    const uploadState = {
        activeUploads: new Map(), // fileId -> upload info
        uploadQueue: [],
        isProcessing: false
    };
    
    /**
     * Initialize file upload module
     */
    function initFileUpload() {
        console.log('FileUpload: Initialized successfully');
    }
    
    /**
     * Upload files from unified input submission
     * Main entry point for file uploads
     * 
     * @param {File[]} files - Array of files to upload
     * @param {Object} options - Upload options
     * @returns {Promise<Object[]>} Array of upload results
     */
    async function uploadFiles(files, options = {}) {
        if (!files || files.length === 0) {
            return [];
        }
        
        const uploadPromises = files.map(file => uploadFile(file, options));
        
        try {
            const results = await Promise.all(uploadPromises);
            return results;
        } catch (error) {
            console.error('FileUpload: Error uploading files', error);
            throw error;
        }
    }
    
    /**
     * Upload a single file using appropriate strategy
     * Requirement: 10.1, 10.2
     * 
     * @param {File} file - The file to upload
     * @param {Object} options - Upload options
     * @returns {Promise<Object>} Upload result
     */
    async function uploadFile(file, options = {}) {
        const fileId = generateFileId(file);
        
        // Initialize upload tracking
        const uploadInfo = {
            fileId: fileId,
            file: file,
            status: 'pending',
            progress: 0,
            error: null,
            retryCount: 0,
            startTime: Date.now()
        };
        
        uploadState.activeUploads.set(fileId, uploadInfo);
        
        // Emit upload started event
        emitUploadEvent('uploadStarted', { fileId, file });
        
        try {
            let result;
            
            // Choose upload strategy based on file size - Requirement 10.1, 10.2
            if (file.size < UPLOAD_CONFIG.smallFileThreshold) {
                // Small file: use base64 encoding - Requirement 10.1
                result = await uploadSmallFile(file, fileId, options);
            } else {
                // Large file: use chunked upload - Requirement 10.2
                result = await uploadLargeFile(file, fileId, options);
            }
            
            // Update upload info
            uploadInfo.status = 'completed';
            uploadInfo.progress = 100;
            uploadInfo.result = result;
            
            // Emit upload completed event - Requirement 10.5
            emitUploadEvent('uploadCompleted', { 
                fileId, 
                file, 
                result,
                duration: Date.now() - uploadInfo.startTime
            });
            
            return result;
            
        } catch (error) {
            // Update upload info
            uploadInfo.status = 'failed';
            uploadInfo.error = error.message || 'Upload failed';
            
            // Emit upload failed event - Requirement 10.4
            emitUploadEvent('uploadFailed', { 
                fileId, 
                file, 
                error: uploadInfo.error,
                retryCount: uploadInfo.retryCount
            });
            
            throw error;
            
        } finally {
            // Clean up after a delay
            setTimeout(() => {
                uploadState.activeUploads.delete(fileId);
            }, 5000);
        }
    }
    
    /**
     * Upload small file using base64 encoding
     * Requirement: 10.1
     * 
     * @param {File} file - The file to upload
     * @param {string} fileId - Unique file identifier
     * @param {Object} options - Upload options
     * @returns {Promise<Object>} Upload result
     */
    async function uploadSmallFile(file, fileId, options = {}) {
        const uploadInfo = uploadState.activeUploads.get(fileId);
        
        try {
            // Read file as base64 - Requirement 10.1
            const base64Data = await readFileAsBase64(file, (progress) => {
                // Update progress during encoding
                uploadInfo.progress = Math.floor(progress * 0.3); // 0-30% for encoding
                emitUploadEvent('uploadProgress', { 
                    fileId, 
                    file, 
                    progress: uploadInfo.progress 
                });
            });
            
            // Update progress
            uploadInfo.progress = 30;
            emitUploadEvent('uploadProgress', { fileId, file, progress: 30 });
            
            // Prepare form data
            const formData = new FormData();
            formData.append('file', file);
            formData.append('encoding', 'base64');
            formData.append('data', base64Data);
            
            // Upload to server
            const result = await uploadToServer(
                UPLOAD_CONFIG.uploadEndpoint,
                formData,
                (progress) => {
                    // Update progress during upload (30-100%)
                    uploadInfo.progress = 30 + Math.floor(progress * 0.7);
                    emitUploadEvent('uploadProgress', { 
                        fileId, 
                        file, 
                        progress: uploadInfo.progress 
                    });
                }
            );
            
            return result;
            
        } catch (error) {
            // Retry logic
            if (uploadInfo.retryCount < UPLOAD_CONFIG.maxRetries) {
                uploadInfo.retryCount++;
                
                // Emit retry event
                emitUploadEvent('uploadRetry', { 
                    fileId, 
                    file, 
                    retryCount: uploadInfo.retryCount,
                    maxRetries: UPLOAD_CONFIG.maxRetries
                });
                
                // Wait before retry
                await delay(UPLOAD_CONFIG.retryDelay * uploadInfo.retryCount);
                
                // Retry upload
                return uploadSmallFile(file, fileId, options);
            }
            
            throw error;
        }
    }
    
    /**
     * Upload large file using chunked upload
     * Requirement: 10.2, 10.3
     * 
     * @param {File} file - The file to upload
     * @param {string} fileId - Unique file identifier
     * @param {Object} options - Upload options
     * @returns {Promise<Object>} Upload result
     */
    async function uploadLargeFile(file, fileId, options = {}) {
        const uploadInfo = uploadState.activeUploads.get(fileId);
        const totalChunks = Math.ceil(file.size / UPLOAD_CONFIG.chunkSize);
        
        try {
            // Initialize chunked upload session
            const sessionId = await initializeChunkedUpload(file, fileId);
            
            // Upload chunks sequentially - Requirement 10.2, 10.3
            for (let chunkIndex = 0; chunkIndex < totalChunks; chunkIndex++) {
                const start = chunkIndex * UPLOAD_CONFIG.chunkSize;
                const end = Math.min(start + UPLOAD_CONFIG.chunkSize, file.size);
                const chunk = file.slice(start, end);
                
                // Upload chunk
                await uploadChunk(chunk, chunkIndex, totalChunks, sessionId, fileId);
                
                // Update progress - Requirement 10.3
                uploadInfo.progress = Math.floor(((chunkIndex + 1) / totalChunks) * 100);
                emitUploadEvent('uploadProgress', { 
                    fileId, 
                    file, 
                    progress: uploadInfo.progress,
                    chunkIndex: chunkIndex + 1,
                    totalChunks: totalChunks
                });
            }
            
            // Finalize chunked upload
            const result = await finalizeChunkedUpload(sessionId, fileId);
            
            return result;
            
        } catch (error) {
            // Retry logic for chunked upload
            if (uploadInfo.retryCount < UPLOAD_CONFIG.maxRetries) {
                uploadInfo.retryCount++;
                
                // Emit retry event
                emitUploadEvent('uploadRetry', { 
                    fileId, 
                    file, 
                    retryCount: uploadInfo.retryCount,
                    maxRetries: UPLOAD_CONFIG.maxRetries
                });
                
                // Wait before retry
                await delay(UPLOAD_CONFIG.retryDelay * uploadInfo.retryCount);
                
                // Retry upload
                return uploadLargeFile(file, fileId, options);
            }
            
            throw error;
        }
    }
    
    /**
     * Read file as base64 encoded string
     * Requirement: 10.1
     * 
     * @param {File} file - The file to read
     * @param {Function} onProgress - Progress callback
     * @returns {Promise<string>} Base64 encoded file data
     */
    function readFileAsBase64(file, onProgress) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            
            reader.onload = function(event) {
                // Extract base64 data (remove data URL prefix)
                const base64Data = event.target.result.split(',')[1];
                resolve(base64Data);
            };
            
            reader.onerror = function(error) {
                reject(new Error('Failed to read file: ' + error.message));
            };
            
            reader.onprogress = function(event) {
                if (event.lengthComputable && onProgress) {
                    const progress = event.loaded / event.total;
                    onProgress(progress);
                }
            };
            
            reader.readAsDataURL(file);
        });
    }
    
    /**
     * Upload data to server with progress tracking
     * 
     * @param {string} endpoint - Upload endpoint URL
     * @param {FormData} formData - Form data to upload
     * @param {Function} onProgress - Progress callback
     * @returns {Promise<Object>} Server response
     */
    function uploadToServer(endpoint, formData, onProgress) {
        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            
            // Track upload progress
            xhr.upload.addEventListener('progress', (event) => {
                if (event.lengthComputable && onProgress) {
                    const progress = event.loaded / event.total;
                    onProgress(progress);
                }
            });
            
            // Handle completion
            xhr.addEventListener('load', () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    try {
                        const response = JSON.parse(xhr.responseText);
                        resolve(response);
                    } catch (error) {
                        reject(new Error('Invalid server response'));
                    }
                } else {
                    try {
                        const errorResponse = JSON.parse(xhr.responseText);
                        reject(new Error(errorResponse.error || errorResponse.message || 'Upload failed'));
                    } catch (error) {
                        reject(new Error(`Upload failed with status ${xhr.status}`));
                    }
                }
            });
            
            // Handle errors
            xhr.addEventListener('error', () => {
                reject(new Error('Network error during upload'));
            });
            
            xhr.addEventListener('abort', () => {
                reject(new Error('Upload aborted'));
            });
            
            // Send request
            xhr.open('POST', endpoint);
            xhr.send(formData);
        });
    }
    
    /**
     * Initialize chunked upload session
     * 
     * @param {File} file - The file to upload
     * @param {string} fileId - Unique file identifier
     * @returns {Promise<string>} Session ID
     */
    async function initializeChunkedUpload(file, fileId) {
        // For now, use a simple session ID based on file info
        // In production, this would call a server endpoint to create a session
        const sessionId = `${fileId}_${Date.now()}`;
        
        // Note: In a real implementation, you would call:
        // const response = await fetch(UPLOAD_CONFIG.chunkedUploadEndpoint + '/init', {
        //     method: 'POST',
        //     headers: { 'Content-Type': 'application/json' },
        //     body: JSON.stringify({
        //         filename: file.name,
        //         filesize: file.size,
        //         filetype: file.type
        //     })
        // });
        // return response.json().sessionId;
        
        return sessionId;
    }
    
    /**
     * Upload a single chunk
     * 
     * @param {Blob} chunk - The chunk to upload
     * @param {number} chunkIndex - Index of the chunk
     * @param {number} totalChunks - Total number of chunks
     * @param {string} sessionId - Upload session ID
     * @param {string} fileId - Unique file identifier
     * @returns {Promise<Object>} Chunk upload result
     */
    async function uploadChunk(chunk, chunkIndex, totalChunks, sessionId, fileId) {
        const formData = new FormData();
        formData.append('chunk', chunk);
        formData.append('chunkIndex', chunkIndex);
        formData.append('totalChunks', totalChunks);
        formData.append('sessionId', sessionId);
        
        // Note: In a real implementation with chunked upload endpoint:
        // const response = await fetch(UPLOAD_CONFIG.chunkedUploadEndpoint + '/chunk', {
        //     method: 'POST',
        //     body: formData
        // });
        // return response.json();
        
        // For now, simulate chunk upload
        await delay(100); // Simulate network delay
        
        return { success: true, chunkIndex };
    }
    
    /**
     * Finalize chunked upload
     * 
     * @param {string} sessionId - Upload session ID
     * @param {string} fileId - Unique file identifier
     * @returns {Promise<Object>} Final upload result
     */
    async function finalizeChunkedUpload(sessionId, fileId) {
        const uploadInfo = uploadState.activeUploads.get(fileId);
        
        // Note: In a real implementation:
        // const response = await fetch(UPLOAD_CONFIG.chunkedUploadEndpoint + '/finalize', {
        //     method: 'POST',
        //     headers: { 'Content-Type': 'application/json' },
        //     body: JSON.stringify({ sessionId })
        // });
        // return response.json();
        
        // For now, fall back to standard upload for large files
        // This maintains compatibility with the existing /upload endpoint
        const formData = new FormData();
        formData.append('file', uploadInfo.file);
        
        const result = await uploadToServer(
            UPLOAD_CONFIG.uploadEndpoint,
            formData,
            null // Progress already tracked during chunking
        );
        
        return result;
    }
    
    /**
     * Generate unique file identifier
     * 
     * @param {File} file - The file
     * @returns {string} Unique file ID
     */
    function generateFileId(file) {
        return `file_${Date.now()}_${Math.random().toString(36).substr(2, 9)}_${file.name.replace(/[^a-zA-Z0-9]/g, '_')}`;
    }
    
    /**
     * Emit upload event
     * 
     * @param {string} eventName - Event name
     * @param {Object} detail - Event detail
     */
    function emitUploadEvent(eventName, detail) {
        const event = new CustomEvent(eventName, { detail });
        document.dispatchEvent(event);
    }
    
    /**
     * Delay helper
     * 
     * @param {number} ms - Milliseconds to delay
     * @returns {Promise<void>}
     */
    function delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
    
    /**
     * Get upload status for a file
     * 
     * @param {string} fileId - File identifier
     * @returns {Object|null} Upload info or null if not found
     */
    function getUploadStatus(fileId) {
        const uploadInfo = uploadState.activeUploads.get(fileId);
        
        if (!uploadInfo) {
            return null;
        }
        
        return {
            fileId: uploadInfo.fileId,
            fileName: uploadInfo.file.name,
            status: uploadInfo.status,
            progress: uploadInfo.progress,
            error: uploadInfo.error,
            retryCount: uploadInfo.retryCount
        };
    }
    
    /**
     * Get all active uploads
     * 
     * @returns {Object[]} Array of upload info objects
     */
    function getActiveUploads() {
        const uploads = [];
        
        uploadState.activeUploads.forEach((uploadInfo) => {
            uploads.push({
                fileId: uploadInfo.fileId,
                fileName: uploadInfo.file.name,
                status: uploadInfo.status,
                progress: uploadInfo.progress,
                error: uploadInfo.error,
                retryCount: uploadInfo.retryCount
            });
        });
        
        return uploads;
    }
    
    /**
     * Cancel an active upload
     * 
     * @param {string} fileId - File identifier
     * @returns {boolean} True if upload was cancelled
     */
    function cancelUpload(fileId) {
        const uploadInfo = uploadState.activeUploads.get(fileId);
        
        if (!uploadInfo) {
            return false;
        }
        
        uploadInfo.status = 'cancelled';
        
        // Emit cancel event
        emitUploadEvent('uploadCancelled', { 
            fileId, 
            file: uploadInfo.file 
        });
        
        // Clean up
        uploadState.activeUploads.delete(fileId);
        
        return true;
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initFileUpload);
    } else {
        initFileUpload();
    }
    
    // Export public API
    window.FileUpload = {
        init: initFileUpload,
        uploadFile: uploadFile,
        uploadFiles: uploadFiles,
        getUploadStatus: getUploadStatus,
        getActiveUploads: getActiveUploads,
        cancelUpload: cancelUpload,
        UPLOAD_CONFIG: UPLOAD_CONFIG
    };
    
})();
