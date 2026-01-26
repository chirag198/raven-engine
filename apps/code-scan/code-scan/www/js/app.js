class CodeQLScanner {
    constructor() {
        this.apiUrl = '/api';
        this.currentScanId = null;
        this.pollInterval = null;
        this.debugMode = true; // Enable debug mode
        
        this.initializeElements();
        this.bindEvents();
        this.checkServiceStatus();
        this.loadRecentScans();
    }

    initializeElements() {
        // Form elements
        this.scanForm = document.getElementById('scanForm');
        this.repoUrlInput = document.getElementById('repoUrl');
        this.languageSelect = document.getElementById('language');
        this.scanTypeSelect = document.getElementById('scanType');
        this.scanButton = document.getElementById('scanButton');

        // Progress elements
        this.progressSection = document.getElementById('progressSection');
        this.progressFill = document.getElementById('progressFill');
        this.progressText = document.getElementById('progressText');
        this.scanLogs = document.getElementById('scanLogs');

        // Debug elements
        this.debugInfo = document.getElementById('debugInfo');
        this.debugContent = document.getElementById('debugContent');

        // Results elements
        this.resultsSection = document.getElementById('resultsSection');
        this.summaryStats = document.getElementById('summaryStats');
        this.findingsTable = document.getElementById('findingsTable');

        // Other elements
        this.serviceStatus = document.getElementById('serviceStatus');
        this.recentScansList = document.getElementById('recentScansList');
        this.loadingOverlay = document.getElementById('loadingOverlay');
        this.downloadReport = document.getElementById('downloadReport');
        this.newScan = document.getElementById('newScan');
    }

    bindEvents() {
        this.scanForm.addEventListener('submit', (e) => this.handleScanSubmit(e));
        this.downloadReport.addEventListener('click', () => this.downloadScanReport());
        this.newScan.addEventListener('click', () => this.resetScanForm());

        // Auto-detect language based on repo URL
        this.repoUrlInput.addEventListener('blur', () => this.detectLanguage());
    }

    async checkServiceStatus() {
        try {
            console.log('Checking service status...');
            const response = await fetch(`${this.apiUrl}/health`);
            const isOnline = response.ok;
            
            console.log('Service status:', isOnline ? 'online' : 'offline');
            
            this.serviceStatus.className = `status ${isOnline ? 'online' : 'offline'}`;
            this.serviceStatus.innerHTML = `
                <i class="fas fa-circle"></i> 
                ${isOnline ? 'Service Online' : 'Service Offline'}
            `;

            // Get detailed status if online
            if (isOnline) {
                const statusData = await response.json();
                console.log('Service details:', statusData);
                this.debugLog('Service Status', statusData);
            }
        } catch (error) {
            console.error('Service status check failed:', error);
            this.serviceStatus.className = 'status offline';
            this.serviceStatus.innerHTML = '<i class="fas fa-circle"></i> Service Offline';
            this.debugLog('Service Status Error', error);
        }
    }

    async detectLanguage() {
        const repoUrl = this.repoUrlInput.value.trim();
        if (!repoUrl) return;

        try {
            console.log('Detecting language for:', repoUrl);
            const response = await fetch(`${this.apiUrl}/detect-language`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ repo_url: repoUrl })
            });

            if (response.ok) {
                const data = await response.json();
                console.log('Language detected:', data);
                if (data.language && data.language !== 'unknown') {
                    this.languageSelect.value = data.language;
                }
                this.debugLog('Language Detection', data);
            } else {
                const errorData = await response.text();
                console.error('Language detection failed:', errorData);
                this.debugLog('Language Detection Error', errorData);
            }
        } catch (error) {
            console.error('Language detection failed:', error);
            this.debugLog('Language Detection Exception', error);
        }
    }

    async handleScanSubmit(e) {
        e.preventDefault();
        
        const formData = {
            repo_url: this.repoUrlInput.value.trim(),
            language: this.languageSelect.value,
            scan_type: this.scanTypeSelect.value
        };

        console.log('Starting scan with data:', formData);
        this.debugLog('Scan Request', formData);

        if (!this.validateForm(formData)) return;

        try {
            this.showProgress();
            this.updateProgress(0, 'Initializing CodeQL scan...');

            console.log('Sending scan request to:', `${this.apiUrl}/scan`);
            const response = await fetch(`${this.apiUrl}/scan`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(formData)
            });

            console.log('Scan response status:', response.status);
            
            if (!response.ok) {
                const errorText = await response.text();
                console.error('Scan failed with status:', response.status, 'Error:', errorText);
                this.debugLog('Scan Error Response', { status: response.status, error: errorText });
                throw new Error(`Scan failed (${response.status}): ${errorText}`);
            }

            const result = await response.json();
            console.log('Scan initiated successfully:', result);
            this.debugLog('Scan Initiated', result);
            
            this.currentScanId = result.scan_id;
            
            this.updateProgress(10, 'Scan initiated successfully...');
            this.startProgressPolling();

        } catch (error) {
            console.error('Scan initiation failed:', error);
            this.debugLog('Scan Initiation Error', error);
            this.showError('Scan initiation failed', error.message);
            this.hideProgress();
        }
    }

    validateForm(formData) {
        if (!formData.repo_url) {
            this.showError('Validation Error', 'Repository URL is required');
            return false;
        }

        const githubUrlPattern = /^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/?$/;
        if (!githubUrlPattern.test(formData.repo_url)) {
            this.showError('Invalid URL', 'Please provide a valid GitHub repository URL');
            return false;
        }

        return true;
    }

    startProgressPolling() {
        console.log('Starting progress polling for scan:', this.currentScanId);
        
        this.pollInterval = setInterval(async () => {
            try {
                const response = await fetch(`${this.apiUrl}/scan/${this.currentScanId}/status`);
                
                if (!response.ok) {
                    console.error('Status polling failed:', response.status);
                    this.debugLog('Polling Error', { status: response.status });
                    return;
                }

                const status = await response.json();
                console.log('Scan status update:', status);
                this.debugLog('Status Update', status);
                
                this.updateScanProgress(status);

                if (status.status === 'completed' || status.status === 'failed') {
                    clearInterval(this.pollInterval);
                    
                    if (status.status === 'completed') {
                        await this.loadScanResults();
                    } else {
                        this.showError('Scan Failed', status.error || 'Unknown error occurred');
                        this.hideProgress();
                    }
                }
            } catch (error) {
                console.error('Progress polling error:', error);
                this.debugLog('Polling Exception', error);
            }
        }, 2000);
    }

    updateScanProgress(status) {
        const progressMap = {
            'initiated': { percent: 5, text: 'Scan initiated...' },
            'cloning': { percent: 20, text: 'Cloning repository...' },
            'analyzing': { percent: 40, text: 'Creating CodeQL database...' },
            'querying': { percent: 70, text: 'Running CodeQL queries...' },
            'processing': { percent: 90, text: 'Processing results...' },
            'completed': { percent: 100, text: 'Scan completed!' }
        };

        const progress = progressMap[status.status] || { percent: 0, text: `Status: ${status.status}` };
        this.updateProgress(progress.percent, progress.text);

        if (status.logs && status.logs.length > 0) {
            this.updateLogs(status.logs);
        }
    }

    updateProgress(percent, text) {
        this.progressFill.style.width = `${percent}%`;
        this.progressText.textContent = text;
        console.log(`Progress: ${percent}% - ${text}`);
    }

    updateLogs(logs) {
        const logEntries = logs.map(log => 
            `<div class="log-entry">[${new Date(log.timestamp).toLocaleTimeString()}] ${log.message}</div>`
        ).join('');
        this.scanLogs.innerHTML = logEntries;
        this.scanLogs.scrollTop = this.scanLogs.scrollHeight;
    }

    async loadScanResults() {
        try {
            console.log('Loading scan results for:', this.currentScanId);
            const response = await fetch(`${this.apiUrl}/scan/${this.currentScanId}/results`);
            
            if (!response.ok) {
                const errorText = await response.text();
                console.error('Results loading failed:', errorText);
                throw new Error(`Failed to load results: ${errorText}`);
            }

            const results = await response.json();
            console.log('Scan results loaded:', results);
            this.debugLog('Scan Results', results);
            
            this.displayResults(results);
            this.hideProgress();
            this.loadRecentScans();

        } catch (error) {
            console.error('Results loading failed:', error);
            this.debugLog('Results Loading Error', error);
            this.showError('Results Loading Failed', error.message);
            this.hideProgress();
        }
    }

    displayResults(results) {
        // Display summary statistics
        this.displaySummaryStats(results.summary);
        
        // Display findings table
        this.displayFindingsTable(results.findings);
        
        // Show results section
        this.resultsSection.style.display = 'block';
        this.resultsSection.scrollIntoView({ behavior: 'smooth' });
    }

    displaySummaryStats(summary) {
        const statsHtml = `
            <div class="stat-card">
                <div class="stat-number critical">${summary.critical || 0}</div>
                <div class="stat-label">Critical</div>
            </div>
            <div class="stat-card">
                <div class="stat-number high">${summary.high || 0}</div>
                <div class="stat-label">High</div>
            </div>
            <div class="stat-card">
                <div class="stat-number medium">${summary.medium || 0}</div>
                <div class="stat-label">Medium</div>
            </div>
            <div class="stat-card">
                <div class="stat-number low">${summary.low || 0}</div>
                <div class="stat-label">Low</div>
            </div>
            <div class="stat-card">
                <div class="stat-number info">${summary.info || 0}</div>
                <div class="stat-label">Info</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">${summary.total || 0}</div>
                <div class="stat-label">Total Findings</div>
            </div>
        `;
        this.summaryStats.innerHTML = statsHtml;
    }

    displayFindingsTable(findings) {
        if (!findings || findings.length === 0) {
            this.findingsTable.innerHTML = '<p class="no-data">No security findings detected</p>';
            return;
        }

        const tableHtml = `
            <table>
                <thead>
                    <tr>
                        <th>Severity</th>
                        <th>Rule</th>
                        <th>File</th>
                        <th>Line</th>
                        <th>Description</th>
                    </tr>
                </thead>
                <tbody>
                    ${findings.map(finding => `
                        <tr>
                            <td>
                                <span class="severity-badge severity-${finding.severity}">
                                    <i class="fas fa-exclamation-triangle"></i>
                                    ${finding.severity.toUpperCase()}
                                </span>
                            </td>
                            <td><code>${finding.rule_id}</code></td>
                            <td><code>${finding.file_path}</code></td>
                            <td>${finding.start_line}</td>
                            <td>${finding.message}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
        this.findingsTable.innerHTML = tableHtml;
    }

    async loadRecentScans() {
        try {
            const response = await fetch(`${this.apiUrl}/scans/recent`);
            if (!response.ok) return;

            const scans = await response.json();
            this.displayRecentScans(scans);

        } catch (error) {
            console.error('Failed to load recent scans:', error);
        }
    }

    displayRecentScans(scans) {
        if (!scans || scans.length === 0) {
            this.recentScansList.innerHTML = '<p class="no-data">No recent scans</p>';
            return;
        }

        const scansHtml = scans.map(scan => `
            <div class="scan-item" onclick="scanner.loadPreviousScan('${scan.scan_id}')">
                <div class="scan-info">
                    <h4>${this.getRepoName(scan.repo_url)}</h4>
                    <div class="scan-meta">
                        ${new Date(scan.created_at).toLocaleString()} • 
                        ${scan.findings_count} findings • 
                        ${scan.language}
                    </div>
                </div>
                <div class="scan-status">
                    <span class="severity-badge severity-${this.getOverallSeverity(scan.summary)}">
                        ${this.getOverallSeverity(scan.summary).toUpperCase()}
                    </span>
                </div>
            </div>
        `).join('');

        this.recentScansList.innerHTML = scansHtml;
    }

    async loadPreviousScan(scanId) {
        try {
            const response = await fetch(`${this.apiUrl}/scan/${scanId}/results`);
            if (!response.ok) return;

            const results = await response.json();
            this.currentScanId = scanId;
            this.displayResults(results);

        } catch (error) {
            this.showError('Failed to Load Scan', error.message);
        }
    }

    async downloadScanReport() {
        if (!this.currentScanId) return;

        try {
            const response = await fetch(`${this.apiUrl}/scan/${this.currentScanId}/report`);
            if (!response.ok) throw new Error('Download failed');

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `codeql-scan-${this.currentScanId}.json`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);

        } catch (error) {
            this.showError('Download Failed', error.message);
        }
    }

    showProgress() {
        this.scanForm.style.display = 'none';
        this.resultsSection.style.display = 'none';
        this.progressSection.style.display = 'block';
        this.scanButton.disabled = true;
        
        // Show debug info if enabled
        if (this.debugMode) {
            this.debugInfo.style.display = 'block';
        }
    }

    hideProgress() {
        this.progressSection.style.display = 'none';
        this.scanButton.disabled = false;
    }

    resetScanForm() {
        this.scanForm.reset();
        // Restore example URL
        this.repoUrlInput.value = 'https://github.com/OWASP/WebGoat';
        
        this.scanForm.style.display = 'block';
        this.resultsSection.style.display = 'none';
        this.progressSection.style.display = 'none';
        this.debugInfo.style.display = 'none';
        this.currentScanId = null;
        
        if (this.pollInterval) {
            clearInterval(this.pollInterval);
            this.pollInterval = null;
        }
    }

    debugLog(title, data) {
        if (this.debugMode && this.debugContent) {
            const timestamp = new Date().toLocaleTimeString();
            const logEntry = `[${timestamp}] ${title}:\n${JSON.stringify(data, null, 2)}\n\n`;
            this.debugContent.textContent += logEntry;
            console.log(`Debug - ${title}:`, data);
        }
    }

    showError(title, message) {
        console.error(`${title}: ${message}`);
        this.debugLog('Error', { title, message });
        alert(`${title}: ${message}`); // Replace with better modal/toast later
    }

    getRepoName(url) {
        const match = url.match(/github\.com\/(.+?)\/(.+?)(?:\.git)?(?:\/)?$/);
        return match ? `${match[1]}/${match[2]}` : url;
    }

    getOverallSeverity(summary) {
        if (summary.critical > 0) return 'critical';
        if (summary.high > 0) return 'high';
        if (summary.medium > 0) return 'medium';
        if (summary.low > 0) return 'low';
        return 'info';
    }
}

// Initialize the scanner when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    console.log('Initializing CodeQL Scanner...');
    window.scanner = new CodeQLScanner();
});