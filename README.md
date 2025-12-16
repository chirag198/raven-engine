# 🚀 Distributed Scanning System — Architecture & Workflow
This document describes the architecture, components, and data flow for a distributed scanning system. The system accepts scan requests, validates and routes them to specialized scanner services, and stores results in a centralized intermediate database (Redis).
## Table of contents
- [Tech stack](#tech-stack)
- [High-level flow](#high-level-flow)
- [Data model / Example request](#data-model--example-request)
- [Pinger service (FastAPI)](#pinger-service-fastapi)
- [Backend middleware (Golang)](#backend-middleware-golang)
- [Scanner services (FastAPI)](#scanner-services-fastapi)
- [Redis (intermediate DB)](#redis-intermediate-db)
- [Sequence / Flowchart](#sequence--flowchart)
- [Component responsibilities (summary)](#component-responsibilities-summary)
## Tech stack
| Component | Technology |
|---|---:|
| Backend middleware API | Golang |
| Pinger service | FastAPI |
| Scanner services (system/code/web) | FastAPI |
| Intermediate database | Redis |
| Data format | JSON (includes auth token) |
## High-level flow
Client → JSON → Redis → Pinger → Golang Backend → Scanner Services → Redis (updated results)
## Data model / Example request
Scan requests are JSON objects stored in Redis. Each request should include the following fields:
- `task_id` — unique identifier
- `resource` — URL, IP, website, or code reference
- `scan_type` — `system`, `code`, or `web`
- `auth_token` — token used by the Backend for authentication
- `metadata` — optional object, timestamps, user info, etc.
- `timestamp` — submission time in ISO8601
- `status` — `submitted`, `in-progress`, `done`, or `failed`
Example stored structure:
```json
{
      "task_id": "12345",
      "resource": "https://example.com",
      "scan_type": "web",
      "auth_token": "jwt_or_other_token",
      "metadata": { /* user/meta fields */ },
      "timestamp": "2025-01-01T10:00:00Z",
      "status": "submitted"
}
```
Redis may store tasks in a list, stream, or hash depending on implementation needs (throughput, ordering, TTLs).
## Pinger service (FastAPI)
The Pinger is a periodic worker that polls Redis for new scan jobs and performs a reachability check.
Selection criteria for processing a task:
- `status == "submitted"` OR
- task age < 48 hours (to re-check recent tasks depending on retry policy)
Responsibilities:
- Fetch submitted / fresh tasks from Redis
- Check reachability of the `resource` (URL/IP/website)
- If reachable → forward the full JSON to the Golang backend
- If unreachable → mark the task as `failed` in Redis (with reason)
Note: reachability checks are performed by the Pinger (not by the backend).
## Backend middleware (Golang)
The Golang backend is the central orchestrator. It receives reachable task payloads from the Pinger and handles authentication, validation, and routing.
Responsibilities:
- Authenticate the request using the `auth_token` from the JSON
- Validate required fields and task structure
- Based on `scan_type`, forward the task to the appropriate scanner service
- Wait for scanner response (sync / async strategy depends on design)
- Forward results back to the Pinger for the final Redis update
Scanner service options:
- System Scan Service
- Code Scan Service
- Web Scan Service
Each scanner is implemented as a FastAPI service.
## Scanner services (FastAPI)
Each scanner performs the actual scan. Typical flow:
- Receive forwarded JSON payload
- Execute scanning routine for that domain
- Produce a result payload and append it to the original JSON
- Return the updated JSON to the Golang backend
Example scanner response:
```json
{
      "task_id": "12345",
      "resource": "https://example.com",
      "scan_type": "web",
      "result": { /* scanner-specific findings */ },
      "status": "done"
}
```
## Redis (intermediate DB)
Redis acts as the intermediate store for tasks and results. It should store:
- the request payload
- status and status transitions
- timestamps (submitted, started, completed)
- result payload when available
Storage choices (list/hash/stream) depend on ordering, atomicity and scalability requirements.
## Sequence / Flowchart
1. Client submits JSON → stored in Redis with `status: submitted`
2. Pinger polls Redis and picks up `submitted` or recent tasks
3. Pinger performs reachability check
       - If unreachable → mark `failed` in Redis
       - If reachable → forward to Backend (Golang)
4. Backend authenticates and validates the task
5. Backend routes task to the appropriate Scanner (FastAPI)
6. Scanner runs, appends `result` to JSON and replies to Backend
7. Backend sends updated JSON back to Pinger
8. Pinger updates Redis with `status: done/failed`, result payload, and completion timestamp
Simple ASCII flow:
```
Client
      ↓
Redis (store submitted)
      ↓
Pinger (pick submitted / <48h)
      ↓
Reachability check → if ok
      ↓
Backend (Golang) → Authenticate & validate
      ↓
Route to Scanner (FastAPI)
      ↓
Scanner returns result JSON
      ↓
Backend → Pinger
      ↓
Pinger updates Redis (done/failed)
```
If you use Mermaid for diagrams (e.g., in GitHub), you can replace the ASCII diagram with a Mermaid sequence diagram.
## Component responsibilities (summary)
- Pinger (FastAPI): fetch tasks from Redis, perform reachability checks, forward reachable tasks to Backend, update Redis with final results.
- Backend Middleware (Golang): authenticate via `auth_token`, validate input, route to scanner services, return results to Pinger.
- Scanner Services (FastAPI): execute domain-specific scans, return results appended to the original JSON.
- Redis: central intermediate store for requests, statuses, TTL/age checks, and final results.
- Middleware: written in Golang for performance and concurrency.
---
