/**
 * Mindmap Layout Manager
 * Task 15.2 - US-033: Different Mindmap Layouts
 * 
 * Supports 5 layout types:
 * - Radial (default): Circular layout with root at center
 * - Tree (vertical): Top-down hierarchical tree
 * - Tree (horizontal): Left-to-right hierarchical tree
 * - Force-directed: Physics-based force simulation
 * - Circular: Nodes arranged in concentric circles
 */

class MindmapLayoutManager {
    constructor() {
        this.currentLayout = 'radial';
        this.svg = null;
        this.root = null;
        this.data = null;
        this.width = 0;
        this.height = 0;
        this.colors = null;
        this.simulation = null; // For force-directed layout
    }

    /**
     * Initialize the layout manager with data and colors
     */
    init(data, colors, width, height) {
        this.data = data;
        this.colors = colors;
        this.width = width;
        this.height = height;
        this.root = d3.hierarchy(data);
    }

    /**
     * Render mindmap with specified layout
     */
    render(layout, svg) {
        this.currentLayout = layout;
        this.svg = svg;

        // Stop any running simulation
        if (this.simulation) {
            this.simulation.stop();
        }

        // Clear previous content
        svg.selectAll("*").remove();

        // Create main group
        const g = svg.append("g");

        // Render based on layout type
        switch (layout) {
            case 'radial':
                this.renderRadial(g);
                break;
            case 'tree-vertical':
                this.renderTreeVertical(g);
                break;
            case 'tree-horizontal':
                this.renderTreeHorizontal(g);
                break;
            case 'force-directed':
                this.renderForceDirected(g);
                break;
            case 'circular':
                this.renderCircular(g);
                break;
            default:
                this.renderRadial(g);
        }

        return g;
    }

    /**
     * Radial layout (default) - circular with root at center
     */
    renderRadial(g) {
        g.attr("transform", `translate(${this.width / 2},${this.height / 2})`);

        // Safeguard radius calculation so it's never negative
        const radius = Math.max(10, Math.min(this.width || 500, this.height || 500) / 2 - 100);

        const tree = d3.tree()
            .size([2 * Math.PI, radius])
            .separation((a, b) => (a.parent == b.parent ? 1 : 2) / a.depth);

        tree(this.root);

        // Draw links
        g.append("g")
            .selectAll("path")
            .data(this.root.links())
            .join("path")
            .attr("class", "mindmap-link")
            .attr("d", d3.linkRadial()
                .angle(d => d.x)
                .radius(d => d.y))
            .style("fill", "none")
            .style("stroke", this.colors.links)
            .style("stroke-width", "1.5px");

        // Draw nodes
        const node = g.append("g")
            .selectAll("g")
            .data(this.root.descendants())
            .join("g")
            .attr("class", "node")
            .attr("data-id", d => d.data.name)
            .attr("transform", d => `
                rotate(${d.x * 180 / Math.PI - 90})
                translate(${d.y},0)
            `);

        this.addNodeCircles(node);
        this.addNodeLabels(node, d => d.x < Math.PI === !d.children ? 6 : -6,
            d => d.x < Math.PI === !d.children ? "start" : "end",
            d => d.x >= Math.PI ? "rotate(180)" : null);
    }

    /**
     * Tree vertical layout - top to bottom
     */
    renderTreeVertical(g) {
        const margin = 50;
        g.attr("transform", `translate(${this.width / 2},${margin})`);

        const validW = Math.max(50, this.width - margin * 2);
        const validH = Math.max(50, this.height - margin * 2);

        const tree = d3.tree()
            .size([validW, validH]);

        tree(this.root);

        // Adjust positions to be vertical
        this.root.descendants().forEach(d => {
            const temp = d.x;
            d.x = temp - this.width / 2 + margin;
            d.y = d.y;
        });

        // Draw links
        g.append("g")
            .selectAll("path")
            .data(this.root.links())
            .join("path")
            .attr("class", "mindmap-link")
            .attr("d", d3.linkVertical()
                .x(d => d.x)
                .y(d => d.y))
            .style("fill", "none")
            .style("stroke", this.colors.links)
            .style("stroke-width", "1.5px");

        // Draw nodes
        const node = g.append("g")
            .selectAll("g")
            .data(this.root.descendants())
            .join("g")
            .attr("class", "node")
            .attr("data-id", d => d.data.name)
            .attr("transform", d => `translate(${d.x},${d.y})`);

        this.addNodeCircles(node);
        this.addNodeLabels(node, 10, "start", null);
    }

    /**
     * Tree horizontal layout - left to right
     */
    renderTreeHorizontal(g) {
        const margin = 50;
        g.attr("transform", `translate(${margin},${this.height / 2})`);

        const validH = Math.max(50, this.height - margin * 2);
        const validW = Math.max(50, this.width - margin * 2);

        const tree = d3.tree()
            .size([validH, validW]);

        tree(this.root);

        // Adjust positions to be horizontal
        this.root.descendants().forEach(d => {
            const temp = d.x;
            d.x = d.y;
            d.y = temp - this.height / 2 + margin;
        });

        // Draw links
        g.append("g")
            .selectAll("path")
            .data(this.root.links())
            .join("path")
            .attr("class", "mindmap-link")
            .attr("d", d3.linkHorizontal()
                .x(d => d.x)
                .y(d => d.y))
            .style("fill", "none")
            .style("stroke", this.colors.links)
            .style("stroke-width", "1.5px");

        // Draw nodes
        const node = g.append("g")
            .selectAll("g")
            .data(this.root.descendants())
            .join("g")
            .attr("class", "node")
            .attr("data-id", d => d.data.name)
            .attr("transform", d => `translate(${d.x},${d.y})`);

        this.addNodeCircles(node);
        this.addNodeLabels(node, 10, "start", null);
    }

    /**
     * Force-directed layout - physics simulation
     */
    renderForceDirected(g) {
        g.attr("transform", `translate(0,0)`);

        // Convert hierarchy to nodes and links for force simulation
        const nodes = this.root.descendants().map(d => ({
            ...d,
            x: this.width / 2,
            y: this.height / 2
        }));

        const links = this.root.links().map(d => ({
            source: d.source,
            target: d.target
        }));

        // Create force simulation
        this.simulation = d3.forceSimulation(nodes)
            .force("link", d3.forceLink(links)
                .id(d => d.id)
                .distance(80)
                .strength(1))
            .force("charge", d3.forceManyBody()
                .strength(-300))
            .force("center", d3.forceCenter(this.width / 2, this.height / 2))
            .force("collision", d3.forceCollide().radius(30));

        // Draw links
        const link = g.append("g")
            .selectAll("line")
            .data(links)
            .join("line")
            .attr("class", "mindmap-link")
            .style("stroke", this.colors.links)
            .style("stroke-width", "1.5px");

        // Draw nodes
        const node = g.append("g")
            .selectAll("g")
            .data(nodes)
            .join("g")
            .attr("class", "node")
            .attr("data-id", d => d.data.name)
            .call(d3.drag()
                .on("start", (event, d) => {
                    if (!event.active) this.simulation.alphaTarget(0.3).restart();
                    d.fx = d.x;
                    d.fy = d.y;
                })
                .on("drag", (event, d) => {
                    d.fx = event.x;
                    d.fy = event.y;
                })
                .on("end", (event, d) => {
                    if (!event.active) this.simulation.alphaTarget(0);
                    d.fx = null;
                    d.fy = null;
                }));

        this.addNodeCircles(node);
        this.addNodeLabels(node, 10, "start", null);

        // Update positions on each tick
        this.simulation.on("tick", () => {
            link
                .attr("x1", d => d.source.x)
                .attr("y1", d => d.source.y)
                .attr("x2", d => d.target.x)
                .attr("y2", d => d.target.y);

            node.attr("transform", d => `translate(${d.x},${d.y})`);
        });
    }

    /**
     * Circular layout - concentric circles by depth
     */
    renderCircular(g) {
        g.attr("transform", `translate(${this.width / 2},${this.height / 2})`);

        const maxDepth = this.root.height;
        const radiusStep = Math.min(this.width, this.height) / 2 / (maxDepth + 1);

        // Group nodes by depth
        const nodesByDepth = {};
        this.root.descendants().forEach(d => {
            if (!nodesByDepth[d.depth]) {
                nodesByDepth[d.depth] = [];
            }
            nodesByDepth[d.depth].push(d);
        });

        // Position nodes in circles
        Object.keys(nodesByDepth).forEach(depth => {
            const nodes = nodesByDepth[depth];
            const radius = (parseInt(depth) + 1) * radiusStep;
            const angleStep = (2 * Math.PI) / nodes.length;

            nodes.forEach((node, i) => {
                const angle = i * angleStep;
                node.x = Math.cos(angle) * radius;
                node.y = Math.sin(angle) * radius;
            });
        });

        // Draw links
        g.append("g")
            .selectAll("line")
            .data(this.root.links())
            .join("line")
            .attr("class", "mindmap-link")
            .attr("x1", d => d.source.x)
            .attr("y1", d => d.source.y)
            .attr("x2", d => d.target.x)
            .attr("y2", d => d.target.y)
            .style("stroke", this.colors.links)
            .style("stroke-width", "1.5px");

        // Draw nodes
        const node = g.append("g")
            .selectAll("g")
            .data(this.root.descendants())
            .join("g")
            .attr("class", "node")
            .attr("data-id", d => d.data.name)
            .attr("transform", d => `translate(${d.x},${d.y})`);

        this.addNodeCircles(node);
        this.addNodeLabels(node, 10, "middle", null);
    }

    /**
     * Add circles to nodes
     */
    addNodeCircles(node) {
        node.append("circle")
            .attr("class", "mindmap-node")
            .attr("r", d => d.depth === 0 ? 8 : 5)
            .style("fill", this.colors.nodes)
            .style("stroke", this.colors.nodeStroke)
            .style("stroke-width", "2px")
            .style("cursor", "pointer")
            .on("mouseover", (event, d) => {
                d3.select(event.currentTarget).style("fill", this.colors.nodeHover);
            })
            .on("mouseout", (event, d) => {
                d3.select(event.currentTarget).style("fill", this.colors.nodes);
            });
    }

    /**
     * Add labels to nodes
     */
    addNodeLabels(node, xOffset, anchor, rotation) {
        const text = node.append("text")
            .attr("class", "mindmap-text")
            .attr("dy", "0.31em")
            .attr("x", typeof xOffset === 'function' ? xOffset : () => xOffset)
            .attr("text-anchor", typeof anchor === 'function' ? anchor : () => anchor)
            .text(d => d.data.name)
            .style("fill", this.colors.text)
            .style("font-size", "12px")
            .style("pointer-events", "none");

        if (rotation) {
            text.attr("transform", rotation);
        }

        // Add text stroke for better readability
        text.clone(true).lower()
            .style("stroke", this.colors.textStroke)
            .style("stroke-width", "3px");
    }

    /**
     * Transition between layouts with animation
     */
    transitionTo(newLayout, svg) {
        // For now, just re-render with the new layout
        // In a more advanced implementation, we could animate the transition
        return this.render(newLayout, svg);
    }
}

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = MindmapLayoutManager;
}
