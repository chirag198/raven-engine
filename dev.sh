#!/bin/bash

# ========================================
# DEVELOPMENT HELPER SCRIPT
# Direct Python startup for development
# Docker for production deployment
# ========================================

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
BACKEND_PID_FILE="/tmp/raven_backend.pid"
BACKEND_LOG_FILE="/tmp/raven_backend.log"
VENV_PATH=".venv/bin/python"
BACKEND_MODULE="src.backend_api.app"

# Function to check if backend is running
check_backend_running() {
    if [ -f "$BACKEND_PID_FILE" ]; then
        local pid=$(cat "$BACKEND_PID_FILE")
        if kill -0 "$pid" 2>/dev/null; then
            return 0
        fi
    fi
    return 1
}

# Function to wait for backend to be ready
wait_for_backend() {
    local max_attempts=30
    local attempt=1
    
    echo -e "${YELLOW}⏳ Waiting for backend to be ready...${NC}"
    
    while [ $attempt -le $max_attempts ]; do
        if curl -s http://localhost:8000/api/ai-readiness > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Backend is ready!${NC}"
            return 0
        fi
        echo -e "${YELLOW}  Attempt $attempt/$max_attempts...${NC}"
        sleep 1
        attempt=$((attempt + 1))
    done
    
    echo -e "${RED}❌ Backend failed to start${NC}"
    return 1
}

case "$1" in
    "start")
        echo -e "${GREEN}🚀 Starting RAVEN Backend API...${NC}"
        
        if check_backend_running; then
            echo -e "${YELLOW}⚠️  Backend is already running (PID: $(cat $BACKEND_PID_FILE))${NC}"
            exit 0
        fi
        
        # Check if venv exists
        if [ ! -f "$VENV_PATH" ]; then
            echo -e "${RED}❌ Virtual environment not found at $VENV_PATH${NC}"
            echo "Please run: python -m venv .venv && .venv/bin/pip install -e ."
            exit 1
        fi
        
        # Start backend in background
        $VENV_PATH -m $BACKEND_MODULE > "$BACKEND_LOG_FILE" 2>&1 &
        local pid=$!
        echo $pid > "$BACKEND_PID_FILE"
        
        echo -e "${GREEN}✅ Backend started (PID: $pid)${NC}"
        echo -e "${YELLOW}   Logs: tail -f $BACKEND_LOG_FILE${NC}"
        
        # Wait for backend to be ready
        wait_for_backend || exit 1
        
        echo -e "${GREEN}✅ Application ready!${NC}"
        echo -e "${GREEN}   Backend API: http://localhost:8000${NC}"
        echo -e "${GREEN}   Health Check: http://localhost:8000/api/ai-readiness${NC}"
        echo -e "${GREEN}   API Docs: http://localhost:8000/docs${NC}"
        ;;
    
    "stop")
        echo -e "${YELLOW}🛑 Stopping RAVEN Backend API...${NC}"
        
        if check_backend_running; then
            local pid=$(cat "$BACKEND_PID_FILE")
            kill $pid
            rm -f "$BACKEND_PID_FILE"
            echo -e "${GREEN}✅ Backend stopped${NC}"
        else
            echo -e "${YELLOW}⚠️  Backend is not running${NC}"
        fi
        ;;
    
    "restart")
        echo -e "${YELLOW}🔄 Restarting RAVEN Backend API...${NC}"
        $0 stop
        sleep 1
        $0 start
        ;;
    
    "status")
        echo -e "${YELLOW}📊 Backend Status:${NC}"
        if check_backend_running; then
            local pid=$(cat "$BACKEND_PID_FILE")
            echo -e "${GREEN}✅ Running (PID: $pid)${NC}"
            echo -e "   URL: http://localhost:8000"
            
            # Try to check AI readiness
            if command -v curl &> /dev/null; then
                local ai_status=$(curl -s http://localhost:8000/api/ai-readiness | grep -o '"ready":[^,]*' 2>/dev/null)
                if [ ! -z "$ai_status" ]; then
                    echo -e "   AI Status: $ai_status"
                fi
            fi
        else
            echo -e "${RED}❌ Not running${NC}"
        fi
        ;;
    
    "logs")
        if [ -f "$BACKEND_LOG_FILE" ]; then
            tail -f "$BACKEND_LOG_FILE"
        else
            echo -e "${RED}❌ Log file not found: $BACKEND_LOG_FILE${NC}"
        fi
        ;;
    
    "test-ai")
        echo -e "${YELLOW}🧪 Testing AI Readiness...${NC}"
        if command -v curl &> /dev/null; then
            if command -v jq &> /dev/null; then
                curl -s http://localhost:8000/api/ai-readiness | jq .
            else
                curl -s http://localhost:8000/api/ai-readiness
            fi
        else
            echo -e "${RED}❌ curl not found${NC}"
        fi
        ;;
    
    "test-health")
        echo -e "${YELLOW}🧪 Testing Backend Health...${NC}"
        if command -v curl &> /dev/null; then
            if command -v jq &> /dev/null; then
                curl -s http://localhost:8000/ | jq .
            else
                curl -s http://localhost:8000/
            fi
        else
            echo -e "${RED}❌ curl not found${NC}"
        fi
        ;;
    
    "docker-start")
        echo -e "${GREEN}🐳 Starting Docker Compose stack...${NC}"
        docker compose -f docker-compose.yml up -d
        echo -e "${GREEN}✅ Docker services started${NC}"
        echo -e "${YELLOW}   Wait for services to initialize...${NC}"
        sleep 5
        $0 test-health
        ;;
    
    "docker-stop")
        echo -e "${YELLOW}🛑 Stopping Docker Compose stack...${NC}"
        docker compose -f docker-compose.yml down
        echo -e "${GREEN}✅ Docker services stopped${NC}"
        ;;
    
    "docker-logs")
        docker compose -f docker-compose.yml logs -f
        ;;
    
    "docker-rebuild")
        echo -e "${YELLOW}🔨 Rebuilding Docker images...${NC}"
        docker compose -f docker-compose.yml down
        docker compose -f docker-compose.yml build --no-cache
        docker compose -f docker-compose.yml up -d
        echo -e "${GREEN}✅ Docker stack rebuilt and started${NC}"
        ;;
    
    *)
        echo -e "${YELLOW}🛠️  RAVEN Development Helper Script${NC}"
        echo ""
        echo -e "${YELLOW}LOCAL DEVELOPMENT (Direct Python):${NC}"
        echo "  start           - Start backend API locally"
        echo "  stop            - Stop backend API"
        echo "  restart         - Restart backend API"
        echo "  status          - Show backend status"
        echo "  logs            - View backend logs (tail -f)"
        echo "  test-health     - Test health endpoint"
        echo "  test-ai         - Test AI readiness endpoint"
        echo ""
        echo -e "${YELLOW}DOCKER DEPLOYMENT:${NC}"
        echo "  docker-start    - Start complete stack (Docker Compose)"
        echo "  docker-stop     - Stop Docker Compose stack"
        echo "  docker-logs     - View Docker logs"
        echo "  docker-rebuild  - Rebuild Docker images from scratch"
        echo ""
        echo -e "${YELLOW}EXAMPLES:${NC}"
        echo "  ./dev.sh start           # Start backend locally"
        echo "  ./dev.sh logs            # View live logs"
        echo "  ./dev.sh test-ai         # Check AI readiness"
        echo "  ./dev.sh docker-start    # Start containerized"
        echo ""
        echo -e "${GREEN}Quick Start:${NC}"
        echo "  1. ./dev.sh start              # Start backend"
        echo "  2. curl http://localhost:8000  # Test health"
        echo "  3. ./dev.sh docker-start       # Or use Docker"
        echo ""
        ;;
esac
