/**
 * Chat History Sidebar Module
 * Dynamically loads and displays books as chat history items in the sidebar
 */

(function() {
    'use strict';
    
    let currentChatId = null;
    
    /**
     * Initialize chat history sidebar
     */
    function initChatHistory() {
        // Load books from server
        loadChatHistory();
        
        console.log('Chat History: Initialized');
    }
    
    /**
     * Load chat history (books) from server
     * Requirement 6.1: Load and display user's past sessions on Dashboard load
     */
    async function loadChatHistory() {
        try {
            const data = await window.API.getUserBooks({ sort: 'date_desc' });
            const books = data.books || [];
            renderChatHistory(books);
        } catch (error) {
            console.error('Error loading chat history:', error);
            showError('Failed to load chat history');
        }
    }
    
    /**
     * Render chat history items in sidebar grouped by recency
     * Requirement 6.3: Group sessions by "Today", "Yesterday", "Previous 7 Days", "Older"
     * Requirement 6.4: Show "No conversations yet" placeholder when empty
     * 
     * @param {Array} books - Array of book objects
     */
    function renderChatHistory(books) {
        // Get history group containers
        const historyToday = document.getElementById('history-today');
        const historyYesterday = document.getElementById('history-yesterday');
        const historyWeek = document.getElementById('history-week');
        const historyOlder = document.getElementById('history-older');
        const historyPlaceholder = document.getElementById('history-placeholder');
        
        if (!historyToday || !historyYesterday || !historyWeek || !historyOlder || !historyPlaceholder) {
            console.warn('History group containers not found');
            return;
        }
        
        // Clear existing items
        const todayList = historyToday.querySelector('.sidebar-list');
        const yesterdayList = historyYesterday.querySelector('.sidebar-list');
        const weekList = historyWeek.querySelector('.sidebar-list');
        const olderList = historyOlder.querySelector('.sidebar-list');
        
        if (todayList) todayList.innerHTML = '';
        if (yesterdayList) yesterdayList.innerHTML = '';
        if (weekList) weekList.innerHTML = '';
        if (olderList) olderList.innerHTML = '';
        
        // Hide all groups initially
        historyToday.style.display = 'none';
        historyYesterday.style.display = 'none';
        historyWeek.style.display = 'none';
        historyOlder.style.display = 'none';
        
        if (books.length === 0) {
            // Show empty state (Requirement 6.4)
            historyPlaceholder.style.display = 'block';
            return;
        }
        
        // Hide placeholder
        historyPlaceholder.style.display = 'none';
        
        // Group books by recency
        const now = new Date();
        const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        const yesterdayStart = new Date(todayStart);
        yesterdayStart.setDate(yesterdayStart.getDate() - 1);
        const weekStart = new Date(todayStart);
        weekStart.setDate(weekStart.getDate() - 7);
        
        const groups = {
            today: [],
            yesterday: [],
            week: [],
            older: []
        };
        
        books.forEach(book => {
            const bookDate = new Date(book.created_at || book.date_added);
            
            if (bookDate >= todayStart) {
                groups.today.push(book);
            } else if (bookDate >= yesterdayStart) {
                groups.yesterday.push(book);
            } else if (bookDate >= weekStart) {
                groups.week.push(book);
            } else {
                groups.older.push(book);
            }
        });
        
        // Render each group
        if (groups.today.length > 0) {
            groups.today.forEach(book => {
                const item = createChatHistoryItem(book);
                todayList.appendChild(item);
            });
            historyToday.style.display = 'block';
        }
        
        if (groups.yesterday.length > 0) {
            groups.yesterday.forEach(book => {
                const item = createChatHistoryItem(book);
                yesterdayList.appendChild(item);
            });
            historyYesterday.style.display = 'block';
        }
        
        if (groups.week.length > 0) {
            groups.week.forEach(book => {
                const item = createChatHistoryItem(book);
                weekList.appendChild(item);
            });
            historyWeek.style.display = 'block';
        }
        
        if (groups.older.length > 0) {
            groups.older.forEach(book => {
                const item = createChatHistoryItem(book);
                olderList.appendChild(item);
            });
            historyOlder.style.display = 'block';
        }
    }
    
    /**
     * Create a chat history item element
     * 
     * @param {Object} book - Book object
     * @returns {HTMLElement} Chat history item element
     */
    function createChatHistoryItem(book) {
        const li = document.createElement('li');
        li.setAttribute('role', 'listitem');
        
        const button = document.createElement('button');
        button.className = 'sidebar-item';
        button.setAttribute('data-book-id', book.book_id || book.id);
        button.setAttribute('aria-label', `Open chat: ${book.book_title || book.title}`);
        
        // Add active class if this is the current chat
        const bookId = book.book_id || book.id;
        if (currentChatId === bookId) {
            button.classList.add('active');
            button.setAttribute('aria-current', 'page');
        }
        
        // Create icon
        const icon = document.createElement('span');
        icon.className = 'sidebar-item-icon';
        icon.textContent = '💬';
        
        // Create text with truncation
        const text = document.createElement('span');
        text.className = 'sidebar-item-text';
        text.textContent = book.book_title || book.title;
        text.title = book.book_title || book.title; // Tooltip for full title
        
        // Add click handler
        button.addEventListener('click', () => openChat(bookId));
        
        button.appendChild(icon);
        button.appendChild(text);
        li.appendChild(button);
        
        return li;
    }
    
    /**
     * Open a chat (book) conversation
     * 
     * @param {number} bookId - Book ID to open
     */
    function openChat(bookId) {
        currentChatId = bookId;
        window.selectedBookId = bookId;
        
        // Update active state in sidebar
        updateActiveChat(bookId);
        
        // Load chat content (summaries for this book)
        loadChatContent(bookId);
        
        // Switch to active state if needed
        if (window.LayoutManager) {
            window.LayoutManager.switchToActiveState();
        }
    }
    
    /**
     * Update active chat highlighting in sidebar
     * 
     * @param {number} bookId - Active book ID
     */
    function updateActiveChat(bookId) {
        // Remove active class from all items in all groups
        const allItems = document.querySelectorAll('#chat-history-list .sidebar-item');
        allItems.forEach(item => {
            item.classList.remove('active');
            item.removeAttribute('aria-current');
        });
        
        // Add active class to selected item
        const activeBtn = document.querySelector(`[data-book-id="${bookId}"]`);
        if (activeBtn) {
            activeBtn.classList.add('active');
            activeBtn.setAttribute('aria-current', 'page');
        }
    }
    
    /**
     * Load chat content (summaries) for a book
     * Requirement 6.2: Display session's content when clicked
     * 
     * @param {number} bookId - Book ID
     */
    async function loadChatContent(bookId) {
        try {
            const data = await window.API.getBookSummaries(bookId);
            
            // Display summaries in the conversation area
            displayChatMessages(data.summaries || [], data.book || {});
            
        } catch (error) {
            console.error('Error loading chat content:', error);
            showError('Failed to load conversation');
        }
    }
    
    /**
     * Display chat messages in the conversation area
     * Requirement 6.2: Display session's content in Chat_Area
     * 
     * @param {Array} summaries - Array of summary objects
     * @param {Object} book - Book object with title and details
     */
    function displayChatMessages(summaries, book) {
        // Get the chat content area
        const chatContent = document.getElementById('chat-content');
        const mainContent = document.getElementById('main-content');
        
        if (!chatContent) {
            console.warn('Chat content area not found');
            return;
        }
        
        // Do not clear mainContent (which destroys mindmapContainer).
        // Instead, hide the normal summary elements if they exist.
        const summaryContainer = document.getElementById('summaryContainer');
        if (summaryContainer) {
            summaryContainer.classList.add('hidden');
        }
        const summarizerHeader = document.querySelector('.summarizer-header');
        if (summarizerHeader) {
            summarizerHeader.style.display = 'none';
        }
        
        // Ensure #summarizer is visible so its children like mindmapContainer can be shown
        const summarizerSection = document.getElementById('summarizer');
        if (summarizerSection) {
            summarizerSection.classList.remove('hidden');
        }
        
        // Create conversation area if it doesn't exist
        let conversationArea = document.getElementById('conversationArea');
        if (!conversationArea) {
            conversationArea = document.createElement('div');
            conversationArea.id = 'conversationArea';
            conversationArea.className = 'conversation-area';
            // Added min-height to enlarge the summary area as requested
            conversationArea.style.cssText = 'flex: 1; overflow-y: auto; padding: 20px; min-height: 400px; max-height: 60vh; background: #1a1a1a; border: 1px solid #333; border-radius: 8px; margin-bottom: 20px;';
            
            const mindmapContainer = document.getElementById('mindmapContainer');
            if (mindmapContainer && mindmapContainer.parentNode) {
                // Insert above the mindmap
                mindmapContainer.parentNode.insertBefore(conversationArea, mindmapContainer);
            } else if (mainContent) {
                mainContent.appendChild(conversationArea);
            } else {
                chatContent.appendChild(conversationArea);
            }
        }
        
        // Clear conversation area
        conversationArea.innerHTML = '';
        
        // Add book title header
        if (book && book.book_title) {
            const header = document.createElement('div');
            header.className = 'chat-header';
            header.style.cssText = 'padding: 20px 0; border-bottom: 1px solid #2a2a2a; margin-bottom: 20px;';
            header.innerHTML = `
                <h2 style="color: #fff; font-size: 24px; margin: 0;">${escapeHtml(book.book_title)}</h2>
                ${book.author ? `<p style="color: #999; margin: 5px 0 0 0;">by ${escapeHtml(book.author)}</p>` : ''}
            `;
            conversationArea.appendChild(header);
        }
        
        // Add each summary as a message
        if (summaries.length === 0) {
            const emptyMessage = document.createElement('div');
            emptyMessage.className = 'message message-empty';
            emptyMessage.style.cssText = 'text-align: center; color: #999; padding: 40px 20px;';
            emptyMessage.textContent = 'No summaries yet for this book.';
            conversationArea.appendChild(emptyMessage);
            
            // Hide contextual actions bar when no summaries (Task 8 - Requirement 8.5)
            const contextualActionsBar = document.getElementById('contextual-actions-bar');
            if (contextualActionsBar) {
                contextualActionsBar.classList.add('hidden');
            }
        } else {
            summaries.forEach(summary => {
                const messageDiv = document.createElement('div');
                messageDiv.className = 'message message-assistant';
                messageDiv.style.cssText = 'background: #2a2a2a; border-radius: 8px; padding: 16px; margin-bottom: 16px;';
                messageDiv.innerHTML = `
                    <div class="message-header" style="color: #e50914; font-weight: 600; margin-bottom: 8px;">Summary</div>
                    <div class="message-content" style="color: #fff; line-height: 1.6; white-space: pre-wrap;">${escapeHtml(summary.summary_text)}</div>
                    <div class="message-meta" style="color: #999; font-size: 12px; margin-top: 8px;">${formatDate(summary.created_at)}</div>
                `;
                conversationArea.appendChild(messageDiv);
            });
            
            // Show contextual actions bar when summaries are present (Task 8 - Requirement 8.5)
            const contextualActionsBar = document.getElementById('contextual-actions-bar');
            if (contextualActionsBar) {
                contextualActionsBar.classList.remove('hidden');
            }

            const latestSummary = summaries[summaries.length - 1];
            
            // Set globally for other features (Quiz, Mindmap)
            if (latestSummary) {
                window.currentSummaryId = latestSummary.summary_id || latestSummary.id || null;
            }

            // 10.2 — Re-render mindmap for the most recent summary's stored mindmap data.
            // Requirement 9.3: When a past summary is loaded, MindMap module SHALL re-render
            // the mindmap for that summary's stored mindmap_data.
            // 10.3 — MindMap.render() handles null/empty data with a placeholder.
            if (window.MindMap && typeof window.MindMap.render === 'function') {
                window.MindMap.render(latestSummary.mindmap_data || null);
            }
        }
        
        // Scroll to bottom
        conversationArea.scrollTop = conversationArea.scrollHeight;
    }
    
    /**
     * Start a new chat
     * Requirement 6.5: Clear Chat_Area and display empty welcome state
     */
    function startNewChat() {
        currentChatId = null;
        window.selectedBookId = null;
        window.currentSummaryId = null;
        
        // Clear active state in all history groups
        const allItems = document.querySelectorAll('#chat-history-list .sidebar-item');
        allItems.forEach(item => {
            item.classList.remove('active');
            item.removeAttribute('aria-current');
        });
        
        // Clear chat content and show welcome state
        const mainContent = document.getElementById('main-content');
        const contextualActionsBar = document.getElementById('contextual-actions-bar');
        
        // Clear main content safely without destroying DOM structure
        const conversationArea = document.getElementById('conversationArea');
        if (conversationArea) {
            conversationArea.innerHTML = '';
            conversationArea.style.display = 'none';
        }
        
        // Reset summarizer section
        const summarizerSection = document.getElementById('summarizer');
        if (summarizerSection) {
            summarizerSection.classList.remove('hidden');
        }
        
        // Hide summary specific blocks
        const summaryContainer = document.getElementById('summaryContainer');
        if (summaryContainer) {
            summaryContainer.classList.add('hidden');
            const summaryDiv = document.getElementById('summary');
            if (summaryDiv) summaryDiv.innerHTML = '';
        }
        
        const mindmapContainer = document.getElementById('mindmapContainer');
        if (mindmapContainer) {
            mindmapContainer.classList.add('hidden');
            const mindmapCanvas = document.getElementById('mindmapCanvas');
            if (mindmapCanvas) mindmapCanvas.innerHTML = '';
        }
        
        // Hide contextual actions bar (Task 8 - Requirement 8.5)
        if (contextualActionsBar) {
            contextualActionsBar.classList.add('hidden');
        }
        
        // Switch to empty state if LayoutManager is available
        if (window.LayoutManager && typeof window.LayoutManager.switchToEmptyState === 'function') {
            window.LayoutManager.switchToEmptyState();
        }
        
        // Focus on input if available
        if (window.UnifiedInput && typeof window.UnifiedInput.focus === 'function') {
            window.UnifiedInput.focus();
        }
    }
    
    /**
     * Add a new chat to the sidebar
     * 
     * @param {Object} book - New book object
     */
    function addChatToHistory(book) {
        // Hide placeholder if visible
        const placeholder = document.getElementById('history-placeholder');
        if (placeholder) {
            placeholder.style.display = 'none';
        }
        
        // Add to "Today" group
        const historyToday = document.getElementById('history-today');
        const todayList = historyToday ? historyToday.querySelector('.sidebar-list') : null;
        
        if (todayList) {
            // Create and prepend new item (newest first)
            const item = createChatHistoryItem(book);
            todayList.insertBefore(item, todayList.firstChild);
            
            // Show the Today group
            historyToday.style.display = 'block';
        }
        
        // Set as current chat
        const bookId = book.book_id || book.id;
        currentChatId = bookId;
        updateActiveChat(bookId);
    }
    
    /**
     * Show error message
     * 
     * @param {string} message - Error message
     */
    function showError(message) {
        if (typeof window.showToast === 'function') {
            window.showToast(message, 'error');
        } else {
            console.error(message);
        }
    }
    
    /**
     * Escape HTML to prevent XSS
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
     * Format date for display
     * 
     * @param {string} dateString - ISO date string
     * @returns {string} Formatted date
     */
    function formatDate(dateString) {
        const date = new Date(dateString);
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMs / 3600000);
        const diffDays = Math.floor(diffMs / 86400000);
        
        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins} min ago`;
        if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
        if (diffDays < 7) return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
        
        return date.toLocaleDateString();
    }
    
    /**
     * Refresh chat history
     */
    function refreshChatHistory() {
        loadChatHistory();
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initChatHistory);
    } else {
        initChatHistory();
    }
    
    // Listen for bookCreated event: refresh sidebar so the new book appears
    document.addEventListener('bookCreated', (e) => {
        refreshChatHistory();
        // Set the new book as the active chat if bookId is provided
        if (e.detail && e.detail.bookId) {
            currentChatId = e.detail.bookId;
        }
    });
    
    // Export public API
    window.ChatHistory = {
        init: initChatHistory,
        refresh: refreshChatHistory,
        openChat: openChat,
        startNewChat: startNewChat,
        addChat: addChatToHistory,
        getCurrentChatId: () => currentChatId
    };
    
    // Make startNewChat globally accessible for the button
    window.startNewChat = startNewChat;
    
})();
