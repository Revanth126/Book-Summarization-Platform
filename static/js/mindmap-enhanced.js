/**
 * Enhanced Mindmap Visualization
 * Task 25.3 - Enhance mindmap visualization
 * 
 * Features:
 * - Zoom and pan controls (US-018, US-019)
 * - Touch gesture support for mobile/tablet (US-018, US-019)
 * - Enhanced node editing functionality (US-034)
 * - Color scheme application (US-032)
 * - Layout transitions (US-033)
 * - Mobile/tablet optimizations
 */

class EnhancedMindmapVisualization {
    constructor() {
        this.svg = null;
        this.g = null;
        this.zoom = null;
        this.layoutManager = null;
        this.editor = null;
        this.width = 0;
        this.height = 0;
        this.isMobile = window.innerWidth <= 768;
        this.isTablet = window.innerWidth > 768 && window.innerWidth <= 1024;
        this.touchStartDistance = 0;
        this.lastTouchCenter = null;
        this.isZooming = false;
        
        // Zoom constraints
        this.minZoom = 0.1;
        this.maxZoom = 5;
        this.initialZoom = 1;
        
        // Touch gesture settings
        this.touchThreshold = 10; // Minimum distance for pan
        this.zoomThreshold = 20; // Minimum distance change for zoom
        
        this.setupEventListeners();
    }

    /**
     * Initialize the enhanced mindmap with data
     */
    init(canvasId, layoutManager, editor) {
        this.layoutManager = layoutManager;
        this.editor = editor;
        
        const canvas = document.getElementById(canvasId);
        if (!canvas) {
            console.error('Canvas element not found:', canvasId);
            return;
        }

        this.width = canvas.offsetWidth;
        this.height = canvas.offsetHeight || 500;

        // Clear previous content
        d3.select(canvas).selectAll("*").remove();

        // Create SVG with zoom behavior
        this.svg = d3.select(canvas)
            .append("svg")
            .attr("width", this.width)
            .attr("height", this.height)
            .style("background", this.layoutManager.colors?.background || '#141414')
            .style("cursor", "grab");

        // Setup zoom behavior
        this.setupZoomBehavior();

        // Create main group for content
        this.g = this.svg.append("g")
            .attr("class", "mindmap-content");

        // Add zoom controls for desktop
        if (!this.isMobile) {
            this.addZoomControls();
        }

        // Setup touch gestures for mobile/tablet
        if (this.isMobile || this.isTablet) {
            this.setupTouchGestures();
        }

        // Setup resize handler
        this.setupResizeHandler();

        return this;
    }

    /**
     * Setup zoom behavior
     */
    setupZoomBehavior() {
        this.zoom = d3.zoom()
            .scaleExtent([this.minZoom, this.maxZoom])
            .on("zoom", (event) => {
                if (this.g) {
                    this.g.attr("transform", event.transform);
                }
                this.updateZoomControls(event.transform.k);
            })
            .on("start", () => {
                this.svg.style("cursor", "grabbing");
            })
            .on("end", () => {
                this.svg.style("cursor", "grab");
            });

        this.svg.call(this.zoom);

        // Disable double-click zoom on mobile to prevent conflicts with editing
        if (this.isMobile) {
            this.svg.on("dblclick.zoom", null);
        }
    }

    /**
     * Add zoom control buttons (desktop only)
     */
    addZoomControls() {
        const controlsContainer = d3.select(this.svg.node().parentNode)
            .append("div")
            .attr("class", "mindmap-zoom-controls")
            .style("position", "absolute")
            .style("top", "10px")
            .style("right", "10px")
            .style("z-index", "1000")
            .style("display", "flex")
            .style("flex-direction", "column")
            .style("gap", "5px");

        // Zoom in button
        controlsContainer.append("button")
            .attr("class", "zoom-btn zoom-in-btn")
            .attr("title", "Zoom In")
            .style("width", "40px")
            .style("height", "40px")
            .style("background", "#333")
            .style("color", "#fff")
            .style("border", "1px solid #555")
            .style("border-radius", "4px")
            .style("cursor", "pointer")
            .style("font-size", "18px")
            .style("display", "flex")
            .style("align-items", "center")
            .style("justify-content", "center")
            .text("+")
            .on("click", () => this.zoomIn());

        // Zoom out button
        controlsContainer.append("button")
            .attr("class", "zoom-btn zoom-out-btn")
            .attr("title", "Zoom Out")
            .style("width", "40px")
            .style("height", "40px")
            .style("background", "#333")
            .style("color", "#fff")
            .style("border", "1px solid #555")
            .style("border-radius", "4px")
            .style("cursor", "pointer")
            .style("font-size", "18px")
            .style("display", "flex")
            .style("align-items", "center")
            .style("justify-content", "center")
            .text("−")
            .on("click", () => this.zoomOut());

        // Reset zoom button
        controlsContainer.append("button")
            .attr("class", "zoom-btn zoom-reset-btn")
            .attr("title", "Reset Zoom")
            .style("width", "40px")
            .style("height", "40px")
            .style("background", "#333")
            .style("color", "#fff")
            .style("border", "1px solid #555")
            .style("border-radius", "4px")
            .style("cursor", "pointer")
            .style("font-size", "12px")
            .style("display", "flex")
            .style("align-items", "center")
            .style("justify-content", "center")
            .text("⌂")
            .on("click", () => this.resetZoom());

        // Fit to screen button
        controlsContainer.append("button")
            .attr("class", "zoom-btn zoom-fit-btn")
            .attr("title", "Fit to Screen")
            .style("width", "40px")
            .style("height", "40px")
            .style("background", "#333")
            .style("color", "#fff")
            .style("border", "1px solid #555")
            .style("border-radius", "4px")
            .style("cursor", "pointer")
            .style("font-size", "12px")
            .style("display", "flex")
            .style("align-items", "center")
            .style("justify-content", "center")
            .text("⊞")
            .on("click", () => this.fitToScreen());
    }

    /**
     * Setup touch gestures for mobile and tablet
     */
    setupTouchGestures() {
        let touches = [];
        let lastTouchTime = 0;

        this.svg.on("touchstart", (event) => {
            event.preventDefault();
            touches = Array.from(event.touches);
            lastTouchTime = Date.now();

            if (touches.length === 2) {
                // Two-finger gesture - prepare for pinch zoom
                this.touchStartDistance = this.getTouchDistance(touches[0], touches[1]);
                this.lastTouchCenter = this.getTouchCenter(touches[0], touches[1]);
                this.isZooming = true;
            } else if (touches.length === 1) {
                this.isZooming = false;
            }
        });

        this.svg.on("touchmove", (event) => {
            event.preventDefault();
            touches = Array.from(event.touches);

            if (touches.length === 2 && this.isZooming) {
                // Handle pinch zoom
                this.handlePinchZoom(touches[0], touches[1]);
            }
        });

        this.svg.on("touchend", (event) => {
            event.preventDefault();
            const touchEndTime = Date.now();
            const touchDuration = touchEndTime - lastTouchTime;

            // Handle double-tap to zoom (only if not in edit mode)
            if (touches.length === 1 && touchDuration < 300 && !this.editor?.editMode) {
                // Check for double tap
                if (this.lastTapTime && (touchEndTime - this.lastTapTime) < 300) {
                    this.handleDoubleTap(touches[0]);
                }
                this.lastTapTime = touchEndTime;
            }

            touches = [];
            this.isZooming = false;
        });
    }

    /**
     * Handle pinch zoom gesture
     */
    handlePinchZoom(touch1, touch2) {
        const currentDistance = this.getTouchDistance(touch1, touch2);
        const currentCenter = this.getTouchCenter(touch1, touch2);

        if (this.touchStartDistance && Math.abs(currentDistance - this.touchStartDistance) > this.zoomThreshold) {
            const scale = currentDistance / this.touchStartDistance;
            const currentTransform = d3.zoomTransform(this.svg.node());
            
            // Calculate new zoom level
            let newScale = currentTransform.k * scale;
            newScale = Math.max(this.minZoom, Math.min(this.maxZoom, newScale));

            // Calculate zoom center in SVG coordinates
            const svgRect = this.svg.node().getBoundingClientRect();
            const centerX = currentCenter.x - svgRect.left;
            const centerY = currentCenter.y - svgRect.top;

            // Apply zoom transform
            const transform = d3.zoomIdentity
                .translate(currentTransform.x, currentTransform.y)
                .scale(newScale);

            this.svg.transition()
                .duration(100)
                .call(this.zoom.transform, transform);

            this.touchStartDistance = currentDistance;
        }
    }

    /**
     * Handle double-tap to zoom
     */
    handleDoubleTap(touch) {
        const currentTransform = d3.zoomTransform(this.svg.node());
        const svgRect = this.svg.node().getBoundingClientRect();
        const x = touch.clientX - svgRect.left;
        const y = touch.clientY - svgRect.top;

        // Toggle between zoom levels
        const targetScale = currentTransform.k > 1 ? 1 : 2;
        
        const transform = d3.zoomIdentity
            .translate(this.width / 2 - x * targetScale, this.height / 2 - y * targetScale)
            .scale(targetScale);

        this.svg.transition()
            .duration(300)
            .call(this.zoom.transform, transform);
    }

    /**
     * Get distance between two touch points
     */
    getTouchDistance(touch1, touch2) {
        const dx = touch1.clientX - touch2.clientX;
        const dy = touch1.clientY - touch2.clientY;
        return Math.sqrt(dx * dx + dy * dy);
    }

    /**
     * Get center point between two touches
     */
    getTouchCenter(touch1, touch2) {
        return {
            x: (touch1.clientX + touch2.clientX) / 2,
            y: (touch1.clientY + touch2.clientY) / 2
        };
    }

    /**
     * Zoom in
     */
    zoomIn() {
        this.svg.transition()
            .duration(300)
            .call(this.zoom.scaleBy, 1.5);
    }

    /**
     * Zoom out
     */
    zoomOut() {
        this.svg.transition()
            .duration(300)
            .call(this.zoom.scaleBy, 1 / 1.5);
    }

    /**
     * Reset zoom to initial level
     */
    resetZoom() {
        this.svg.transition()
            .duration(500)
            .call(this.zoom.transform, d3.zoomIdentity);
    }

    /**
     * Fit mindmap to screen
     */
    fitToScreen() {
        if (!this.g) return;

        try {
            const bounds = this.g.node().getBBox();
            const fullWidth = this.width;
            const fullHeight = this.height;
            const width = bounds.width;
            const height = bounds.height;
            const midX = bounds.x + width / 2;
            const midY = bounds.y + height / 2;

            if (width === 0 || height === 0) return;

            // Calculate scale to fit with padding
            const scale = Math.min(fullWidth / width, fullHeight / height) * 0.8;
            const clampedScale = Math.max(this.minZoom, Math.min(this.maxZoom, scale));

            const transform = d3.zoomIdentity
                .translate(fullWidth / 2 - clampedScale * midX, fullHeight / 2 - clampedScale * midY)
                .scale(clampedScale);

            this.svg.transition()
                .duration(750)
                .call(this.zoom.transform, transform);
        } catch (error) {
            console.warn('Could not fit to screen:', error);
            this.resetZoom();
        }
    }

    /**
     * Update zoom control states
     */
    updateZoomControls(scale) {
        const zoomInBtn = document.querySelector('.zoom-in-btn');
        const zoomOutBtn = document.querySelector('.zoom-out-btn');

        if (zoomInBtn) {
            zoomInBtn.disabled = scale >= this.maxZoom;
            zoomInBtn.style.opacity = scale >= this.maxZoom ? '0.5' : '1';
        }

        if (zoomOutBtn) {
            zoomOutBtn.disabled = scale <= this.minZoom;
            zoomOutBtn.style.opacity = scale <= this.minZoom ? '0.5' : '1';
        }
    }

    /**
     * Render mindmap with enhanced features
     */
    render(data, colors, layout = 'radial') {
        if (!this.g || !this.layoutManager) {
            console.error('Mindmap not properly initialized');
            return;
        }

        // Update colors
        this.layoutManager.colors = colors;
        
        // Apply background color
        this.svg.style("background", colors.background);

        // Initialize layout manager with current data
        this.layoutManager.init(data, colors, this.width, this.height);

        // Clear previous content
        this.g.selectAll("*").remove();

        // Render with layout manager
        const contentGroup = this.layoutManager.render(layout, this.g);

        // Enable enhanced node interactions
        this.enableEnhancedNodeInteractions();

        // Auto-fit on first render for mobile
        if (this.isMobile || this.isTablet) {
            setTimeout(() => this.fitToScreen(), 100);
        }

        return contentGroup;
    }

    /**
     * Enable enhanced node interactions
     */
    enableEnhancedNodeInteractions() {
        const nodes = this.g.selectAll('g.node');

        // Enhanced hover effects
        nodes.selectAll('circle')
            .on('mouseover', (event, d) => {
                if (!this.isMobile) {
                    d3.select(event.currentTarget)
                        .transition()
                        .duration(200)
                        .attr('r', d => (d.depth === 0 ? 12 : 8))
                        .style('filter', 'drop-shadow(0 0 8px rgba(229, 9, 20, 0.8))');
                }
            })
            .on('mouseout', (event, d) => {
                if (!this.isMobile) {
                    d3.select(event.currentTarget)
                        .transition()
                        .duration(200)
                        .attr('r', d => (d.depth === 0 ? 8 : 5))
                        .style('filter', 'none');
                }
            });

        // Enhanced text readability
        nodes.selectAll('text')
            .style('font-size', this.isMobile ? '10px' : '12px')
            .style('font-weight', d => d.depth === 0 ? 'bold' : 'normal');

        // Enable editor interactions if available
        if (this.editor) {
            this.editor.enableNodeInteractions(nodes);
        }

        // Add touch-friendly selection for mobile
        if (this.isMobile || this.isTablet) {
            this.addTouchFriendlySelection(nodes);
        }
    }

    /**
     * Add touch-friendly selection for mobile devices
     */
    addTouchFriendlySelection(nodes) {
        nodes.each(function(d) {
            const node = d3.select(this);
            
            // Add larger invisible touch target
            node.insert('circle', ':first-child')
                .attr('class', 'touch-target')
                .attr('r', 20)
                .style('fill', 'transparent')
                .style('cursor', 'pointer')
                .on('touchstart', (event) => {
                    event.preventDefault();
                    event.stopPropagation();
                    
                    // Highlight selected node
                    nodes.selectAll('circle.mindmap-node')
                        .style('stroke-width', '2px');
                    
                    node.select('circle.mindmap-node')
                        .style('stroke-width', '4px')
                        .style('stroke', '#e50914');
                });
        });
    }

    /**
     * Setup resize handler for responsive behavior
     */
    setupResizeHandler() {
        let resizeTimeout;
        
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimeout);
            resizeTimeout = setTimeout(() => {
                this.handleResize();
            }, 250);
        });
    }

    /**
     * Handle window resize
     */
    handleResize() {
        const canvas = this.svg.node().parentNode;
        const newWidth = canvas.offsetWidth;
        const newHeight = canvas.offsetHeight || 500;

        if (newWidth !== this.width || newHeight !== this.height) {
            this.width = newWidth;
            this.height = newHeight;

            // Update SVG dimensions
            this.svg
                .attr("width", this.width)
                .attr("height", this.height);

            // Update device type flags
            this.isMobile = window.innerWidth <= 768;
            this.isTablet = window.innerWidth > 768 && window.innerWidth <= 1024;

            // Re-render if we have data
            if (this.layoutManager && this.layoutManager.data) {
                this.render(
                    this.layoutManager.data,
                    this.layoutManager.colors,
                    this.layoutManager.currentLayout
                );
            }
        }
    }

    /**
     * Setup global event listeners
     */
    setupEventListeners() {
        // Keyboard shortcuts for zoom (desktop only)
        document.addEventListener('keydown', (event) => {
            if (!this.isMobile && this.svg) {
                if (event.ctrlKey || event.metaKey) {
                    switch (event.key) {
                        case '+':
                        case '=':
                            event.preventDefault();
                            this.zoomIn();
                            break;
                        case '-':
                            event.preventDefault();
                            this.zoomOut();
                            break;
                        case '0':
                            event.preventDefault();
                            this.resetZoom();
                            break;
                    }
                }
            }
        });
    }

    /**
     * Apply color scheme with smooth transition
     */
    applyColorScheme(colors, duration = 300) {
        if (!this.svg || !this.g) return;

        // Update background
        this.svg.transition()
            .duration(duration)
            .style("background", colors.background);

        // Update nodes
        this.g.selectAll('circle.mindmap-node')
            .transition()
            .duration(duration)
            .style('fill', colors.nodes)
            .style('stroke', colors.nodeStroke);

        // Update links
        this.g.selectAll('.mindmap-link')
            .transition()
            .duration(duration)
            .style('stroke', colors.links);

        // Update text
        this.g.selectAll('text.mindmap-text')
            .transition()
            .duration(duration)
            .style('fill', colors.text);

        // Update layout manager colors
        if (this.layoutManager) {
            this.layoutManager.colors = colors;
        }
    }

    /**
     * Transition to new layout with animation
     */
    transitionToLayout(newLayout, duration = 1000) {
        if (!this.layoutManager) return;

        // Store current positions
        const currentNodes = this.g.selectAll('g.node').data();
        const nodePositions = new Map();
        
        currentNodes.forEach(d => {
            const nodeSelection = this.g.select(`g.node[data-id="${d.data.name}"]`);
            if (!nodeSelection.empty()) {
                const transform = nodeSelection.attr('transform');
                if (transform) {
                    nodePositions.set(d.data.name, transform);
                }
            }
        });

        // Render new layout
        this.layoutManager.render(newLayout, this.g);

        // Re-enable interactions
        this.enableEnhancedNodeInteractions();

        // Animate transition (simplified - in a full implementation, 
        // we would interpolate between old and new positions)
        this.g.selectAll('g.node')
            .style('opacity', 0)
            .transition()
            .duration(duration)
            .style('opacity', 1);

        this.g.selectAll('.mindmap-link')
            .style('opacity', 0)
            .transition()
            .duration(duration)
            .style('opacity', 1);
    }

    /**
     * Get current zoom level
     */
    getCurrentZoom() {
        return this.svg ? d3.zoomTransform(this.svg.node()).k : 1;
    }

    /**
     * Set zoom level programmatically
     */
    setZoom(scale, duration = 300) {
        if (!this.svg) return;
        
        const clampedScale = Math.max(this.minZoom, Math.min(this.maxZoom, scale));
        
        this.svg.transition()
            .duration(duration)
            .call(this.zoom.scaleTo, clampedScale);
    }

    /**
     * Destroy the visualization and clean up
     */
    destroy() {
        if (this.svg) {
            this.svg.remove();
        }
        
        // Remove event listeners
        window.removeEventListener('resize', this.handleResize);
        document.removeEventListener('keydown', this.setupEventListeners);
    }
}

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = EnhancedMindmapVisualization;
}

/**
 * window.MindMap — public API for rendering mindmap data.
 *
 * Requirement 9.2: render mindmap data using the D3-based visualization.
 * Requirement 9.3: re-render mindmap for past summaries.
 * Requirement 9.4: display placeholder when mindmap data is null/empty.
 */
window.MindMap = (function () {
    'use strict';

    /**
     * Render mindmap data into the #mindmapCanvas element.
     * If data is null/empty, shows a placeholder message instead.
     *
     * @param {Object|null} data - Mindmap data object (hierarchical nodes)
     */
    function render(data) {
        const mindmapContainer = document.getElementById('mindmapContainer');
        const canvas = document.getElementById('mindmapCanvas');

        if (!canvas) {
            console.warn('MindMap.render: #mindmapCanvas not found');
            return;
        }

        // 10.3 — placeholder when data is null/empty
        if (!data || (typeof data === 'object' && Object.keys(data).length === 0)) {
            if (mindmapContainer) mindmapContainer.classList.remove('hidden');
            canvas.innerHTML = '<p style="color:#999;text-align:center;padding:40px 20px;">No mindmap data available for this summary.</p>';
            return;
        }

        // Delegate to the inline renderMindmap function defined in the dashboard
        // (which initialises EnhancedMindmapVisualization and MindmapLayoutManager).
        if (typeof window.renderMindmap === 'function') {
            if (mindmapContainer) mindmapContainer.classList.remove('hidden');
            window.renderMindmap(data);
        } else {
            // Fallback: clear canvas and show a basic message if renderMindmap is unavailable
            if (mindmapContainer) mindmapContainer.classList.remove('hidden');
            canvas.innerHTML = '<p style="color:#999;text-align:center;padding:40px 20px;">Mindmap renderer not available.</p>';
            console.warn('MindMap.render: window.renderMindmap is not defined');
        }
    }

    return { render };
})();