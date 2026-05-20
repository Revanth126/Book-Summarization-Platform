/**
 * Sidebar JavaScript Module
 * Task 7.1 - Create sidebar.js for sidebar interactions
 * 
 * Provides sidebar functionality for the ChatGPT-style UI:
 * - Toggle sidebar collapse/expand
 * - Select sidebar items with active state management
 * - Load categories and tags dynamically
 * - Handle filter selection and state management
 * - Integrate with existing book filtering system
 * 
 * Requirements: 3.5, 3.6, 3.7, 7.5
 */

(function() {
    'use strict';
    
    // Sidebar state management
    const sidebarState = {
        isCollapsed: false,
        activeView: 'all', // 'all', 'favorites', 'recent'
        activeCategory: null,
        activeTags: [],
        initialized: false
    };
    
    /**
     * Initialize sidebar functionality
     * Called when DOM is ready
     */
    function initSidebar() {
        if (sidebarState.initialized) {
            return;
        }
        
        // Set up toggle button
        const toggleBtn = document.getElementById('sidebarToggle');
        if (toggleBtn) {
            toggleBtn.addEventListener('click', toggleSidebar);
        }
        
        // Set up mobile hamburger button (Task 10.2 - Requirement 9.3, 9.4)
        const mobileHamburger = document.getElementById('mobileHamburger');
        if (mobileHamburger) {
            mobileHamburger.addEventListener('click', toggleMobileSidebar);
        }
        
        // Set up mobile overlay click to close sidebar (Task 10.2 - Requirement 9.4)
        const mobileOverlay = document.getElementById('mobileOverlay');
        if (mobileOverlay) {
            mobileOverlay.addEventListener('click', closeMobileSidebar);
        }
        
        // Set up Escape key to close mobile sidebar (Task 10.2 - Requirement 9.4)
        document.addEventListener('keydown', handleEscapeKey);
        
        // Restore sidebar state from localStorage
        restoreSidebarState();
        
        // Load dynamic content
        loadSidebarCategories();
        loadSidebarTags();
        
        // Set up mobile overlay
        setupMobileOverlay();
        
        // Handle window resize
        handleResponsiveBehavior();
        
        sidebarState.initialized = true;
    }
    
    /**
     * Toggle sidebar collapse/expand
     * Task 3.1: ChatGPT/Netflix UI Cleanup
     * Requirements: 1.5, 2.5, 10.1, 10.2
     */
    function toggleSidebar() {
        const sidebar = document.getElementById('sidebar');
        const toggleBtn = document.getElementById('sidebarToggle');
        
        if (!sidebar) {
            return;
        }
        
        // Toggle collapsed state
        sidebarState.isCollapsed = !sidebarState.isCollapsed;
        sidebar.classList.toggle('sidebar-collapsed', sidebarState.isCollapsed);
        
        // Update aria-expanded attribute for accessibility
        if (toggleBtn) {
            toggleBtn.setAttribute('aria-expanded', !sidebarState.isCollapsed);
        }
        
        // Save state to localStorage (Requirement 10.1)
        saveSidebarState();
        
        // Notify LayoutManager of sidebar state change (Task 7.2)
        adjustMainContentArea();
    }
    
    /**
     * Toggle mobile sidebar overlay
     * Task 10.2: Mobile hamburger overlay
     * Requirement 9.3, 9.4
     */
    function toggleMobileSidebar() {
        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('mobileOverlay');
        const hamburger = document.getElementById('mobileHamburger');
        
        if (!sidebar || !overlay) {
            return;
        }
        
        // Toggle sidebar and overlay
        const isOpen = sidebar.classList.contains('sidebar-open') || sidebar.classList.contains('mobile-active');
        
        if (isOpen) {
            closeMobileSidebar();
        } else {
            openMobileSidebar();
        }
    }
    
    /**
     * Open mobile sidebar as overlay
     * Task 10.2: Requirement 9.4
     */
    function openMobileSidebar() {
        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('mobileOverlay');
        const hamburger = document.getElementById('mobileHamburger');
        
        if (!sidebar || !overlay) {
            return;
        }
        
        // Add active classes
        sidebar.classList.add('sidebar-open', 'mobile-active');
        overlay.classList.add('active');
        
        // Update hamburger button state
        if (hamburger) {
            hamburger.setAttribute('aria-expanded', 'true');
            hamburger.classList.add('active');
        }
        
        // Prevent body scroll when sidebar is open
        document.body.style.overflow = 'hidden';
    }
    
    /**
     * Close mobile sidebar overlay
     * Task 10.2: Requirement 9.4
     */
    function closeMobileSidebar() {
        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('mobileOverlay');
        const hamburger = document.getElementById('mobileHamburger');
        
        if (!sidebar || !overlay) {
            return;
        }
        
        // Remove active classes
        sidebar.classList.remove('sidebar-open', 'mobile-active');
        overlay.classList.remove('active');
        
        // Update hamburger button state
        if (hamburger) {
            hamburger.setAttribute('aria-expanded', 'false');
            hamburger.classList.remove('active');
        }
        
        // Restore body scroll
        document.body.style.overflow = '';
    }
    
    /**
     * Handle Escape key to close mobile sidebar
     * Task 10.2: Requirement 9.4
     */
    function handleEscapeKey(event) {
        if (event.key === 'Escape' || event.keyCode === 27) {
            const sidebar = document.getElementById('sidebar');
            if (sidebar && (sidebar.classList.contains('sidebar-open') || sidebar.classList.contains('mobile-active'))) {
                closeMobileSidebar();
            }
        }
    }
    
    /**
     * Select sidebar item and update active state
     * Requirement: 3.5, 3.6, 3.7
     * 
     * @param {HTMLElement} itemElement - The sidebar item element
     * @param {string} section - The section type ('library', 'category', 'tag')
     */
    function selectSidebarItem(itemElement, section) {
        if (!itemElement) {
            return;
        }
        
        // Remove active state from all items in the same section
        const sectionElement = itemElement.closest('.sidebar-section');
        if (sectionElement) {
            sectionElement.querySelectorAll('.sidebar-item').forEach(item => {
                item.classList.remove('active');
                const btn = item.querySelector('.sidebar-item-btn');
                if (btn) {
                    btn.removeAttribute('aria-current');
                }
            });
        }
        
        // Add active state to selected item
        const parentItem = itemElement.closest('.sidebar-item');
        if (parentItem) {
            parentItem.classList.add('active');
            const btn = parentItem.querySelector('.sidebar-item-btn');
            if (btn) {
                btn.setAttribute('aria-current', 'page');
            }
        }
    }
    
    /**
     * Load categories into sidebar dynamically
     * Requirement: 3.2, 3.5
     */
    function loadSidebarCategories() {
        // Categories are currently hardcoded in HTML
        // This function can be enhanced to load from server if needed
        
        // For now, just ensure click handlers are set up
        const categoryItems = document.querySelectorAll('.sidebar-section:nth-child(2) .sidebar-item-btn');
        categoryItems.forEach(btn => {
            btn.addEventListener('click', function(e) {
                const item = e.target.closest('.sidebar-item');
                selectSidebarItem(item, 'category');
            });
        });
    }
    
    /**
     * Load tags into sidebar dynamically
     * Requirement: 3.3, 3.6
     */
    function loadSidebarTags() {
        const tagsList = document.getElementById('tagsList');
        if (!tagsList) {
            return;
        }
        
        // Get books data from global scope if available
        const books = window.books || [];
        
        // Extract unique tags from books
        const allTags = new Set();
        books.forEach(book => {
            if (book.tags) {
                const tags = typeof book.tags === 'string' 
                    ? book.tags.split(',') 
                    : book.tags;
                tags.forEach(tag => {
                    const trimmedTag = tag.trim();
                    if (trimmedTag) {
                        allTags.add(trimmedTag);
                    }
                });
            }
        });
        
        // Render tags
        if (allTags.size === 0) {
            tagsList.innerHTML = `
                <li class="sidebar-item sidebar-item-placeholder" role="listitem">
                    <span class="sidebar-text-muted">No tags yet</span>
                </li>
            `;
        } else {
            tagsList.innerHTML = Array.from(allTags).sort().map(tag => `
                <li class="sidebar-item" role="listitem">
                    <button class="sidebar-item-btn" 
                            onclick="Sidebar.filterByTag('${escapeHtml(tag)}')" 
                            aria-label="Filter by ${escapeHtml(tag)}">
                        <span class="sidebar-icon">🏷️</span>
                        <span class="sidebar-text">${escapeHtml(tag)}</span>
                    </button>
                </li>
            `).join('');
        }
    }
    
    /**
     * Filter library by view (all, favorites, recent)
     * Requirement: 3.5, 7.5
     * 
     * @param {string} view - The view type ('all', 'favorites', 'recent')
     * @param {Event} event - The click event
     */
    function filterLibrary(view, event) {
        // Update state
        sidebarState.activeView = view;
        sidebarState.activeCategory = null;
        sidebarState.activeTags = [];
        
        // Update active state in UI
        if (event && event.target) {
            const item = event.target.closest('.sidebar-item');
            selectSidebarItem(item, 'library');
        }
        
        // Clear other filters
        clearCategoryFilter();
        clearTagFilter();
        
        // Apply filter based on view
        applyLibraryFilter(view);
        
        // Save state
        saveSidebarState();
    }
    
    /**
     * Filter by category
     * Requirement: 3.5, 7.5
     * 
     * @param {string} category - The category name
     * @param {Event} event - The click event
     */
    function filterByCategory(category, event) {
        // Update state
        sidebarState.activeCategory = category;
        sidebarState.activeView = null;
        
        // Update active state in UI
        if (event && event.target) {
            const item = event.target.closest('.sidebar-item');
            selectSidebarItem(item, 'category');
        }
        
        // Update the main category filter dropdown
        const categoryFilter = document.getElementById('categoryFilter');
        if (categoryFilter) {
            categoryFilter.value = category;
        }
        
        // Trigger book rendering
        if (typeof window.renderBooks === 'function') {
            window.renderBooks();
        }
        
        // Scroll to books section
        scrollToBooksSection();
        
        // Save state
        saveSidebarState();
    }
    
    /**
     * Filter by tag
     * Requirement: 3.6, 7.5
     * 
     * @param {string} tag - The tag name
     * @param {Event} event - The click event
     */
    function filterByTag(tag, event) {
        // Update state
        sidebarState.activeTags = [tag];
        sidebarState.activeView = null;
        sidebarState.activeCategory = null;
        
        // Update active state in UI
        if (event && event.target) {
            const item = event.target.closest('.sidebar-item');
            selectSidebarItem(item, 'tag');
        }
        
        // Update the search input to filter by tag
        const bookSearch = document.getElementById('bookSearch');
        if (bookSearch) {
            bookSearch.value = tag;
        }
        
        // Trigger book rendering
        if (typeof window.renderBooks === 'function') {
            window.renderBooks();
        }
        
        // Scroll to books section
        scrollToBooksSection();
        
        // Save state
        saveSidebarState();
    }
    
    /**
     * Apply library filter based on view
     * 
     * @param {string} view - The view type
     */
    function applyLibraryFilter(view) {
        // This integrates with the existing filtering system
        // The actual filtering logic is in the main renderBooks function
        
        switch (view) {
            case 'all':
                // Show all books - clear all filters
                clearAllFilters();
                break;
                
            case 'favorites':
                // Filter to show only favorite books
                // This would require a favorites flag in the book data
                if (typeof window.renderBooks === 'function') {
                    window.renderBooks();
                }
                break;
                
            case 'recent':
                // Sort by most recent
                const sortDropdown = document.getElementById('sortBooks');
                if (sortDropdown) {
                    sortDropdown.value = 'date-desc';
                }
                if (typeof window.renderBooks === 'function') {
                    window.renderBooks();
                }
                break;
        }
        
        // Scroll to books section
        scrollToBooksSection();
    }
    
    /**
     * Clear category filter
     */
    function clearCategoryFilter() {
        const categoryFilter = document.getElementById('categoryFilter');
        if (categoryFilter) {
            categoryFilter.value = '';
        }
    }
    
    /**
     * Clear tag filter
     */
    function clearTagFilter() {
        const bookSearch = document.getElementById('bookSearch');
        if (bookSearch) {
            bookSearch.value = '';
        }
    }
    
    /**
     * Clear all filters
     */
    function clearAllFilters() {
        clearCategoryFilter();
        clearTagFilter();
        
        // Reset sidebar state
        sidebarState.activeView = 'all';
        sidebarState.activeCategory = null;
        sidebarState.activeTags = [];
        
        // Update active state in sidebar
        const allBooksItem = document.querySelector('.sidebar-section:first-child .sidebar-item:first-child');
        if (allBooksItem) {
            selectSidebarItem(allBooksItem, 'library');
        }
        
        // Note: renderBooks() is called by the main clearFilters function
    }
    
    /**
     * Scroll to books section smoothly
     */
    function scrollToBooksSection() {
        const booksSection = document.getElementById('books-section-title');
        if (booksSection) {
            booksSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }
    
    /**
     * Scroll to add book section
     */
    function scrollToAddBook() {
        const addBookSection = document.getElementById('add-book');
        if (addBookSection) {
            addBookSection.scrollIntoView({ behavior: 'smooth' });
            // Focus on the title input after scrolling
            setTimeout(() => {
                const titleInput = document.getElementById('newBookTitle');
                if (titleInput) {
                    titleInput.focus();
                }
            }, 500);
        }
    }
    
    /**
     * Open settings (placeholder)
     */
    function openSettings() {
        // TODO: Implement settings modal or redirect to settings page
        if (typeof window.showToast === 'function') {
            window.showToast('Settings functionality coming soon!', 'info');
        } else {
            alert('Settings functionality coming soon!');
        }
    }
    
    /**
     * Save sidebar state to localStorage
     * Task 3.1: Persist collapsed state (Requirement 10.1)
     */
    function saveSidebarState() {
        try {
            localStorage.setItem('sidebar_collapsed', JSON.stringify(sidebarState.isCollapsed));
        } catch (e) {
            console.warn('Failed to save sidebar state:', e);
        }
    }
    
    /**
     * Restore sidebar state from localStorage
     * Task 3.1: Restore collapsed state on page load (Requirement 10.2)
     */
    function restoreSidebarState() {
        try {
            const saved = localStorage.getItem('sidebar_collapsed');
            if (saved !== null) {
                const isCollapsed = JSON.parse(saved);
                
                // Restore collapsed state
                if (isCollapsed) {
                    sidebarState.isCollapsed = true;
                    const sidebar = document.getElementById('sidebar');
                    const toggleBtn = document.getElementById('sidebarToggle');
                    
                    if (sidebar) {
                        sidebar.classList.add('sidebar-collapsed');
                    }
                    
                    if (toggleBtn) {
                        toggleBtn.setAttribute('aria-expanded', 'false');
                    }
                }
            }
        } catch (e) {
            console.warn('Failed to restore sidebar state:', e);
        }
    }
    
    /**
     * Adjust main content area based on sidebar state
     * Task 4.2: Expands main content when sidebar is collapsed, reduces when expanded
     */
    function adjustMainContentArea() {
        const mainContent = document.querySelector('.dashboard');
        const chatInput = document.querySelector('.chat-input-container');
        
        if (mainContent) {
            mainContent.classList.toggle('sidebar-collapsed', sidebarState.isCollapsed);
        }
        
        if (chatInput) {
            chatInput.classList.toggle('sidebar-collapsed', sidebarState.isCollapsed);
        }
        
        // Notify LayoutManager to adjust layout for sidebar state
        if (window.LayoutManager && typeof window.LayoutManager.adjustForSidebarState === 'function') {
            window.LayoutManager.adjustForSidebarState(sidebarState.isCollapsed);
        }
    }
    
    /**
     * Setup mobile overlay for sidebar
     */
    function setupMobileOverlay() {
        const overlay = document.querySelector('.mobile-overlay');
        if (overlay) {
            overlay.addEventListener('click', function() {
                if (window.innerWidth <= 768) {
                    const sidebar = document.querySelector('.chatgpt-sidebar');
                    if (sidebar && sidebar.classList.contains('sidebar-open')) {
                        sidebar.classList.remove('sidebar-open');
                        overlay.classList.remove('active');
                        document.body.style.overflow = '';
                    }
                }
            });
        }
    }
    
    /**
     * Handle responsive behavior
     */
    function handleResponsiveBehavior() {
        let resizeTimer;
        
        window.addEventListener('resize', function() {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(function() {
                const sidebar = document.querySelector('.chatgpt-sidebar');
                const overlay = document.querySelector('.mobile-overlay');
                
                // On desktop, ensure sidebar is not in mobile mode
                if (window.innerWidth > 768) {
                    if (sidebar) {
                        sidebar.classList.remove('sidebar-open');
                    }
                    if (overlay) {
                        overlay.classList.remove('active');
                    }
                    document.body.style.overflow = '';
                }
            }, 250);
        });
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
     * Get current sidebar state
     * 
     * @returns {Object} Current sidebar state
     */
    function getState() {
        return { ...sidebarState };
    }
    
    /**
     * Refresh sidebar content (categories and tags)
     */
    function refresh() {
        loadSidebarCategories();
        loadSidebarTags();
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initSidebar);
    } else {
        initSidebar();
    }
    
    // Export public API
    window.Sidebar = {
        init: initSidebar,
        toggle: toggleSidebar,
        toggleMobile: toggleMobileSidebar,
        openMobile: openMobileSidebar,
        closeMobile: closeMobileSidebar,
        selectItem: selectSidebarItem,
        filterLibrary: filterLibrary,
        filterByCategory: filterByCategory,
        filterByTag: filterByTag,
        scrollToAddBook: scrollToAddBook,
        openSettings: openSettings,
        refresh: refresh,
        getState: getState,
        clearAllFilters: clearAllFilters
    };
    
    // Also export individual functions for backward compatibility with existing HTML
    window.toggleSidebar = toggleSidebar;
    window.toggleMobileSidebar = toggleMobileSidebar;
    window.filterLibrary = filterLibrary;
    window.filterByCategory = filterByCategory;
    window.filterByTag = filterByTag;
    window.scrollToAddBook = scrollToAddBook;
    window.openSettings = openSettings;
    
})();
