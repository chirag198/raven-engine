// ========================================
// RAVEN SCANNER - JAVASCRIPT CONTROLLER
// ========================================

const API_BASE = '/api';

// Scanner endpoint mappings
const SCANNER_ENDPOINTS = {
    nmap: {
        endpoint: '/scan',
        getPayload: () => ({
            target: document.getElementById('nmap-target').value.trim(),
            scan_type: document.getElementById('nmap-scan-type').value
        })
    },
    nikto: {
        endpoint: '/web-vuln-scan',
        getPayload: () => ({
            target: document.getElementById('nikto-target').value.trim()
        })
    },
    sqlmap: {
        endpoint: '/sql-injection-test',
        getPayload: () => {
            const urls = document.getElementById('sqlmap-urls').value.trim();
            return {
                target: document.getElementById('sqlmap-target').value.trim(),
                test_urls: urls ? urls.split(',').map(u => u.trim()) : null
            };
        }
    },
    xss: {
        endpoint: '/xss-test',
        getPayload: () => ({
            target: document.getElementById('xss-target').value.trim(),
            test_forms: document.getElementById('xss-forms').checked
        })
    },
    directory: {
        endpoint: '/directory-scan',
        getPayload: () => ({
            target: document.getElementById('directory-target').value.trim(),
            wordlist: document.getElementById('directory-wordlist').value
        })
    },
    header: {
        endpoint: '/header-check',
        getPayload: () => ({
            target: document.getElementById('header-target').value.trim()
        })
    },
    source: {
        endpoint: '/source-analysis',
        getPayload: () => ({
            target: document.getElementById('source-target').value.trim()
        })
    },
    config: {
        endpoint: '/config-exposure',
        getPayload: () => {
            const files = document.getElementById('config-files').value.trim();
            return {
                target: document.getElementById('config-target').value.trim(),
                files: files ? files.split(',').map(f => f.trim()) : null
            };
        }
    }
};

// ========================================
// SCANNER NAVIGATION
// ========================================

function initializeScannerNavigation() {
    const scannerItems = document.querySelectorAll('.scanner-item');
    
    scannerItems.forEach(item => {
        item.addEventListener('click', () => {
            const scannerName = item.dataset.scanner;
            switchScanner(scannerName);
        });
    });
}

function switchScanner(scannerName) {
    // Update sidebar active state
    document.querySelectorAll('.scanner-item').forEach(item => {
        item.classList.remove('active');
    });
    document.querySelector(`[data-scanner="${scannerName}"]`).classList.add('active');
    
    // Update content panel
    document.querySelectorAll('.scanner-panel').forEach(panel => {
        panel.classList.remove('active');
    });
    document.getElementById(`${scannerName}-panel`).classList.add('active');
}

// ========================================
// SCAN EXECUTION
// ========================================

async function runScan(scannerType) {
    const config = SCANNER_ENDPOINTS[scannerType];
    const payload = config.getPayload();
    
    // Validate target
    if (!payload.target) {
        appendToConsole(scannerType, '[ERROR] Target field is required', 'error');
        return;
    }
    
    // Clear previous results
    const outputElement = document.getElementById(`${scannerType}-output`);
    const tableContainer = document.getElementById(`${scannerType}-table-container`);
    
    outputElement.innerHTML = '<span class="console-prompt">[INITIATING]</span> Starting scan process...\n';
    outputElement.classList.remove('has-table');
    tableContainer.classList.add('hidden');
    
    // Show progress indicator
    const progressElement = document.getElementById(`${scannerType}-progress`);
    progressElement.classList.remove('hidden');
    
    try {
        appendToConsole(scannerType, `[INFO] Target: ${payload.target}`, 'info');
        appendToConsole(scannerType, `[INFO] Endpoint: ${API_BASE}${config.endpoint}`, 'info');
        appendToConsole(scannerType, '[INFO] Sending request to backend...\n', 'info');
        
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 180000); // 3 minute timeout
        
        const response = await fetch(`${API_BASE}${config.endpoint}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload),
            signal: controller.signal
        });
        
        clearTimeout(timeoutId);
        
        appendToConsole(scannerType, `[DEBUG] Response status: ${response.status}`, 'info');
        
        if (!response.ok) {
            const errorText = await response.text();
            let errorMessage;
            try {
                const errorData = JSON.parse(errorText);
                errorMessage = errorData.detail || errorText;
            } catch {
                errorMessage = errorText || `HTTP ${response.status}: ${response.statusText}`;
            }
            throw new Error(errorMessage);
        }
        
        const data = await response.json();
        appendToConsole(scannerType, '[DEBUG] Received response data', 'info');
        displayScanResults(scannerType, data);
        
    } catch (error) {
        if (error.name === 'AbortError') {
            appendToConsole(scannerType, '\n[ERROR] Scan timeout - operation took too long', 'error');
        } else {
            appendToConsole(scannerType, `\n[ERROR] Scan failed: ${error.message}`, 'error');
        }
        appendToConsole(scannerType, '[DEBUG] Check browser network tab and backend logs', 'info');
    } finally {
        progressElement.classList.add('hidden');
    }
}

// ========================================
// RESULTS DISPLAY
// ========================================

function displayScanResults(scannerType, data) {
    appendToConsole(scannerType, '\n[SUCCESS] Scan completed successfully', 'success');
    appendToConsole(scannerType, `[INFO] Timestamp: ${new Date().toLocaleString()}`, 'info');
    
    // Check if we have vulnerabilities to display
    if (data.vulnerabilities && data.vulnerabilities.length > 0) {
        appendToConsole(scannerType, `[ALERT] ${data.vulnerabilities.length} vulnerabilities detected`, 'warning');
        displayVulnerabilitiesTable(scannerType, data);
    } 
    // Display raw results if present (for nmap)
    else if (data.results) {
        appendToConsole(scannerType, '\n[RESULTS]\n', 'info');
        appendToConsole(scannerType, data.results, 'info');
    } 
    // Display raw output if present
    else if (data.raw_output) {
        appendToConsole(scannerType, '\n[OUTPUT]\n', 'info');
        appendToConsole(scannerType, data.raw_output, 'info');
    } 
    // No vulnerabilities found
    else {
        displayNoResults(scannerType);
    }
    
    appendToConsole(scannerType, '[COMPLETE] Scan finished', 'success');
}

function displayVulnerabilitiesTable(scannerType, data) {
    const tableContainer = document.getElementById(`${scannerType}-table-container`);
    const tableBody = document.getElementById(`${scannerType}-table-body`);
    const outputElement = document.getElementById(`${scannerType}-output`);
    
    // Clear existing table data
    tableBody.innerHTML = '';
    
    // Create summary
    const summary = createSummary(data.vulnerabilities, data.target);
    tableContainer.insertBefore(summary, tableContainer.firstChild);
    
    // Populate table
    data.vulnerabilities.forEach((vuln, index) => {
        const row = document.createElement('tr');
        
        row.innerHTML = `
            <td>${index + 1}</td>
            <td>
                <div class="vuln-title">${escapeHtml(vuln.title)}</div>
                ${vuln.location ? `<div class="vuln-location">${escapeHtml(vuln.location)}</div>` : ''}
            </td>
            <td>
                <span class="severity-badge severity-${vuln.severity.toLowerCase()}">
                    ${vuln.severity.toUpperCase()}
                </span>
            </td>
            <td class="vuln-location">${vuln.location ? escapeHtml(vuln.location) : 'N/A'}</td>
            <td class="vuln-description">${escapeHtml(vuln.description)}</td>
            <td class="vuln-recommendation">${vuln.recommendation ? escapeHtml(vuln.recommendation) : 'Review finding'}</td>
        `;
        
        tableBody.appendChild(row);
    });
    
    // Show table and adjust console
    tableContainer.classList.remove('hidden');
    outputElement.classList.add('has-table');
    
    // Add export functionality
    addExportButton(scannerType, data);
}

function displayNoResults(scannerType) {
    const tableContainer = document.getElementById(`${scannerType}-table-container`);
    
    const noResultsDiv = document.createElement('div');
    noResultsDiv.className = 'no-results';
    noResultsDiv.innerHTML = `
        <div class="no-results-icon">✅</div>
        <h3>No Vulnerabilities Detected</h3>
        <p>The target appears to have proper security controls in place. All tests completed successfully without identifying significant vulnerabilities.</p>
    `;
    
    // Clear any existing content
    tableContainer.innerHTML = '';
    tableContainer.appendChild(noResultsDiv);
    tableContainer.classList.remove('hidden');
}

function createSummary(vulnerabilities, target) {
    const summary = document.createElement('div');
    summary.className = 'scan-summary';
    
    // Count vulnerabilities by severity
    const severityCounts = {
        critical: 0,
        high: 0,
        medium: 0,
        low: 0,
        info: 0
    };
    
    vulnerabilities.forEach(vuln => {
        const severity = vuln.severity.toLowerCase();
        if (severityCounts.hasOwnProperty(severity)) {
            severityCounts[severity]++;
        }
    });
    
    summary.innerHTML = `
        <div class="summary-stats">
            <div class="stat-item">
                <div class="stat-number">${vulnerabilities.length}</div>
                <div class="stat-label">Total Issues</div>
            </div>
            <div class="stat-item">
                <div class="stat-number severity-critical">${severityCounts.critical}</div>
                <div class="stat-label">Critical</div>
            </div>
            <div class="stat-item">
                <div class="stat-number severity-high">${severityCounts.high}</div>
                <div class="stat-label">High</div>
            </div>
            <div class="stat-item">
                <div class="stat-number severity-medium">${severityCounts.medium}</div>
                <div class="stat-label">Medium</div>
            </div>
            <div class="stat-item">
                <div class="stat-number severity-low">${severityCounts.low}</div>
                <div class="stat-label">Low</div>
            </div>
        </div>
        <div class="scan-timestamp">
            Target: ${escapeHtml(target)}<br>
            Completed: ${new Date().toLocaleString()}
        </div>
    `;
    
    return summary;
}

function addExportButton(scannerType, data) {
    const resultsHeader = document.querySelector(`#${scannerType}-panel .results-header`);
    
    // Remove existing export button if any
    const existingBtn = resultsHeader.querySelector('.export-button');
    if (existingBtn) {
        existingBtn.remove();
    }
    
    const exportBtn = document.createElement('button');
    exportBtn.className = 'export-button';
    exportBtn.textContent = 'Export CSV';
    exportBtn.onclick = () => exportToCSV(scannerType, data);
    
    resultsHeader.appendChild(exportBtn);
}

function exportToCSV(scannerType, data) {
    if (!data.vulnerabilities || data.vulnerabilities.length === 0) return;
    
    const headers = ['#', 'Vulnerability', 'Severity', 'Location', 'Description', 'Recommendation'];
    const csvContent = [
        headers.join(','),
        ...data.vulnerabilities.map((vuln, index) => [
            index + 1,
            `"${vuln.title.replace(/"/g, '""')}"`,
            vuln.severity,
            `"${(vuln.location || '').replace(/"/g, '""')}"`,
            `"${vuln.description.replace(/"/g, '""')}"`,
            `"${(vuln.recommendation || '').replace(/"/g, '""')}"`
        ].join(','))
    ].join('\n');
    
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${scannerType}_scan_results_${new Date().toISOString().split('T')[0]}.csv`;
    link.click();
    window.URL.revokeObjectURL(url);
}

// ========================================
// CONSOLE OUTPUT UTILITIES
// ========================================

function appendToConsole(scannerType, text, type = 'info') {
    const outputElement = document.getElementById(`${scannerType}-output`);
    const line = document.createElement('span');
    
    switch(type) {
        case 'success':
            line.className = 'console-success';
            break;
        case 'warning':
            line.className = 'console-warning';
            break;
        case 'error':
            line.className = 'console-error';
            break;
        case 'info':
            line.className = 'console-info';
            break;
        default:
            line.className = 'console-info';
    }
    
    line.textContent = text + '\n';
    outputElement.appendChild(line);
    
    // Auto-scroll to bottom
    outputElement.scrollTop = outputElement.scrollHeight;
}

function clearResults(scannerType) {
    const outputElement = document.getElementById(`${scannerType}-output`);
    const tableContainer = document.getElementById(`${scannerType}-table-container`);
    const resultsHeader = document.querySelector(`#${scannerType}-panel .results-header`);
    
    // Clear console
    outputElement.innerHTML = '<span class="console-prompt">[READY]</span> Awaiting scan execution...';
    outputElement.classList.remove('has-table');
    
    // Hide table
    tableContainer.classList.add('hidden');
    tableContainer.innerHTML = `
        <table class="results-table" id="${scannerType}-table">
            <thead>
                <tr>
                    <th>#</th>
                    <th>Vulnerability</th>
                    <th>Severity</th>
                    <th>Location</th>
                    <th>Description</th>
                    <th>Recommendation</th>
                </tr>
            </thead>
            <tbody id="${scannerType}-table-body">
            </tbody>
        </table>
    `;
    
    // Remove export button
    const exportBtn = resultsHeader.querySelector('.export-button');
    if (exportBtn) {
        exportBtn.remove();
    }
    
    // Hide progress if visible
    const progressElement = document.getElementById(`${scannerType}-progress`);
    progressElement.classList.add('hidden');
}

// ========================================
// UTILITY FUNCTIONS
// ========================================

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatTimestamp() {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')} ` +
           `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`;
}

// ========================================
// INITIALIZATION
// ========================================

document.addEventListener('DOMContentLoaded', () => {
    console.log('%c[RAVEN SCANNER]', 'color: #00d9ff; font-size: 16px; font-weight: bold;');
    console.log('%cSecurity Assessment Platform Initialized', 'color: #b8c5d6; font-size: 12px;');
    console.log('%c━'.repeat(50), 'color: #2a3555;');
    
    initializeScannerNavigation();
    
    // Simulate system status check
    setTimeout(() => {
        console.log('%c[STATUS]', 'color: #00ff88;', 'All scanner modules loaded');
        console.log('%c[READY]', 'color: #00ff88;', 'System operational');
    }, 500);
});

// ========================================
// KEYBOARD SHORTCUTS
// ========================================

document.addEventListener('keydown', (e) => {
    // Ctrl + Enter to execute scan in active panel
    if (e.ctrlKey && e.key === 'Enter') {
        const activePanel = document.querySelector('.scanner-panel.active');
        if (activePanel) {
            const scannerType = activePanel.id.replace('-panel', '');
            runScan(scannerType);
        }
    }
});

// Export functions for inline onclick handlers
window.runScan = runScan;
window.clearResults = clearResults;