#!/bin/bash

# ========================================
# DEVELOPMENT HELPER SCRIPT
# Updated for reorganized structure
# ========================================

# Use new compose location
COMPOSE_DIR="infra/compose"
COMPOSE_FILE="docker-compose.dev.yml"

case "$1" in
    "start")
        echo "🚀 Starting development environment..."
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" up -d
        cd - > /dev/null
        echo "✅ Development environment started!"
        echo "   Frontend: http://localhost:3000"
        echo "   Backend API:  http://localhost:8000"
        echo "   Scanner Gateway: http://localhost:8100"
        echo "   CodeQL: http://localhost:5001"
        echo "   Target:   http://localhost:8080"
        ;;
    
    "stop")
        echo "🛑 Stopping development environment..."
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" down
        cd - > /dev/null
        echo "✅ Development environment stopped!"
        ;;
    
    "restart")
        echo "🔄 Restarting development environment..."
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" down
        docker compose -f "$COMPOSE_FILE" up -d
        cd - > /dev/null
        echo "✅ Development environment restarted!"
        ;;
    
    "rebuild")
        echo "🔨 Rebuilding containers..."
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" down
        docker compose -f "$COMPOSE_FILE" build --no-cache
        docker compose -f "$COMPOSE_FILE" up -d
        cd - > /dev/null
        echo "✅ Containers rebuilt!"
        ;;
    
    "logs")
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" logs -f
        ;;
    
    "logs-pinger")
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" logs -f pinger
        cd - > /dev/null
        ;;
    
    "logs-backend")
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" logs -f backend-api
        cd - > /dev/null
        ;;
    
    "logs-scanner")
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" logs -f scanner-gateway
        cd - > /dev/null
        ;;
    
    "logs-redis")
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" logs -f redis
        cd - > /dev/null
        ;;
    
    "clean")
        echo "🧹 Cleaning up Docker resources..."
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" down -v
        cd - > /dev/null
        docker system prune -f
        echo "✅ Cleanup complete!"
        ;;
    
    "status")
        echo "📊 Service Status:"
        cd "$COMPOSE_DIR"
        docker compose -f "$COMPOSE_FILE" ps
        cd - > /dev/null
        ;;
    
    *)
        echo "🛠️  Development Helper Script"
        echo ""
        echo "Usage: ./dev.sh [command]"
        echo ""
        echo "Commands:"
        echo "  start        - Start development environment"
        echo "  stop         - Stop development environment"
        echo "  restart      - Restart development environment"
        echo "  rebuild      - Rebuild containers from scratch"
        echo "  logs         - View all service logs"
        echo "  logs-pinger  - View pinger logs only"
        echo "  logs-backend - View backend API logs only"
        echo "  logs-scanner - View scanner gateway logs only"
        echo "  logs-redis   - View redis logs only"
        echo "  status       - Show service status"
        echo "  clean        - Clean up Docker resources"
        echo ""
        echo "Examples:"
        echo "  ./dev.sh start        # Start environment"
        echo "  ./dev.sh logs-backend # View backend logs"
        echo ""
        echo "For code changes, just edit files - they're live mounted!"
        ;;
esac