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
    outputElement.innerHTML = '<span class="console-prompt">[INITIATING]</span> Starting scan process...\n';
    
    // Show progress indicator
    const progressElement = document.getElementById(`${scannerType}-progress`);
    progressElement.classList.remove('hidden');
    
    try {
        appendToConsole(scannerType, `[INFO] Target: ${payload.target}`, 'info');
        appendToConsole(scannerType, `[INFO] Endpoint: ${API_BASE}${config.endpoint}`, 'info');
        appendToConsole(scannerType, '[INFO] Sending request to backend...\n', 'info');
        
        // Add timeout to fetch request
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 120000); // 2 minute timeout
        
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
        appendToConsole(scannerType, '[DEBUG] Check browser network tab for details', 'info');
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
    appendToConsole(scannerType, '═'.repeat(60) + '\n', 'info');
    
    // Display vulnerabilities if present
    if (data.vulnerabilities && data.vulnerabilities.length > 0) {
        appendToConsole(scannerType, `\n[ALERT] ${data.vulnerabilities.length} vulnerabilities detected:\n`, 'warning');
        
        data.vulnerabilities.forEach((vuln, index) => {
            const severityClass = getSeverityClass(vuln.severity);
            appendToConsole(scannerType, `\n[${index + 1}] ${vuln.title}`, 'warning');
            appendToConsole(scannerType, `    Severity: ${vuln.severity.toUpperCase()}`, severityClass);
            appendToConsole(scannerType, `    Description: ${vuln.description}`, 'info');
            if (vuln.location) {
                appendToConsole(scannerType, `    Location: ${vuln.location}`, 'info');
            }
            if (vuln.recommendation) {
                appendToConsole(scannerType, `    Recommendation: ${vuln.recommendation}`, 'success');
            }
        });
    } 
    // Display raw results if present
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
        appendToConsole(scannerType, '\n[INFO] No significant vulnerabilities detected', 'success');
        appendToConsole(scannerType, '[INFO] Target appears to have proper security controls in place', 'success');
    }
    
    appendToConsole(scannerType, '\n' + '═'.repeat(60), 'info');
    appendToConsole(scannerType, '[COMPLETE] Scan finished\n', 'success');
}

function getSeverityClass(severity) {
    const severityLower = severity.toLowerCase();
    if (severityLower === 'critical' || severityLower === 'high') return 'error';
    if (severityLower === 'medium') return 'warning';
    if (severityLower === 'low') return 'info';
    return 'info';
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
    outputElement.innerHTML = '<span class="console-prompt">[READY]</span> Awaiting scan execution...';
    
    // Hide progress if visible
    const progressElement = document.getElementById(`${scannerType}-progress`);
    progressElement.classList.add('hidden');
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

// ========================================
// UTILITY FUNCTIONS
// ========================================

function formatTimestamp() {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')} ` +
           `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`;
}

function sanitizeInput(input) {
    return input.replace(/[<>'"]/g, '');
}

// Export functions for inline onclick handlers
window.runScan = runScan;
window.clearResults = clearResults;