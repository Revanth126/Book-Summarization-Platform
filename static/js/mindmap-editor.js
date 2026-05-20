/**
 * Mindmap Editor
 * Task 15.3 - US-034: Edit Mindmap Nodes
 * 
 * Features:
 * - Double-click to edit node text
 * - Drag-and-drop for repositioning
 * - Add/delete nodes
 * - Connect/disconnect nodes
 * - Undo/redo (up to 10 actions)
 * - Save edited mindmap to database
 */

class MindmapEditor {
    constructor(layoutManager) {
        this.layoutManager = layoutManager;
        this.editMode = false;
        this.undoStack = [];
        this.redoStack = [];
        this.maxHistorySize = 10;
        this.selectedNode = null;
        this.summaryId = null;
        this.isDirty = false; // Track if changes need saving
    }

    /**
     * Initialize editor with summary ID
     */
    init(summaryId) {
        this.summaryId = summaryId;
        this.setupEventListeners();
    }

    /**
     * Enable edit mode
     */
    enableEditMode() {
        this.editMode = true;
        this.updateUI();
    }

    /**
     * Disable edit mode
     */
    disableEditMode() {
        this.editMode = false;
        this.selectedNode = null;
        this.updateUI();
    }

    /**
     * Toggle edit mode
     */
    toggleEditMode() {
        if (this.editMode) {
            this.disableEditMode();
        } else {
            this.enableEditMode();
        }
    }

    /**
     * Setup event listeners for edit controls
     */
    setupEventListeners() {
        // Edit mode toggle button
        const editBtn = document.getElementById('mindmap-edit-btn');
        if (editBtn) {
            editBtn.addEventListener('click', () => this.toggleEditMode());
        }

        // Add node button
        const addBtn = document.getElementById('mindmap-add-node-btn');
        if (addBtn) {
            addBtn.addEventListener('click', () => this.addNode());
        }

        // Delete node button
        const deleteBtn = document.getElementById('mindmap-delete-node-btn');
        if (deleteBtn) {
            deleteBtn.addEventListener('click', () => this.deleteNode());
        }

        // Undo button
        const undoBtn = document.getElementById('mindmap-undo-btn');
        if (undoBtn) {
            undoBtn.addEventListener('click', () => this.undo());
        }

        // Redo button
        const redoBtn = document.getElementById('mindmap-redo-btn');
        if (redoBtn) {
            redoBtn.addEventListener('click', () => this.redo());
        }

        // Save button
        const saveBtn = document.getElementById('mindmap-save-btn');
        if (saveBtn) {
            saveBtn.addEventListener('click', () => this.save());
        }
    }

    /**
     * Enable node interactions for editing
     */
    enableNodeInteractions(nodeSelection) {
        if (!this.editMode) return;

        const self = this;

        // Double-click to edit text
        nodeSelection.on('dblclick', function(event, d) {
            event.stopPropagation();
            self.editNodeText(d, this);
        });

        // Single click to select
        nodeSelection.on('click', function(event, d) {
            event.stopPropagation();
            self.selectNode(d, this);
        });

        // Make nodes draggable
        nodeSelection.call(d3.drag()
            .on('start', (event, d) => self.dragStart(event, d))
            .on('drag', (event, d) => self.drag(event, d))
            .on('end', (event, d) => self.dragEnd(event, d))
        );
    }

    /**
     * Edit node text with inline editor
     */
    editNodeText(nodeData, nodeElement) {
        if (!this.editMode) return;

        const textElement = d3.select(nodeElement).select('text');
        const currentText = nodeData.data.name;

        // Create input element
        const foreignObject = d3.select(nodeElement)
            .append('foreignObject')
            .attr('x', -60)
            .attr('y', -15)
            .attr('width', 120)
            .attr('height', 30);

        const input = foreignObject
            .append('xhtml:input')
            .attr('type', 'text')
            .attr('value', currentText)
            .style('width', '100%')
            .style('background', '#333')
            .style('color', '#fff')
            .style('border', '1px solid #e50914')
            .style('padding', '4px')
            .style('font-size', '12px')
            .style('text-align', 'center');

        // Focus and select text
        input.node().focus();
        input.node().select();

        // Save on Enter or blur
        const saveEdit = () => {
            const newText = input.node().value.trim();
            if (newText && newText !== currentText) {
                this.saveState();
                nodeData.data.name = newText;
                textElement.text(newText);
                this.isDirty = true;
                this.updateUI();
            }
            foreignObject.remove();
        };

        input.on('keydown', (event) => {
            if (event.key === 'Enter') {
                saveEdit();
            } else if (event.key === 'Escape') {
                foreignObject.remove();
            }
        });

        input.on('blur', saveEdit);
    }

    /**
     * Select a node
     */
    selectNode(nodeData, nodeElement) {
        // Deselect previous node
        if (this.selectedNode) {
            d3.select(this.selectedNode).select('circle')
                .style('stroke', this.layoutManager.colors.nodeStroke)
                .style('stroke-width', '2px');
        }

        // Select new node
        this.selectedNode = nodeElement;
        d3.select(nodeElement).select('circle')
            .style('stroke', '#e50914')
            .style('stroke-width', '3px');

        this.updateUI();
    }

    /**
     * Drag start handler
     */
    dragStart(event, d) {
        if (!this.editMode) return;
        d.fx = d.x;
        d.fy = d.y;
    }

    /**
     * Drag handler
     */
    drag(event, d) {
        if (!this.editMode) return;
        d.fx = event.x;
        d.fy = event.y;
        
        // Update node position
        d3.select(event.sourceEvent.target.parentNode)
            .attr('transform', `translate(${d.fx},${d.fy})`);
        
        // Update connected links
        this.updateLinks(d);
    }

    /**
     * Drag end handler
     */
    dragEnd(event, d) {
        if (!this.editMode) return;
        this.saveState();
        this.isDirty = true;
        this.updateUI();
    }

    /**
     * Update links connected to a node
     */
    updateLinks(node) {
        const svg = this.layoutManager.svg;
        
        if (!svg) return;
        
        // Update links where this node is source or target
        svg.selectAll('.mindmap-link').each(function(d) {
            if (d && d.source === node) {
                const linkElement = d3.select(this);
                if (linkElement.node().tagName === 'path') {
                    // For path elements (radial, tree layouts), we'd need to recalculate the path
                    // For now, we'll just update line elements
                } else if (linkElement.node().tagName === 'line') {
                    linkElement
                        .attr('x1', node.fx || node.x)
                        .attr('y1', node.fy || node.y);
                }
            }
            if (d && d.target === node) {
                const linkElement = d3.select(this);
                if (linkElement.node().tagName === 'line') {
                    linkElement
                        .attr('x2', node.fx || node.x)
                        .attr('y2', node.fy || node.y);
                }
            }
        });
    }

    /**
     * Add a new node as child of selected node
     */
    addNode() {
        if (!this.editMode || !this.selectedNode) {
            alert('Please select a parent node first');
            return;
        }

        this.saveState();

        // Get selected node data
        const selectedData = d3.select(this.selectedNode).datum();

        // Create new node
        const newNode = {
            name: 'New Node',
            children: []
        };

        // Add to selected node's children
        if (!selectedData.data.children) {
            selectedData.data.children = [];
        }
        selectedData.data.children.push(newNode);

        // Re-render mindmap
        this.layoutManager.render(this.layoutManager.currentLayout, this.layoutManager.svg);
        
        // Re-enable node interactions
        this.enableNodeInteractions(this.layoutManager.svg.selectAll('g.node'));

        this.isDirty = true;
        this.updateUI();
    }

    /**
     * Delete selected node
     */
    deleteNode() {
        if (!this.editMode || !this.selectedNode) {
            alert('Please select a node to delete');
            return;
        }

        const selectedData = d3.select(this.selectedNode).datum();

        // Don't allow deleting root node
        if (selectedData.depth === 0) {
            alert('Cannot delete root node');
            return;
        }

        if (!confirm('Are you sure you want to delete this node and all its children?')) {
            return;
        }

        this.saveState();

        // Find and remove node from parent's children
        const parent = selectedData.parent;
        if (parent && parent.data.children) {
            const index = parent.data.children.indexOf(selectedData.data);
            if (index > -1) {
                parent.data.children.splice(index, 1);
            }
        }

        // Clear selection
        this.selectedNode = null;

        // Re-render mindmap
        this.layoutManager.render(this.layoutManager.currentLayout, this.layoutManager.svg);
        
        // Re-enable node interactions
        this.enableNodeInteractions(this.layoutManager.svg.selectAll('g.node'));

        this.isDirty = true;
        this.updateUI();
    }

    /**
     * Save current state to undo stack
     */
    saveState() {
        // Deep clone the current data
        const state = JSON.parse(JSON.stringify(this.layoutManager.data));
        
        this.undoStack.push(state);
        
        // Limit stack size
        if (this.undoStack.length > this.maxHistorySize) {
            this.undoStack.shift();
        }
        
        // Clear redo stack when new action is performed
        this.redoStack = [];
        
        this.updateUI();
    }

    /**
     * Undo last action
     */
    undo() {
        if (this.undoStack.length === 0) return;

        // Save current state to redo stack
        const currentState = JSON.parse(JSON.stringify(this.layoutManager.data));
        this.redoStack.push(currentState);

        // Restore previous state
        const previousState = this.undoStack.pop();
        this.layoutManager.data = previousState;
        this.layoutManager.root = d3.hierarchy(previousState);

        // Re-render mindmap
        this.layoutManager.render(this.layoutManager.currentLayout, this.layoutManager.svg);
        
        // Re-enable node interactions
        this.enableNodeInteractions(this.layoutManager.svg.selectAll('g.node'));

        this.isDirty = true;
        this.updateUI();
    }

    /**
     * Redo last undone action
     */
    redo() {
        if (this.redoStack.length === 0) return;

        // Save current state to undo stack
        const currentState = JSON.parse(JSON.stringify(this.layoutManager.data));
        this.undoStack.push(currentState);

        // Restore next state
        const nextState = this.redoStack.pop();
        this.layoutManager.data = nextState;
        this.layoutManager.root = d3.hierarchy(nextState);

        // Re-render mindmap
        this.layoutManager.render(this.layoutManager.currentLayout, this.layoutManager.svg);
        this.enableNodeInteractions(this.layoutManager.svg.selectAll('g.node'));

        this.isDirty = true;
        this.updateUI();
    }

    /**
     * Save edited mindmap to database
     */
    async save() {
        if (!this.summaryId) {
            alert('No summary ID available');
            return;
        }

        try {
            const response = await fetch(`/mindmap/${this.summaryId}/save`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    mindmap_data: this.layoutManager.data
                })
            });

            const result = await response.json();

            if (result.success) {
                this.isDirty = false;
                this.updateUI();
                this.showNotification('Mindmap saved successfully', 'success');
            } else {
                this.showNotification('Failed to save mindmap: ' + result.error, 'error');
            }
        } catch (error) {
            console.error('Error saving mindmap:', error);
            this.showNotification('Error saving mindmap', 'error');
        }
    }

    /**
     * Update UI based on editor state
     */
    updateUI() {
        // Update edit mode button
        const editBtn = document.getElementById('mindmap-edit-btn');
        if (editBtn) {
            editBtn.textContent = this.editMode ? '✓ Edit Mode' : '✏️ Edit';
            editBtn.style.background = this.editMode ? '#e50914' : '#333';
        }

        // Update undo/redo buttons
        const undoBtn = document.getElementById('mindmap-undo-btn');
        if (undoBtn) {
            undoBtn.disabled = this.undoStack.length === 0;
            undoBtn.style.opacity = this.undoStack.length === 0 ? '0.5' : '1';
        }

        const redoBtn = document.getElementById('mindmap-redo-btn');
        if (redoBtn) {
            redoBtn.disabled = this.redoStack.length === 0;
            redoBtn.style.opacity = this.redoStack.length === 0 ? '0.5' : '1';
        }

        // Update save button
        const saveBtn = document.getElementById('mindmap-save-btn');
        if (saveBtn) {
            saveBtn.disabled = !this.isDirty;
            saveBtn.style.opacity = this.isDirty ? '1' : '0.5';
            saveBtn.textContent = this.isDirty ? '💾 Save*' : '💾 Save';
        }

        // Update add/delete buttons
        const addBtn = document.getElementById('mindmap-add-node-btn');
        if (addBtn) {
            addBtn.disabled = !this.editMode || !this.selectedNode;
            addBtn.style.opacity = (!this.editMode || !this.selectedNode) ? '0.5' : '1';
        }

        const deleteBtn = document.getElementById('mindmap-delete-node-btn');
        if (deleteBtn) {
            deleteBtn.disabled = !this.editMode || !this.selectedNode;
            deleteBtn.style.opacity = (!this.editMode || !this.selectedNode) ? '0.5' : '1';
        }
    }

    /**
     * Show notification message
     */
    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.textContent = message;
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            background: ${type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#17a2b8'};
            color: white;
            border-radius: 4px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.3);
            z-index: 10000;
            animation: slideIn 0.3s ease-out;
        `;

        document.body.appendChild(notification);

        // Remove after 3 seconds
        setTimeout(() => {
            notification.style.animation = 'slideOut 0.3s ease-out';
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }
}

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = MindmapEditor;
}
