/**
 * API Module - Centralized API calls for the AI Summarizer app
 * Provides window.API with all backend endpoint wrappers
 */

(function () {
    'use strict';

    function getCsrf() {
        const meta = document.querySelector('meta[name="csrf-token"]');
        return meta ? meta.getAttribute('content') : '';
    }

    async function apiFetch(url, options) {
        options = options || {};
        const csrf = getCsrf();
        const headers = Object.assign({
            'Content-Type': 'application/json',
            'X-CSRFToken': csrf
        }, options.headers || {});

        const response = await fetch(url, Object.assign({
            credentials: 'same-origin'
        }, options, { headers: headers }));

        if (!response.ok) {
            const data = await response.json().catch(function() { return {}; });
            throw new Error(data.error || ('Request failed: ' + response.status));
        }

        return response.json();
    }

    // Books
    function getUserBooks(params) {
        params = params || {};
        const qs = new URLSearchParams(params).toString();
        return apiFetch('/get_user_books' + (qs ? '?' + qs : ''), { method: 'GET' });
    }

    function addBook(bookData) {
        return apiFetch('/add_book', { method: 'POST', body: JSON.stringify(bookData) });
    }

    function editBook(bookId, bookData) {
        return apiFetch('/edit_book/' + bookId, { method: 'PUT', body: JSON.stringify(bookData) });
    }

    function deleteBook(bookId) {
        return apiFetch('/delete_book/' + bookId, { method: 'DELETE' });
    }

    // Summaries
    function getBookSummaries(bookId) {
        return apiFetch('/get_book_summaries/' + bookId, { method: 'GET' });
    }

    function summarize(payload) {
        return apiFetch('/summarize', { method: 'POST', body: JSON.stringify(payload) });
    }

    function getSummary(summaryId) {
        return apiFetch('/summary/' + summaryId, { method: 'GET' });
    }

    function deleteSummary(summaryId) {
        return apiFetch('/summary/' + summaryId, { method: 'DELETE' });
    }

    function toggleFavorite(summaryId, isFavorite) {
        return apiFetch('/summary/' + summaryId + '/favorite', {
            method: 'PUT',
            body: JSON.stringify({ is_favorite: isFavorite })
        });
    }

    // Export
    async function exportSummary(summaryId, format) {
        const csrf = getCsrf();
        const response = await fetch('/export/' + summaryId + '/' + format, {
            method: 'GET',
            credentials: 'same-origin',
            headers: { 'X-CSRFToken': csrf }
        });
        if (!response.ok) throw new Error('Export failed: ' + response.status);
        return response.blob();
    }

    // Mindmap
    function getMindmap(summaryId) {
        return apiFetch('/mindmap/' + summaryId, { method: 'GET' });
    }

    function shareMindmap(summaryId, payload) {
        return apiFetch('/mindmap/' + summaryId + '/share', { method: 'POST', body: JSON.stringify(payload) });
    }

    function getColorScheme() {
        return apiFetch('/mindmap/color-scheme', { method: 'GET' });
    }

    function setColorScheme(schemeName) {
        return apiFetch('/mindmap/color-scheme', { method: 'PUT', body: JSON.stringify({ scheme_name: schemeName }) });
    }

    function getLayout() {
        return apiFetch('/mindmap/layout', { method: 'GET' });
    }

    function setLayout(layout) {
        return apiFetch('/mindmap/layout', { method: 'PUT', body: JSON.stringify({ layout: layout }) });
    }

    // Search
    function search(query) {
        return apiFetch('/search?q=' + encodeURIComponent(query), { method: 'GET' });
    }

    // URL Fetch
    function fetchUrl(url) {
        return apiFetch('/fetch_url', { method: 'POST', body: JSON.stringify({ url: url }) });
    }

    // Cloud Storage
    function saveToCloud(payload) {
        return apiFetch('/cloud/save', { method: 'POST', body: JSON.stringify(payload) });
    }

    function getCloudFiles(service) {
        return apiFetch('/cloud/' + service + '/files', { method: 'GET' });
    }

    function importFromCloud(service, fileId) {
        return apiFetch('/cloud/' + service + '/import', { method: 'POST', body: JSON.stringify({ file_id: fileId }) });
    }

    // Auth
    function logout() {
        return apiFetch('/logout', { method: 'POST' });
    }

    // Quiz
    function generateQuiz(summaryId, options) {
        return apiFetch('/quiz/' + summaryId, { method: 'POST', body: JSON.stringify(options) });
    }

    window.API = {
        getUserBooks: getUserBooks,
        addBook: addBook,
        editBook: editBook,
        deleteBook: deleteBook,
        getBookSummaries: getBookSummaries,
        summarize: summarize,
        getSummary: getSummary,
        deleteSummary: deleteSummary,
        toggleFavorite: toggleFavorite,
        exportSummary: exportSummary,
        getMindmap: getMindmap,
        shareMindmap: shareMindmap,
        getColorScheme: getColorScheme,
        setColorScheme: setColorScheme,
        getLayout: getLayout,
        setLayout: setLayout,
        search: search,
        fetchUrl: fetchUrl,
        saveToCloud: saveToCloud,
        getCloudFiles: getCloudFiles,
        importFromCloud: importFromCloud,
        logout: logout,
        generateQuiz: generateQuiz
    };

})();

