/**
 * Summarization Flow Module
 * Task 5 - Wire input to api.js and summarization flow
 *
 * Listens for chatInputSubmit (dispatched by chatInput.js when the user hits send).
 * Handles:
 *   5.1 - File upload via API.uploadFile() before summarization
 *   5.2 - API.summarize() call; immediate render on cache hit
 *   5.3 - 1-second polling via API.getSummarizationStatus()
 *   5.4 - Disable send button + show progress indicator while processing
 *   5.5 - On "completed": renderSummaryResult() + ChatHistory.refresh()
 *   5.6 - On "error": toast + re-enable send button
 *   5.7 - Cancel button wired to API.cancelSummarization() + stop polling
 */

(function () {
    'use strict';

    let _pollInterval = null;
    let _currentTaskId = null;
    let _pendingSubmission = null;

    // -------------------------------------------------------------------------
    // DOM helpers
    // -------------------------------------------------------------------------

    function getSendBtn() {
        return document.getElementById('send-btn');
    }

    function getChatInput() {
        return document.getElementById('chat-input');
    }

    function getLengthType() {
        const checked = document.querySelector('input[name="summaryLength"]:checked');
        return checked ? checked.value : 'standard';
    }

    function getSelectedBookId() {
        // selectedBookId is a global set by the inline script in user_dashboard.html
        return typeof window.selectedBookId !== 'undefined' ? window.selectedBookId : null;
    }

    // -------------------------------------------------------------------------
    // Progress indicator
    // -------------------------------------------------------------------------

    /**
     * Inject a minimal progress bar + cancel button below the input bar if not present.
     */
    function ensureProgressUI() {
        if (document.getElementById('summarization-progress-bar')) return;

        const container = document.createElement('div');
        container.id = 'summarization-progress-container';
        container.style.cssText = [
            'display:none',
            'align-items:center',
            'gap:8px',
            'padding:6px 12px',
            'background:#1a1a1a',
            'border-top:1px solid #333',
            'font-size:13px',
            'color:#ccc'
        ].join(';');

        container.innerHTML = `
            <div id="summarization-progress-bar-wrap"
                 style="flex:1;height:4px;background:#333;border-radius:2px;overflow:hidden">
                <div id="summarization-progress-bar"
                     style="height:100%;width:0%;background:#e50914;transition:width 0.3s ease"></div>
            </div>
            <span id="summarization-progress-label" style="white-space:nowrap">Starting…</span>
            <button id="summarization-cancel-btn"
                    style="background:transparent;border:1px solid #555;color:#ccc;
                           padding:2px 8px;border-radius:4px;cursor:pointer;font-size:12px"
                    aria-label="Cancel summarization">Cancel</button>
        `;

        const inputBar = document.getElementById('input-bar');
        if (inputBar && inputBar.parentNode) {
            inputBar.parentNode.insertBefore(container, inputBar.nextSibling);
        } else {
            document.body.appendChild(container);
        }

        document.getElementById('summarization-cancel-btn').addEventListener('click', handleCancel);
    }

    function showProgress(label, percent) {
        ensureProgressUI();
        const container = document.getElementById('summarization-progress-container');
        const bar = document.getElementById('summarization-progress-bar');
        const labelEl = document.getElementById('summarization-progress-label');
        if (container) container.style.display = 'flex';
        if (bar) bar.style.width = `${percent}%`;
        if (labelEl) labelEl.textContent = label || 'Processing…';
    }

    function hideProgress() {
        const container = document.getElementById('summarization-progress-container');
        if (container) container.style.display = 'none';
    }

    // -------------------------------------------------------------------------
    // Send button state
    // -------------------------------------------------------------------------

    function disableSend() {
        const btn = getSendBtn();
        if (btn) btn.disabled = true;
    }

    function enableSend() {
        const btn = getSendBtn();
        if (btn) {
            // Only re-enable if there is text in the input
            const input = getChatInput();
            btn.disabled = !(input && input.value.trim().length > 0);
        }
    }

    // -------------------------------------------------------------------------
    // Polling
    // -------------------------------------------------------------------------

    function stopPolling() {
        if (_pollInterval !== null) {
            clearInterval(_pollInterval);
            _pollInterval = null;
        }
        _currentTaskId = null;
    }

    function startPolling(taskId) {
        stopPolling();
        _currentTaskId = taskId;

        _pollInterval = setInterval(async () => {
            try {
                const data = await window.API.getSummarizationStatus(taskId);
                handleStatusUpdate(data, taskId);
            } catch (err) {
                stopPolling();
                hideProgress();
                enableSend();
                showToast(err.error || 'Connection lost while polling for summary.', 'error');
            }
        }, 500);
    }

    // -------------------------------------------------------------------------
    // Status handler
    // -------------------------------------------------------------------------

    function handleStatusUpdate(data, taskId) {
        if (data.status === 'processing') {
            // 5.4 - update progress indicator
            const pct = data.progress || 0;
            const stage = data.stage || 'Processing…';
            showProgress(`${stage} (${pct}%)`, pct);

        } else if (data.status === 'completed') {
            stopPolling();
            hideProgress();
            enableSend();
            // 5.5
            renderSummaryResult(data.result);
            if (window.ChatHistory && typeof window.ChatHistory.refresh === 'function') {
                window.ChatHistory.refresh();
            }

        } else if (data.status === 'error') {
            stopPolling();
            hideProgress();
            enableSend();
            // 5.6
            showToast(data.error || 'Summarization failed.', 'error');

        } else if (data.status === 'cancelled') {
            stopPolling();
            hideProgress();
            enableSend();
            showToast('Summarization was cancelled.', 'warning');
        }
    }

    // -------------------------------------------------------------------------
    // Cancel handler (5.7)
    // -------------------------------------------------------------------------

    async function handleCancel() {
        if (!_currentTaskId) return;
        const taskId = _currentTaskId;
        stopPolling();
        hideProgress();
        enableSend();
        try {
            await window.API.cancelSummarization(taskId);
        } catch (_) {
            // Ignore cancel errors — we already stopped polling
        }
        showToast('Summarization cancelled.', 'info');
    }

    // -------------------------------------------------------------------------
    // Render result (5.5)
    // -------------------------------------------------------------------------

    function renderSummaryResult(result) {
        if (!result) return;

        // Populate the existing summary container used by the template
        const summaryEl = document.getElementById('summary');
        const summaryContainer = document.getElementById('summaryContainer');
        const summaryWords = document.getElementById('summaryWords');
        const summaryStatus = document.getElementById('summaryStatus');
        const mindmapContainer = document.getElementById('mindmapContainer');
        const skeletonSummary = document.getElementById('summarySkeletonLoader');
        const skeletonMindmap = document.getElementById('mindmapSkeletonLoader');
        const contextualBar = document.getElementById('contextual-actions-bar');

        // Hide skeleton loaders
        if (skeletonSummary) skeletonSummary.classList.add('hidden');
        if (skeletonMindmap) skeletonMindmap.classList.add('hidden');

        // Show summary text
        if (summaryEl) summaryEl.textContent = result.summary || '';
        if (summaryContainer) summaryContainer.classList.remove('hidden');
        if (summaryWords) {
            const wc = result.word_count || (result.summary ? result.summary.split(/\s+/).length : 0);
            summaryWords.textContent = wc;
        }
        if (summaryStatus) {
            summaryStatus.textContent = '✅ Summary generated successfully!';
            summaryStatus.className = 'status-message status-success';
            summaryStatus.classList.remove('hidden');
        }

        // Track summary id for other features
        if (result.summary_id && typeof window !== 'undefined') {
            window.currentSummaryId = result.summary_id;
        }

        // Show contextual actions bar
        if (contextualBar) contextualBar.classList.remove('hidden');

        // 10.1 — render mindmap via MindMap public API
        // 10.3 — MindMap.render() handles null/empty data with a placeholder
        window.mindmapData = result.mindmap || null;
        if (window.MindMap && typeof window.MindMap.render === 'function') {
            window.MindMap.render(result.mindmap || null);
        } else if (result.mindmap && typeof window.renderMindmap === 'function') {
            // Fallback to inline renderMindmap if MindMap module not yet loaded
            if (mindmapContainer) mindmapContainer.classList.remove('hidden');
            window.renderMindmap(result.mindmap);
        } else if (mindmapContainer) {
            // Last-resort placeholder
            mindmapContainer.classList.remove('hidden');
            const canvas = document.getElementById('mindmapCanvas');
            if (canvas) canvas.innerHTML = '<p style="color:#999;text-align:center;padding:40px 20px;">No mindmap data available.</p>';
        }

        // Switch layout to active state
        if (window.LayoutManager && typeof window.LayoutManager.switchToActiveState === 'function') {
            window.LayoutManager.switchToActiveState();
        }

        // Scroll to summary
        if (summaryContainer) {
            summaryContainer.scrollIntoView({ behavior: 'smooth' });
        }
    }

    // -------------------------------------------------------------------------
    // Toast helper (falls back to window.showToast from utils.js)
    // -------------------------------------------------------------------------

    function showToast(message, type) {
        if (typeof window.showToast === 'function') {
            window.showToast(message, type);
        } else {
            console.warn(`[SummarizationFlow] ${type}: ${message}`);
        }
    }

    // -------------------------------------------------------------------------
    // Core summarization pipeline (shared by immediate and deferred paths)
    // -------------------------------------------------------------------------

    /**
     * Runs the full summarization pipeline for the given text, files, and bookId.
     * Called directly when a book is already selected, or deferred via bookCreated.
     */
    async function runSummarization(text, files, bookId) {
        let finalText = (text || '').trim();

        // 5.4 - disable send button immediately
        disableSend();

        // 5.1 - if files present, upload first and use extracted text
        if (files && files.length > 0) {
            showProgress('Uploading file…', 5);
            try {
                const formData = new FormData();
                files.forEach(f => formData.append('file', f));
                const uploadResult = await window.API.uploadFile(formData);
                if (uploadResult && uploadResult.text) {
                    finalText = uploadResult.text;
                    // Populate textarea with extracted text
                    const chatInput = getChatInput();
                    if (chatInput) {
                        chatInput.value = finalText;
                        chatInput.dispatchEvent(new Event('input', { bubbles: true }));
                    }
                }
            } catch (err) {
                hideProgress();
                enableSend();
                showToast(err.error || 'File upload failed.', 'error');
                return;
            }
        }

        if (!finalText) {
            hideProgress();
            enableSend();
            showToast('Please enter some text to summarize.', 'warning');
            return;
        }

        const lengthType = getLengthType();

        // Show skeleton loaders (matching existing template pattern)
        const skeletonSummary = document.getElementById('summarySkeletonLoader');
        const skeletonMindmap = document.getElementById('mindmapSkeletonLoader');
        const summaryContainer = document.getElementById('summaryContainer');
        const mindmapContainer = document.getElementById('mindmapContainer');
        if (summaryContainer) summaryContainer.classList.add('hidden');
        if (mindmapContainer) mindmapContainer.classList.add('hidden');
        if (skeletonSummary) skeletonSummary.classList.remove('hidden');
        if (skeletonMindmap) skeletonMindmap.classList.remove('hidden');

        showProgress('Starting…', 0);

        // Switch layout to active state on first message
        if (window.LayoutManager && typeof window.LayoutManager.switchToActiveState === 'function') {
            window.LayoutManager.switchToActiveState();
        }

        // 5.2 - call API.summarize
        let response;
        try {
            response = await window.API.summarize({ text: finalText, book_id: bookId, length_type: lengthType });
        } catch (err) {
            if (skeletonSummary) skeletonSummary.classList.add('hidden');
            if (skeletonMindmap) skeletonMindmap.classList.add('hidden');
            hideProgress();
            enableSend();
            showToast(err.error || 'Summarization request failed.', 'error');
            return;
        }

        // 5.2 - handle cached result (render immediately, no polling needed)
        if (response.cached && response.result) {
            if (skeletonSummary) skeletonSummary.classList.add('hidden');
            if (skeletonMindmap) skeletonMindmap.classList.add('hidden');
            hideProgress();
            enableSend();
            renderSummaryResult(response.result);
            if (window.ChatHistory && typeof window.ChatHistory.refresh === 'function') {
                window.ChatHistory.refresh();
            }
            return;
        }

        // 5.3 - start 1-second polling
        if (response.task_id) {
            startPolling(response.task_id);
        } else {
            if (skeletonSummary) skeletonSummary.classList.add('hidden');
            if (skeletonMindmap) skeletonMindmap.classList.add('hidden');
            hideProgress();
            enableSend();
            showToast('Unexpected response from server.', 'error');
        }
    }

    // -------------------------------------------------------------------------
    // Main submit handler
    // -------------------------------------------------------------------------

    /**
     * Called when chatInputSubmit fires.
     * event.detail = { text, files, timestamp }
     */
    async function handleSubmit(event) {
        const { text, files } = event.detail || {};
        const finalText = (text || '').trim();

        // Check for a selected book BEFORE showing any UI (skeleton loaders, etc.)
        // Bug condition: selectedBookId is null — defer until bookCreated fires.
        const bookId = getSelectedBookId();
        if (!bookId) {
            // Store the pending submission; title modal handles UX from here.
            // Do NOT show skeleton loaders or a toast — the modal is already opening.
            _pendingSubmission = { text: finalText, files: files || [] };
            return;
        }

        // Book already selected — run immediately (preservation path, unchanged)
        runSummarization(finalText, files || [], bookId);
    }

    // -------------------------------------------------------------------------
    // Initialisation
    // -------------------------------------------------------------------------

    function init() {
        ensureProgressUI();

        // Listen for chatInputSubmit (dispatched by chatInput.js)
        document.addEventListener('chatInputSubmit', handleSubmit);

        // Also support unifiedInputSubmit for forward compatibility
        document.addEventListener('unifiedInputSubmit', handleSubmit);

        // Listen for bookCreated (dispatched by titleModal.js after a new book is saved).
        // If a submission was deferred because no book was selected, resume it now.
        document.addEventListener('bookCreated', function (event) {
            const bookId = (event.detail && (event.detail.book_id || event.detail.bookId)) || null;
            if (bookId) {
                window.selectedBookId = bookId;
            }
            if (_pendingSubmission && bookId) {
                const { text, files } = _pendingSubmission;
                _pendingSubmission = null;
                runSummarization(text, files, bookId);
            }
        });

        console.log('SummarizationFlow: initialized');
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    // Expose for testing / external use
    window.SummarizationFlow = {
        renderSummaryResult,
        stopPolling,
        handleCancel
    };

})();
