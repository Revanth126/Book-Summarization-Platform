/**
 * Theme Toggle Functionality - Task 10.1 (US-020)
 * Handles switching between dark and light themes
 */

// Initialize theme on page load
document.addEventListener('DOMContentLoaded', function() {
    initializeTheme();
    setupThemeToggle();
});

/**
 * Initialize theme based on user preference or saved setting
 */
function initializeTheme() {
    // Check if user is logged in by checking if we're on a dashboard page
    const isDashboard = window.location.pathname.includes('dashboard');
    
    if (isDashboard) {
        // Fetch theme from server
        fetch('/api/get-theme')
            .then(response => response.json())
            .then(data => {
                const theme = data.theme || 'dark';
                applyTheme(theme);
            })
            .catch(error => {
                console.error('Error fetching theme:', error);
                // Fallback to localStorage or default
                const savedTheme = localStorage.getItem('theme') || 'dark';
                applyTheme(savedTheme);
            });
    } else {
        // For non-dashboard pages, use localStorage
        const savedTheme = localStorage.getItem('theme') || 'dark';
        applyTheme(savedTheme);
    }
}

/**
 * Apply theme to the page
 * @param {string} theme - 'dark' or 'light'
 */
function applyTheme(theme) {
    const body = document.body;
    const themeToggleBtn = document.getElementById('themeToggle');
    const themeIcon = document.getElementById('themeIcon');
    const themeText = document.getElementById('themeText');
    
    if (theme === 'light') {
        body.classList.add('light-theme');
        if (themeIcon) themeIcon.textContent = '🌙';
        if (themeText) themeText.textContent = 'Dark';
    } else {
        body.classList.remove('light-theme');
        if (themeIcon) themeIcon.textContent = '☀️';
        if (themeText) themeText.textContent = 'Light';
    }
    
    // Store theme preference
    localStorage.setItem('theme', theme);
}

/**
 * Setup theme toggle button event listener
 */
function setupThemeToggle() {
    const themeToggleBtn = document.getElementById('themeToggle');
    
    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', function() {
            toggleTheme();
        });
    }
}

/**
 * Toggle between dark and light themes
 */
function toggleTheme() {
    const body = document.body;
    const currentTheme = body.classList.contains('light-theme') ? 'light' : 'dark';
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    // Apply theme with smooth transition
    applyTheme(newTheme);
    
    // Save to server (if user is logged in)
    saveThemePreference(newTheme);
    
    // Show feedback notification
    showThemeFeedback(newTheme);
}

/**
 * Save theme preference to server
 * @param {string} theme - 'dark' or 'light'
 */
function saveThemePreference(theme) {
    // Check if user is logged in by checking if we're on a dashboard page
    const isDashboard = window.location.pathname.includes('dashboard');
    
    if (isDashboard) {
        fetch('/api/update-theme', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ theme: theme })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                console.log('Theme preference saved to server');
            }
        })
        .catch(error => {
            console.error('Error saving theme preference:', error);
        });
    }
}

/**
 * Show feedback notification when theme changes
 * @param {string} theme - 'dark' or 'light'
 */
function showThemeFeedback(theme) {
    const themeName = theme === 'dark' ? 'Dark' : 'Light';
    
    // Create feedback element if it doesn't exist
    let feedback = document.getElementById('themeFeedback');
    if (!feedback) {
        feedback = document.createElement('div');
        feedback.id = 'themeFeedback';
        feedback.className = 'theme-feedback';
        document.body.appendChild(feedback);
    }
    
    feedback.textContent = `${themeName} theme activated`;
    feedback.classList.add('show');
    
    // Hide after 2 seconds
    setTimeout(() => {
        feedback.classList.remove('show');
    }, 2000);
}

/**
 * Get current theme
 * @returns {string} 'dark' or 'light'
 */
function getCurrentTheme() {
    return document.body.classList.contains('light-theme') ? 'light' : 'dark';
}

// Export functions for use in other scripts
window.themeToggle = {
    initialize: initializeTheme,
    toggle: toggleTheme,
    apply: applyTheme,
    getCurrent: getCurrentTheme
};
