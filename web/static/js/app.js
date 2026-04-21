// ABEMIGISHAZ Financial System - JavaScript Functions

// Utility Functions
function formatCurrency(amount) {
    return `UGX ${new Intl.NumberFormat('en-US', {
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(amount)}`;
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
}

// Form Validation
function validateAmount(amount) {
    return !isNaN(amount) && amount > 0;
}

function validateDate(dateString) {
    const date = new Date(dateString);
    return date instanceof Date && !isNaN(date);
}

// Loading States
function showLoading(element) {
    element.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
    element.disabled = true;
}

function hideLoading(element, originalText) {
    element.innerHTML = originalText;
    element.disabled = false;
}

// Toast Notifications
function showToast(message, type = 'success') {
    const toastContainer = document.querySelector('.toast-container') || createToastContainer();
    
    const toastHtml = `
        <div class="toast align-items-center text-bg-${type} border-0" role="alert">
            <div class="d-flex">
                <div class="toast-body">
                    <i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-triangle'} me-2"></i>
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;
    
    toastContainer.insertAdjacentHTML('beforeend', toastHtml);
    
    const toastElements = toastContainer.querySelectorAll('.toast');
    const newToast = toastElements[toastElements.length - 1];
    const toast = new bootstrap.Toast(newToast);
    toast.show();
    
    // Remove toast element after it's hidden
    newToast.addEventListener('hidden.bs.toast', () => {
        newToast.remove();
    });
}

function createToastContainer() {
    const container = document.createElement('div');
    container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    container.style.zIndex = '1050';
    document.body.appendChild(container);
    return container;
}

// Chart Functions
function createCategoryChart(canvasId, data, options = {}) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    
    const defaultOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                position: 'bottom'
            }
        }
    };
    
    return new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.map(item => item.category),
            datasets: [{
                data: data.map(item => item.total_amount),
                backgroundColor: [
                    '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0',
                    '#9966FF', '#FF9F40', '#FF6384', '#C9CBCF',
                    '#FF6384', '#36A2EB'
                ],
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: { ...defaultOptions, ...options }
    });
}

// API Calls
async function fetchBalanceSummary(startDate = null, endDate = null) {
    try {
        const params = new URLSearchParams();
        if (startDate) params.append('start_date', startDate);
        if (endDate) params.append('end_date', endDate);
        
        const response = await fetch(`/api/balance_summary?${params}`);
        return await response.json();
    } catch (error) {
        console.error('Error fetching balance summary:', error);
        return null;
    }
}

async function fetchCategoryBreakdown(startDate = null, endDate = null) {
    try {
        const params = new URLSearchParams();
        if (startDate) params.append('start_date', startDate);
        if (endDate) params.append('end_date', endDate);
        
        const response = await fetch(`/api/category_breakdown?${params}`);
        return await response.json();
    } catch (error) {
        console.error('Error fetching category breakdown:', error);
        return null;
    }
}

// Form Helpers
function clearForm(formId) {
    const form = document.getElementById(formId);
    if (form) {
        form.reset();
        
        // Reset any custom states
        const today = new Date().toISOString().split('T')[0];
        const dateInput = form.querySelector('input[type="date"]');
        if (dateInput) {
            dateInput.value = today;
        }
    }
}

function setFormData(formId, data) {
    const form = document.getElementById(formId);
    if (!form) return;
    
    Object.keys(data).forEach(key => {
        const input = form.querySelector(`[name="${key}"]`);
        if (input) {
            if (input.type === 'radio') {
                const radio = form.querySelector(`[name="${key}"][value="${data[key]}"]`);
                if (radio) radio.checked = true;
            } else {
                input.value = data[key];
            }
        }
    });
}

// Date Helpers
function getToday() {
    return new Date().toISOString().split('T')[0];
}

function getFirstDayOfMonth(year = null, month = null) {
    const now = new Date();
    const targetYear = year || now.getFullYear();
    const targetMonth = month || now.getMonth() + 1;
    return `${targetYear}-${targetMonth.toString().padStart(2, '0')}-01`;
}

function getLastDayOfMonth(year = null, month = null) {
    const now = new Date();
    const targetYear = year || now.getFullYear();
    const targetMonth = month || now.getMonth() + 1;
    
    const lastDay = new Date(targetYear, targetMonth, 0).getDate();
    return `${targetYear}-${targetMonth.toString().padStart(2, '0')}-${lastDay.toString().padStart(2, '0')}`;
}

// Auto-save functionality (localStorage)
function saveFormData(formId) {
    const form = document.getElementById(formId);
    if (!form) return;
    
    const formData = new FormData(form);
    const data = {};
    
    formData.forEach((value, key) => {
        data[key] = value;
    });
    
    localStorage.setItem(`abemigishaz_${formId}`, JSON.stringify(data));
}

function loadFormData(formId) {
    const savedData = localStorage.getItem(`abemigishaz_${formId}`);
    if (savedData) {
        try {
            const data = JSON.parse(savedData);
            setFormData(formId, data);
        } catch (error) {
            console.error('Error loading saved form data:', error);
        }
    }
}

function clearSavedFormData(formId) {
    localStorage.removeItem(`abemigishaz_${formId}`);
}

// Print Functions
function printElement(elementId) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    const printWindow = window.open('', '_blank');
    printWindow.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
            <title>ABEMIGISHAZ Print</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
            <style>
                body { font-family: 'Courier New', monospace; }
                @media print {
                    .no-print { display: none !important; }
                }
            </style>
        </head>
        <body>
            ${element.innerHTML}
        </body>
        </html>
    `);
    
    printWindow.document.close();
    printWindow.print();
    printWindow.close();
}

// Initialize common functionality
document.addEventListener('DOMContentLoaded', function() {
    // Set today's date as default for all date inputs
    const dateInputs = document.querySelectorAll('input[type="date"]:not([value])');
    const today = getToday();
    
    dateInputs.forEach(input => {
        if (!input.value) {
            input.value = today;
        }
    });
    
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Auto-save form data on input (for supported forms)
    const autoSaveForms = document.querySelectorAll('.auto-save-form');
    autoSaveForms.forEach(form => {
        form.addEventListener('input', function() {
            saveFormData(form.id);
        });
        
        // Load saved data on page load
        loadFormData(form.id);
    });
});

// Number formatting for display
function formatNumber(number, decimals = 2) {
    return new Intl.NumberFormat('en-US', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    }).format(number);
}

// Export function for future use
function exportTableToCSV(tableId, filename = 'export.csv') {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const rows = table.querySelectorAll('tr');
    const csvContent = [];
    
    rows.forEach(row => {
        const cols = row.querySelectorAll('td, th');
        const rowData = [];
        
        cols.forEach(col => {
            // Clean up the text content
            let text = col.textContent.trim();
            text = text.replace(/"/g, '""'); // Escape quotes
            rowData.push(`"${text}"`);
        });
        
        csvContent.push(rowData.join(','));
    });
    
    // Create and download file
    const blob = new Blob([csvContent.join('\n')], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
}

// Global error handler for AJAX requests
window.addEventListener('error', function(e) {
    console.error('Global error:', e.error);
});

// Handle fetch errors gracefully
window.originalFetch = window.fetch;
window.fetch = function(...args) {
    return window.originalFetch(...args).catch(error => {
        console.error('Fetch error:', error);
        showToast('Network error occurred. Please check your connection.', 'danger');
        throw error;
    });
};
