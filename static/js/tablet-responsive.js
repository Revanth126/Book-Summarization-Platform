/**
 * Tablet Responsive Features
 * Task 9.2 - US-019: Tablet Optimization
 * 
 * Features:
 * - Side-by-side summary and mindmap view for tablets
 * - Touch gestures for mindmap (pinch-to-zoom, pan)
 * - Responsive layout adjustments
 * - Orientation change handling
 */

class TabletResponsive {
    constructor() {
        this.isTablet = false;
        this.isLandscape = false;
        this.touchStartDistance = 0;
        this.currentScale = 1;
        this.currentTranslateX = 0;
        this.currentTranslateY = 0;
        this.isPinching = false;
        this.isPanning = false;
        this.lastTouchX = 0;
        this.lastTouchY = 0;
        
        this.init();
    }

    /**
     * Initialize tablet responsive features
     */
    init() {
        this.detectTablet();
        this.setupOrientationListener();
        this.setupSideBySideView();
        this.setupTouchGestures();
        
        // Re-check on window resize
        window.addEventListener('resize', () => {
            this.detectTablet();
            this.handleOrientationChange();
        });
    }

    /**
     * Detect if device is a tablet
     */
    detectTablet() {
        const width = window.innerWidth;
        const wasTablet = this.isTablet;
        this.isTablet = width >= 768 && width <= 1024;
        this.isLandscape = window.innerWidth > window.innerHeight;
        
        // If tablet status changed, update layout
        if (wasTablet !== this.isTablet) {
            this.updateLayout();
        }
        
        return this.isTablet;
    }

    /**
     * Setup orientation change listener
     */
    setupOrientationListener() {
        window.addEventListener('orientationchange', () => {
            setTimeout(() => {
                this.handleOrientationChange();
            }, 100);
        });
    }

    /**
     * Handle orientation changes
     */
    handleOrientationChange() {
        this.isLandscape = window.innerWidth > window.innerHeight;
        this.updateLayout();
        
        // Reset mindmap zoom on orientation change
        this.resetMindmapTransform();
    }

    /**
     * Setup side-by-side view for summary and mindmap
     */
    setupSideBySideView() {
        // Check if both summary and mindmap containers exist
        const summaryContainer = document.getElementById('summaryContainer');
        const mindmapContainer = document.getElementById('mindmapContainer');
        
        if (!summaryContainer || !mindmapContainer) {
            return;
        }

        // Create wrapper if it doesn't exist
        let wrapper = document.querySelector('.summary-mindmap-wrapper');
        if (!wrapper && this.isTablet) {
            wrapper = document.createElement('div');
            wrapper.className = 'summary-mindmap-wrapper';
            
            // Insert wrapper before summary container
            const parent = summaryContainer.parentNode;
            parent.insertBefore(wrapper, summaryContainer);
            
            // Move both containers into wrapper
            wrapper.appendChild(summaryContainer);
            wrapper.appendChild(mindmapContainer);
        }
    }

    /**
     * Update layout based on device and orientation
     */
    updateLayout() {
        const summaryContainer = document.getElementById('summaryContainer');
        const mindmapContainer = document.getElementById('mindmapContainer');
        const wrapper = document.querySelector('.summary-mindmap-wrapper');
        
        if (!summaryContainer || !mindmapContainer) {
            return;
        }

        if (this.isTablet) {
            // Enable side-by-side view on tablets
            if (!wrapper) {
                this.setupSideBySideView();
            }
            
            // Adjust layout based on orientation
            if (wrapper) {
                if (this.isLandscape) {
                    // Landscape: side-by-side (45% / 55%)
                    wrapper.style.display = 'grid';
                    wrapper.style.gridTemplateColumns = '45% 55%';
                } else if (window.innerWidth > 850) {
                    // Portrait on larger tablets: side-by-side (50% / 50%)
                    wrapper.style.display = 'grid';
                    wrapper.style.gridTemplateColumns = '1fr 1fr';
                } else {
                    // Portrait on smaller tablets: stacked
                    wrapper.style.display = 'grid';
                    wrapper.style.gridTemplateColumns = '1fr';
                }
            }
        } else {
            // Remove wrapper on non-tablet devices
            if (wrapper) {
                const parent = wrapper.parentNode;
                parent.insertBefore(summaryContainer, wrapper);
                parent.insertBefore(mindmapContainer, wrapper);
                wrapper.remove();
            }
        }
    }

    /**
     * Setup touch gestures for mindmap
     */
    setupTouchGestures() {
        const mindmapCanvas = document.getElementById('mindmapCanvas');
        if (!mindmapCanvas) {
            return;
        }

        // Pinch-to-zoom gesture
        mindmapCanvas.addEventListener('touchstart', (e) => {
            if (e.touches.length === 2) {
                // Two fingers - pinch gesture
                this.isPinching = true;
                this.touchStartDistance = this.getTouchDistance(e.touches);
                e.preventDefault();
            } else if (e.touches.length === 1) {
                // One finger - pan gesture
                this.isPanning = true;
                this.lastTouchX = e.touches[0].clientX;
                this.lastTouchY = e.touches[0].clientY;
            }
        }, { passive: false });

        mindmapCanvas.addEventListener('touchmove', (e) => {
            if (this.isPinching && e.touches.length === 2) {
                // Handle pinch-to-zoom
                const currentDistance = this.getTouchDistance(e.touches);
                const scale = currentDistance / this.touchStartDistance;
                this.applyZoom(scale);
                e.preventDefault();
            } else if (this.isPanning && e.touches.length === 1) {
                // Handle pan
                const deltaX = e.touches[0].clientX - this.lastTouchX;
                const deltaY = e.touches[0].clientY - this.lastTouchY;
                this.applyPan(deltaX, deltaY);
                this.lastTouchX = e.touches[0].clientX;
                this.lastTouchY = e.touches[0].clientY;
                e.preventDefault();
            }
        }, { passive: false });

        mindmapCanvas.addEventListener('touchend', (e) => {
            if (e.touches.length < 2) {
                this.isPinching = false;
            }
            if (e.touches.length === 0) {
                this.isPanning = false;
            }
        });

        // Add double-tap to reset zoom
        let lastTap = 0;
        mindmapCanvas.addEventListener('touchend', (e) => {
            const currentTime = new Date().getTime();
            const tapLength = currentTime - lastTap;
            if (tapLength < 300 && tapLength > 0) {
                // Double tap detected
                this.resetMindmapTransform();
                e.preventDefault();
            }
            lastTap = currentTime;
        });

        // Add touch hint for first-time users
        this.addTouchHint(mindmapCanvas);
    }

    /**
     * Calculate distance between two touch points
     */
    getTouchDistance(touches) {
        const dx = touches[0].clientX - touches[1].clientX;
        const dy = touches[0].clientY - touches[1].clientY;
        return Math.sqrt(dx * dx + dy * dy);
    }

    /**
     * Apply zoom to mindmap
     */
    applyZoom(scaleFactor) {
        const mindmapCanvas = document.getElementById('mindmapCanvas');
        if (!mindmapCanvas) return;

        const svg = mindmapCanvas.querySelector('svg');
        if (!svg) return;

        const g = svg.querySelector('g');
        if (!g) return;

        // Calculate new scale (limit between 0.5x and 3x)
        let newScale = this.currentScale * scaleFactor;
        newScale = Math.max(0.5, Math.min(3, newScale));

        // Apply transform
        g.setAttribute('transform', 
            `translate(${this.currentTranslateX}, ${this.currentTranslateY}) scale(${newScale})`
        );

        this.currentScale = newScale;
    }

    /**
     * Apply pan to mindmap
     */
    applyPan(deltaX, deltaY) {
        const mindmapCanvas = document.getElementById('mindmapCanvas');
        if (!mindmapCanvas) return;

        const svg = mindmapCanvas.querySelector('svg');
        if (!svg) return;

        const g = svg.querySelector('g');
        if (!g) return;

        // Update translation
        this.currentTranslateX += deltaX;
        this.currentTranslateY += deltaY;

        // Apply transform
        g.setAttribute('transform', 
            `translate(${this.currentTranslateX}, ${this.currentTranslateY}) scale(${this.currentScale})`
        );
    }

    /**
     * Reset mindmap transform
     */
    resetMindmapTransform() {
        const mindmapCanvas = document.getElementById('mindmapCanvas');
        if (!mindmapCanvas) return;

        const svg = mindmapCanvas.querySelector('svg');
        if (!svg) return;

        const g = svg.querySelector('g');
        if (!g) return;

        // Reset to default
        this.currentScale = 1;
        this.currentTranslateX = 0;
        this.currentTranslateY = 0;

        // Apply transform with smooth transition
        g.style.transition = 'transform 0.3s ease';
        g.setAttribute('transform', 'translate(0, 0) scale(1)');
        
        setTimeout(() => {
            g.style.transition = '';
        }, 300);
    }

    /**
     * Add touch hint for first-time users
     */
    addTouchHint(container) {
        if (!this.isTablet) return;

        // Check if hint was already shown
        const hintShown = localStorage.getItem('mindmap-touch-hint-shown');
        if (hintShown) return;

        // Create hint element
        const hint = document.createElement('div');
        hint.className = 'mindmap-touch-hint';
        hint.textContent = '👆 Use pinch to zoom, drag to pan, double-tap to reset';
        hint.style.opacity = '1';
        
        container.style.position = 'relative';
        container.appendChild(hint);

        // Hide hint after 5 seconds
        setTimeout(() => {
            hint.style.opacity = '0';
            setTimeout(() => {
                hint.remove();
                localStorage.setItem('mindmap-touch-hint-shown', 'true');
            }, 300);
        }, 5000);
    }

    /**
     * Show/hide side-by-side view based on content visibility
     */
    updateSideBySideVisibility() {
        const summaryContainer = document.getElementById('summaryContainer');
        const mindmapContainer = document.getElementById('mindmapContainer');
        const wrapper = document.querySelector('.summary-mindmap-wrapper');
        
        if (!summaryContainer || !mindmapContainer || !wrapper) {
            return;
        }

        const summaryVisible = !summaryContainer.classList.contains('hidden');
        const mindmapVisible = !mindmapContainer.classList.contains('hidden');

        // Only show wrapper if both are visible and on tablet
        if (this.isTablet && summaryVisible && mindmapVisible) {
            wrapper.style.display = 'grid';
        } else {
            wrapper.style.display = 'block';
        }
    }
}

// Initialize tablet responsive features when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        window.tabletResponsive = new TabletResponsive();
    });
} else {
    window.tabletResponsive = new TabletResponsive();
}

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = TabletResponsive;
}
