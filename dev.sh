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

# Load environment variables from .env file
load_env() {
    if [ -f ".env" ]; then
        export $(grep -v '^#' .env | grep -v '^$' | xargs)
        echo -e "${GREEN}✅ Loaded environment from .env${NC}"
    else
        echo -e "${YELLOW}⚠️  .env not found, using defaults from .env.example${NC}"
        if [ -f ".env.example" ]; then
            export $(grep -v '^#' .env.example | grep -v '^$' | xargs)
        fi
    fi
}

# Load environment variables at startup
load_env

# Configuration from environment or defaults
BACKEND_PID_FILE="/tmp/raven_backend.pid"
BACKEND_LOG_FILE="/tmp/raven_backend.log"
VENV_PATH=".venv/bin/python"
BACKEND_MODULE="src.backend_api.app"
UVICORN_HOST=${UVICORN_HOST:-"0.0.0.0"}
UVICORN_PORT=${UVICORN_PORT:-8000}
REDIS_HOST=${REDIS_HOST:-"localhost"}
REDIS_PORT=${REDIS_PORT:-6379}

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
        if curl -s http://${UVICORN_HOST}:${UVICORN_PORT}/api/ai-readiness > /dev/null 2>&1; then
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
        
        # Start backend in background via Uvicorn so FastAPI actually serves traffic
        $VENV_PATH -m uvicorn ${BACKEND_MODULE}:app \
            --host "$UVICORN_HOST" \
            --port "$UVICORN_PORT" \
            > "$BACKEND_LOG_FILE" 2>&1 &
        pid=$!
        echo $pid > "$BACKEND_PID_FILE"
        
        echo -e "${GREEN}✅ Backend started (PID: $pid)${NC}"
        echo -e "${YELLOW}   Logs: tail -f $BACKEND_LOG_FILE${NC}"
        
        # Wait for backend to be ready
        wait_for_backend || exit 1
        
        echo -e "${GREEN}✅ Application ready!${NC}"
        echo -e "${GREEN}   Backend API: http://${UVICORN_HOST}:${UVICORN_PORT}${NC}"
        echo -e "${GREEN}   Health Check: http://${UVICORN_HOST}:${UVICORN_PORT}/api/ai-readiness${NC}"
        echo -e "${GREEN}   API Docs: http://${UVICORN_HOST}:${UVICORN_PORT}/docs${NC}"
        ;;
    
    "stop")
        echo -e "${YELLOW}🛑 Stopping RAVEN Backend API...${NC}"
        
        if check_backend_running; then
            pid=$(cat "$BACKEND_PID_FILE")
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
            pid=$(cat "$BACKEND_PID_FILE")
            echo -e "${GREEN}✅ Running (PID: $pid)${NC}"
            echo -e "   URL: http://${UVICORN_HOST}:${UVICORN_PORT}"
            
            # Try to check AI readiness
            if command -v curl &> /dev/null; then
                local ai_status=$(curl -s http://${UVICORN_HOST}:${UVICORN_PORT}/api/ai-readiness | grep -o '"ready":[^,]*' 2>/dev/null)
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
                curl -s http://${UVICORN_HOST}:${UVICORN_PORT}/api/ai-readiness | jq .
            else
                curl -s http://${UVICORN_HOST}:${UVICORN_PORT}/api/ai-readiness
            fi
        else
            echo -e "${RED}❌ curl not found${NC}"
        fi
        ;;
    
    "test-health")
        echo -e "${YELLOW}🧪 Testing Backend Health...${NC}"
        if command -v curl &> /dev/null; then
            if command -v jq &> /dev/null; then
                curl -s http://${UVICORN_HOST}:${UVICORN_PORT}/ | jq .
            else
                curl -s http://${UVICORN_HOST}:${UVICORN_PORT}/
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
    
    "demo-start")
        echo -e "${GREEN}🎯 Starting Demo Environment...${NC}"
        
        # Load environment variables
        load_env
        
        # Create network if it doesn't exist
        docker network create raven-network 2>/dev/null || true
        
        echo -e "${YELLOW}   Starting Redis + Target Machine (Docker Compose)...${NC}"
        docker compose --profile demo up -d redis target-machine
        
        # Wait for services to be ready
        echo -e "${YELLOW}   Waiting for services to initialize...${NC}"
        sleep 3
        
        echo -e "${GREEN}✅ Demo environment started!${NC}"
        echo -e "${GREEN}   Redis:          ${REDIS_HOST}:${REDIS_PORT}${NC}"
        echo -e "${GREEN}   Target Web:     http://localhost:${TARGET_APACHE_PORT:-8080}${NC}"
        echo -e "${GREEN}   Target MySQL:   localhost:${TARGET_MYSQL_PORT:-3306}${NC}"
        echo -e "${GREEN}   Target FTP:     localhost:${TARGET_FTP_PORT:-2121}${NC}"
        echo -e "${GREEN}   Target SSH:     localhost:${TARGET_SSH_PORT:-2222}${NC}"
        echo ""
        echo -e "${YELLOW}💡 Next steps:${NC}"
        echo -e "${YELLOW}   1. Ensure .env has REDIS_HOST=localhost${NC}"
        echo -e "${YELLOW}   2. ./dev.sh start              # Start RAVEN backend${NC}"
        echo -e "${YELLOW}   3. Test scan: http://${UVICORN_HOST}:${UVICORN_PORT}/docs${NC}"
        echo -e "${YELLOW}   4. Target app: http://localhost:${TARGET_APACHE_PORT:-8080}${NC}"
        ;;
    
    "demo-stop")
        echo -e "${YELLOW}🛑 Stopping Demo Environment...${NC}"
        
        echo -e "${YELLOW}   Stopping Redis + Target Machine (Docker Compose)...${NC}"
        docker compose --profile demo stop redis target-machine
        docker compose --profile demo rm -f redis target-machine
        
        echo -e "${GREEN}✅ Demo environment stopped${NC}"
        echo -e "${YELLOW}💡 Tip: Use 'docker-start' for full containerized stack${NC}"
        ;;
    
    "demo-docker-start")
        echo -e "${GREEN}🎯 Starting Full Demo Environment (Docker)...${NC}"
        echo -e "${GREEN}   Equivalent to: docker compose --profile demo up${NC}"
        echo ""
        
        # Create network if it doesn't exist
        docker network create raven-network 2>/dev/null || true
        
        echo -e "${YELLOW}   Services starting:${NC}"
        echo -e "${YELLOW}   - Redis (job queue)${NC}"
        echo -e "${YELLOW}   - Backend API (port 8000)${NC}"
        echo -e "${YELLOW}   - Scanner Service (isolated, demo mode)${NC}"
        echo -e "${YELLOW}   - Target Machine (vulnerable test system)${NC}"
        echo -e "${YELLOW}   - Mitigator Service (LLM-enabled, demo mode)${NC}"
        echo ""
        
        docker compose --profile demo up -d
        
        # Wait for services to be ready
        echo -e "${YELLOW}   Waiting for services to initialize...${NC}"
        sleep 5
        
        echo -e "${GREEN}✅ Full demo environment started!${NC}"
        echo ""
        echo -e "${GREEN}   Services:${NC}"
        echo -e "${GREEN}   - Backend API:     http://localhost:8000${NC}"
        echo -e "${GREEN}   - API Docs:        http://localhost:8000/docs${NC}"
        echo -e "${GREEN}   - Target Web:      http://localhost:80${NC}"
        echo -e "${GREEN}   - Health Check:    http://localhost:8000/api/health${NC}"
        echo ""
        echo -e "${YELLOW}   View logs: ./dev.sh docker-logs${NC}"
        echo -e "${YELLOW}   Stop all:  ./dev.sh demo-docker-stop${NC}"
        ;;
    
    "demo-docker-stop")
        echo -e "${YELLOW}🛑 Stopping Full Demo Environment...${NC}"
        docker compose --profile demo down
        echo -e "${GREEN}✅ All demo services stopped${NC}"
        ;;
    
    "demo-stop")
    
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
        echo "  docker-start       - Start complete stack (Docker Compose, no profiles)"
        echo "  docker-stop        - Stop Docker Compose stack"
        echo "  docker-logs        - View Docker logs"
        echo "  docker-rebuild     - Rebuild Docker images from scratch"
        echo ""
        echo -e "${YELLOW}DEMO ENVIRONMENT (Hybrid - Redis + Backend local):${NC}"
        echo "  demo-start         - Start Redis + vulnerable target machine (Docker)"
        echo "  demo-stop          - Stop Redis + target machine"
        echo ""
        echo -e "${YELLOW}DEMO ENVIRONMENT (Full - All in Docker):${NC}"
        echo "  demo-docker-start  - Start complete demo stack (equals: docker compose --profile demo up)"
        echo "  demo-docker-stop   - Stop complete demo stack"
        echo ""
        echo -e "${YELLOW}EXAMPLES:${NC}"
        echo "  ./dev.sh start                # Start backend locally"
        echo "  ./dev.sh logs                 # View live logs"
        echo "  ./dev.sh test-ai              # Check AI readiness"
        echo "  ./dev.sh docker-start         # Start containerized (no profiles)"
        echo "  ./dev.sh demo-docker-start    # Full demo (all services in Docker)"
        echo ""
        echo -e "${GREEN}Quick Start (Demo - All Docker):${NC}"
        echo "  1. ./dev.sh demo-docker-start  # Start all services"
        echo "  2. curl http://localhost:8000  # Verify backend"
        echo "  3. http://localhost:8000/docs  # Open API docs"
        echo ""
        echo -e "${GREEN}Quick Start (Demo - Hybrid):${NC}"
        echo "  1. ./dev.sh demo-start         # Start Redis + target (Docker)"
        echo "  2. ./dev.sh start              # Start backend locally"
        echo "  3. curl http://localhost:8000  # Verify"
        echo ""
        echo -e "${GREEN}Quick Start (Production-like):${NC}"
        echo "  1. ./dev.sh docker-start       # Start all services (no profiles)"
        echo "  2. curl http://localhost:8000  # Test backend"
        echo ""
        ;;
esac
