package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
)

// =============================
// Request / Response Structures
// =============================

type ScanRequest struct {
	UserID    string      `json:"userId"`
	AuthToken string      `json:"authToken"`
	ScanType  string      `json:"scanType"`
	Status    string      `json:"status"`
	Target    string      `json:"target"`
	ExtraData interface{} `json:"extraData,omitempty"`
}

type PythonScanResponse map[string]interface{}

// =============================
// MAIN ENTRY
// =============================

func main() {
	http.HandleFunc("/scan", scanHandler)

	log.Println("Go middleware service running on :5000")
	log.Fatal(http.ListenAndServe(":5000", nil))
}

// =============================
// SCAN HANDLER
// =============================

func scanHandler(w http.ResponseWriter, r *http.Request) {

	if r.Method != http.MethodPost {
		http.Error(w, "Invalid method", http.StatusMethodNotAllowed)
		return
	}

	// Parse request body
	var req ScanRequest
	body, _ := io.ReadAll(r.Body)

	if err := json.Unmarshal(body, &req); err != nil {
		http.Error(w, "Invalid JSON", http.StatusBadRequest)
		return
	}

	// Auth check
	if !validateToken(req.AuthToken) {
		http.Error(w, "Unauthorized: invalid auth token", http.StatusUnauthorized)
		return
	}

	// Choose Python API endpoint
	var pythonURL string
	pythonReq := map[string]interface{}{
		"scan_type": req.ScanType,
		"target":    req.Target,
	}

	switch req.ScanType {

	case "system-quick":
		pythonURL = "http://backendv2:8000/api/scan"
		pythonReq["scan_type"] = "quick"

	case "system-full":
		pythonURL = "http://backendv2:8000/api/scan"
		pythonReq["scan_type"] = "full"

	case "system-vuln":
		pythonURL = "http://backendv2:8000/api/scan"
		pythonReq["scan_type"] = "vuln"

	case "web":
		pythonURL = "http://backendv2:8000/api/web-vuln-scan"

	default:
		http.Error(w, "Invalid scanType", http.StatusBadRequest)
		return
	}

	// Call Python backend
	result, err := sendToPython(pythonURL, pythonReq)
	if err != nil {
		http.Error(w, fmt.Sprintf("Python error: %s", err.Error()), http.StatusInternalServerError)
		return
	}

	// Normalize output
	clean := buildCleanResponse(req, result)

	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(clean)
}

// =============================
// Build Clean, Unified Output
// =============================

func buildCleanResponse(input ScanRequest, pythonResp PythonScanResponse) map[string]interface{} {

	clean := make(map[string]interface{})
	clean["status"] = "done"
	clean["target"] = input.Target
	clean["scanType"] = input.ScanType

	// ======================================================
	// CASE 0 — NEW SYSTEM SCAN (FINAL STRUCTURED FORMAT)
	// Python already returns complete scan_results
	// ======================================================
	if scanType, ok := pythonResp["scanType"].(string); ok && scanType != "" {

		if sr, ok := pythonResp["scanner_results"].(map[string]interface{}); ok {
			clean["scanner_results"] = sr
		}

		if v, ok := pythonResp["vulnerabilities"].([]interface{}); ok {
			clean["vulnerabilities"] = v
		} else {
			clean["vulnerabilities"] = []interface{}{}
		}

		if s, ok := pythonResp["summary"].(map[string]interface{}); ok {
			clean["summary"] = s
		} else {
			clean["summary"] = map[string]int{
				"critical": 0,
				"high":     0,
				"medium":   0,
				"low":      0,
				"info":     0,
				"total":    0,
			}
		}

		return clean
	}

	// ======================================================
	// CASE 1 — OLD SYSTEM SCAN (RAW STRING)
	// ======================================================
	if rawResults, ok := pythonResp["results"].(string); ok {

		clean["scanner_results"] = map[string]interface{}{
			"nmap": rawResults,
		}

		clean["vulnerabilities"] = []interface{}{}
		clean["summary"] = map[string]int{
			"critical": 0,
			"high":     0,
			"medium":   0,
			"low":      0,
			"info":     0,
			"total":    0,
		}

		return clean
	}

	// ======================================================
	// CASE 2 — WEB SCAN
	// ======================================================
	resultsMap, ok := pythonResp["results"].(map[string]interface{})
	if !ok {
		clean["error"] = "Invalid Python response format"
		return clean
	}

	clean["scanner_results"] = resultsMap

	// Merge vulnerabilities across tools
	allVulns := []map[string]interface{}{}

	for _, toolResult := range resultsMap {
		r, ok := toolResult.(map[string]interface{})
		if !ok {
			continue
		}

		vlist, ok := r["vulnerabilities"].([]interface{})
		if !ok {
			continue
		}

		for _, v := range vlist {
			if mv, ok := v.(map[string]interface{}); ok {
				allVulns = append(allVulns, mv)
			}
		}
	}

	clean["vulnerabilities"] = allVulns

	summary := map[string]int{
		"critical": 0,
		"high":     0,
		"medium":   0,
		"low":      0,
		"info":     0,
	}

	for _, v := range allVulns {
		if sev, ok := v["severity"].(string); ok {
			if _, exists := summary[sev]; exists {
				summary[sev]++
			}
		}
	}

	summary["total"] = len(allVulns)
	clean["summary"] = summary

	return clean
}

// =============================
// Helper: Send Request to Python
// =============================

func sendToPython(url string, data map[string]interface{}) (PythonScanResponse, error) {

	raw, _ := json.Marshal(data)
	resp, err := http.Post(url, "application/json", bytes.NewBuffer(raw))
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	respBody, _ := io.ReadAll(resp.Body)

	var parsed PythonScanResponse
	if err := json.Unmarshal(respBody, &parsed); err != nil {
		return nil, err
	}

	return parsed, nil
}

// =============================
// Auth Stub
// =============================

func validateToken(token string) bool {
	return token == "VALID_TOKEN"
}
