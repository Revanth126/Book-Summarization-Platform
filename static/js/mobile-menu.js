/**
 * Mobile Menu Handler - Task 9.1 (US-018)
 * Handles hamburger menu toggle and mobile navigation
 */

(function() {
    'use strict';
    
    // Initialize mobile menu when DOM is ready
    document.addEventListener('DOMContentLoaded', function() {
        initMobileMenu();
    });
    
    function initMobileMenu() {
        const hamburger = document.querySelector('.hamburger-menu');
        const navMenu = document.querySelector('.nav-menu');
        const mobileOverlay = document.querySelector('.mobile-overlay');
        const navLinks = document.querySelectorAll('.nav-menu a');
        
        if (!hamburger || !navMenu || !mobileOverlay) {
            return; // Elements not found, exit
        }
        
        // Toggle menu on hamburger click
        hamburger.addEventListener('click', function() {
            toggleMenu();
        });
        
        // Close menu on overlay click
        mobileOverlay.addEventListener('click', function() {
            closeMenu();
        });
        
        // Close menu when a nav link is clicked
        navLinks.forEach(function(link) {
            link.addEventListener('click', function() {
                closeMenu();
            });
        });
        
        // Close menu on Escape key
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape' && navMenu.classList.contains('active')) {
                closeMenu();
            }
        });
        
        // Handle window resize - close menu if resizing to desktop
        let resizeTimer;
        window.addEventListener('resize', function() {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(function() {
                if (window.innerWidth > 767 && navMenu.classList.contains('active')) {
                    closeMenu();
                }
            }, 250);
        });
    }
    
    function toggleMenu() {
        const hamburger = document.querySelector('.hamburger-menu');
        const navMenu = document.querySelector('.nav-menu');
        const mobileOverlay = document.querySelector('.mobile-overlay');
        
        const isActive = navMenu.classList.contains('active');
        
        if (isActive) {
            closeMenu();
        } else {
            openMenu();
        }
    }
    
    function openMenu() {
        const hamburger = document.querySelector('.hamburger-menu');
        const navMenu = document.querySelector('.nav-menu');
        const mobileOverlay = document.querySelector('.mobile-overlay');
        
        hamburger.classList.add('active');
        navMenu.classList.add('active');
        mobileOverlay.classList.add('active');
        hamburger.setAttribute('aria-expanded', 'true');
        
        // Prevent body scroll when menu is open
        document.body.style.overflow = 'hidden';
        
        // Focus first menu item for accessibility
        const firstLink = navMenu.querySelector('a');
        if (firstLink) {
            setTimeout(function() {
                firstLink.focus();
            }, 300);
        }
    }
    
    function closeMenu() {
        const hamburger = document.querySelector('.hamburger-menu');
        const navMenu = document.querySelector('.nav-menu');
        const mobileOverlay = document.querySelector('.mobile-overlay');
        
        hamburger.classList.remove('active');
        navMenu.classList.remove('active');
        mobileOverlay.classList.remove('active');
        hamburger.setAttribute('aria-expanded', 'false');
        
        // Restore body scroll
        document.body.style.overflow = '';
    }
    
    // Export functions for external use if needed
    window.MobileMenu = {
        open: openMenu,
        close: closeMenu,
        toggle: toggleMenu
    };
})();
