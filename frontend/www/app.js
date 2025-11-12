// API base URL - THIS GOES THROUGH NGINX PROXY!
const API_BASE = '/api';  // NOT http://backend-blackarch:8000 !

/**
 * Start a security scan
 */
async function startScan() {
    const target = document.getElementById('target').value;
    const scanType = document.getElementById('scanType').value;
    const resultsDiv = document.getElementById('results');
    const loadingDiv = document.getElementById('loading');
    const scanBtn = document.getElementById('scanBtn');

    if (!target) {
        alert('Please enter a target');
        return;
    }

    // Show loading, disable button
    loadingDiv.classList.remove('hidden');
    resultsDiv.textContent = 'Initializing scan...';
    scanBtn.disabled = true;

    try {
        // ⭐⭐⭐ THIS REQUEST GOES THROUGH NGINX PROXY ⭐⭐⭐
        // Browser sends to: http://localhost:3000/api/scan
        // Nginx forwards to: http://backend-blackarch:8000/api/scan
        const response = await fetch(`${API_BASE}/scan`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                target: target,
                scan_type: scanType
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        
        // Display results
        resultsDiv.textContent = data.results;
        
    } catch (error) {
        resultsDiv.textContent = `❌ Error: ${error.message}\n\nMake sure backend container is running.`;
    } finally {
        loadingDiv.classList.add('hidden');
        scanBtn.disabled = false;
    }
}

/**
 * Check backend status
 */
async function checkStatus() {
    const resultsDiv = document.getElementById('results');
    
    try {
        // This also goes through proxy
        const response = await fetch(`${API_BASE}/status`);
        const data = await response.json();
        
        resultsDiv.textContent = JSON.stringify(data, null, 2);
    } catch (error) {
        resultsDiv.textContent = `❌ Backend unreachable: ${error.message}`;
    }
}

// Allow Enter key to trigger scan
document.getElementById('target').addEventListener('keypress', function(event) {
    if (event.key === 'Enter') {
        startScan();
    }
});