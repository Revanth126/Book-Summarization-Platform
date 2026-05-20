/**
 * Layout Manager JavaScript Module
 * Task 3.2 - Create layoutManager.js module
 * 
 * Manages the centered layout system for the simplified UI:
 * - Toggle between empty state (vertically centered) and active state (bottom positioned)
 * - Adjust layout based on sidebar state (collapsed/expanded)
 * - Handle smooth layout transitions
 * - Coordinate with conversation state changes
 * 
 * Requirements: 3.1, 3.2, 3.3, 3.4
 */

(function() {
    'use strict';
    
    // Layout state management
    const layoutState = {
        isEmpty: true,
        sidebarCollapsed: false,
        initialized: false
    };
    
    // Cached DOM elements
    let elements = {
        dashboardContent: null,
        conversationArea: null,
        unifiedInputContainer: null,
        sidebar: null
    };
    
    /**
     * Initialize layout manager
     * Called when DOM is ready
     */
    function initLayoutManager() {
        if (layoutState.initialized) {
            return;
        }
        
        // Cache DOM elements
        cacheElements();
        
        // Check if elements exist
        if (!elements.dashboardContent) {
            console.warn('Layout Manager: dashboard-content element not found');
            return;
        }
        
        // Detect initial state based on conversation content
        detectInitialState();
        
        // Apply initial layout
        applyLayout();
        
        // Listen for sidebar state changes
        observeSidebarChanges();
        
        // Listen for first submission to switch to active state (Requirement 3.1)
        listenForFirstSubmit();
        
        // Handle window resize
        handleWindowResize();
        
        layoutState.initialized = true;
    }
    
    /**
     * Cache DOM elements for performance
     */
    function cacheElements() {
        elements.dashboardContent = document.getElementById('main-content') || 
                                   document.querySelector('.dashboard-content');
        elements.conversationArea = document.getElementById('conversationArea') || 
                                   document.querySelector('.conversation-area');
        elements.unifiedInputContainer = document.getElementById('unifiedInputContainer') || 
                                        document.querySelector('.unified-input-container');
        elements.sidebar = document.querySelector('.chatgpt-sidebar');
    }
    
    /**
     * Detect initial state based on conversation content
     */
    function detectInitialState() {
        // Check if conversation area has messages
        if (elements.conversationArea) {
            const hasMessages = elements.conversationArea.children.length > 0 &&
                               !elements.conversationArea.classList.contains('hidden');
            layoutState.isEmpty = !hasMessages;
        }
        
        // Check sidebar state
        if (elements.sidebar) {
            layoutState.sidebarCollapsed = elements.sidebar.classList.contains('sidebar-collapsed');
        }
    }
    
    /**
     * Switch to empty state (vertically centered input)
     * Requirement: 3.3 - Center input vertically when conversation is empty
     */
    function switchToEmptyState() {
        if (!elements.dashboardContent) {
            return;
        }
        
        // Update state
        layoutState.isEmpty = true;
        
        // Apply empty state classes
        elements.dashboardContent.classList.remove('active-state');
        elements.dashboardContent.classList.add('empty-state');
        
        // Hide conversation area
        if (elements.conversationArea) {
            elements.conversationArea.style.display = 'none';
        }
        
        // Announce state change to screen readers
        announceStateChange('Empty state: Input centered');
    }
    
    /**
     * Switch to active state (bottom positioned input)
     * Requirement: 3.4 - Position input at bottom when messages exist
     */
    function switchToActiveState() {
        if (!elements.dashboardContent) {
            return;
        }
        
        // Update state
        layoutState.isEmpty = false;
        
        // Apply active state classes
        elements.dashboardContent.classList.remove('empty-state');
        elements.dashboardContent.classList.add('active-state');
        
        // Show conversation area
        if (elements.conversationArea) {
            elements.conversationArea.style.display = 'block';
        }
        
        // Announce state change to screen readers
        announceStateChange('Active state: Messages displayed');
    }
    
    /**
     * Adjust layout based on sidebar state
     * Requirements: 3.1, 3.2 - Maintain centering and max-width with sidebar changes
     * 
     * @param {boolean} isCollapsed - Whether sidebar is collapsed
     */
    function adjustForSidebarState(isCollapsed) {
        // Update state
        layoutState.sidebarCollapsed = isCollapsed;
        
        // The CSS handles the layout adjustments automatically
        // This function is here for future enhancements if needed
        
        // Apply layout to ensure consistency
        applyLayout();
    }
    
    /**
     * Apply current layout based on state
     */
    function applyLayout() {
        if (layoutState.isEmpty) {
            switchToEmptyState();
        } else {
            switchToActiveState();
        }
    }
    
    /**
     * Listen for the first unifiedInputSubmit event and switch to active state
     * Task 7.1 - Requirement 3.1
     */
    function listenForFirstSubmit() {
        function onFirstSubmit() {
            if (layoutState.isEmpty) {
                switchToActiveState();
            }
            document.removeEventListener('unifiedInputSubmit', onFirstSubmit);
        }
        document.addEventListener('unifiedInputSubmit', onFirstSubmit);
    }

    /**
     * Observe sidebar changes using MutationObserver
     */
    function observeSidebarChanges() {
        if (!elements.sidebar) {
            return;
        }
        
        // Create observer to watch for class changes on sidebar
        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                if (mutation.type === 'attributes' && mutation.attributeName === 'class') {
                    const isCollapsed = elements.sidebar.classList.contains('sidebar-collapsed');
                    if (isCollapsed !== layoutState.sidebarCollapsed) {
                        adjustForSidebarState(isCollapsed);
                    }
                }
            });
        });
        
        // Start observing
        observer.observe(elements.sidebar, {
            attributes: true,
            attributeFilter: ['class']
        });
    }
    
    /**
     * Handle window resize events
     */
    function handleWindowResize() {
        let resizeTimer;
        
        window.addEventListener('resize', function() {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(function() {
                // Re-apply layout on resize to ensure proper positioning
                applyLayout();
            }, 150);
        });
    }
    
    /**
     * Announce state change to screen readers
     * 
     * @param {string} message - Message to announce
     */
    function announceStateChange(message) {
        // Create or update live region for screen reader announcements
        let liveRegion = document.getElementById('layout-live-region');
        
        if (!liveRegion) {
            liveRegion = document.createElement('div');
            liveRegion.id = 'layout-live-region';
            liveRegion.setAttribute('role', 'status');
            liveRegion.setAttribute('aria-live', 'polite');
            liveRegion.setAttribute('aria-atomic', 'true');
            liveRegion.style.position = 'absolute';
            liveRegion.style.left = '-10000px';
            liveRegion.style.width = '1px';
            liveRegion.style.height = '1px';
            liveRegion.style.overflow = 'hidden';
            document.body.appendChild(liveRegion);
        }
        
        // Update message
        liveRegion.textContent = message;
    }
    
    /**
     * Check if layout is in empty state
     * 
     * @returns {boolean} True if in empty state
     */
    function isEmptyState() {
        return layoutState.isEmpty;
    }
    
    /**
     * Check if layout is in active state
     * 
     * @returns {boolean} True if in active state
     */
    function isActiveState() {
        return !layoutState.isEmpty;
    }
    
    /**
     * Get current layout state
     * 
     * @returns {Object} Current layout state
     */
    function getState() {
        return { ...layoutState };
    }
    
    /**
     * Force refresh of cached elements
     * Useful if DOM structure changes dynamically
     */
    function refreshElements() {
        cacheElements();
        detectInitialState();
        applyLayout();
    }
    
    /**
     * Manually set layout state
     * 
     * @param {boolean} isEmpty - Whether layout should be in empty state
     */
    function setState(isEmpty) {
        if (isEmpty) {
            switchToEmptyState();
        } else {
            switchToActiveState();
        }
    }
    
    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initLayoutManager);
    } else {
        initLayoutManager();
    }
    
    // Export public API
    window.LayoutManager = {
        init: initLayoutManager,
        switchToEmptyState: switchToEmptyState,
        switchToActiveState: switchToActiveState,
        adjustForSidebarState: adjustForSidebarState,
        isEmptyState: isEmptyState,
        isActiveState: isActiveState,
        getState: getState,
        refreshElements: refreshElements,
        setState: setState
    };
    
})();
