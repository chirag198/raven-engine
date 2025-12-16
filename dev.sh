#!/bin/bash

# ========================================
# DEVELOPMENT HELPER SCRIPT
# ========================================

case "$1" in
    "start")
        echo "🚀 Starting development environment..."
        docker-compose -f docker-compose.dev.yml up -d
        echo "✅ Development environment started!"
        echo "   Frontend: http://localhost:3000"
        echo "   Backend:  http://localhost:8000"
        echo "   Target:   http://localhost:8080"
        ;;
    
    "stop")
        echo "🛑 Stopping development environment..."
        docker-compose -f docker-compose.dev.yml down
        echo "✅ Development environment stopped!"
        ;;
    
    "restart")
        echo "🔄 Restarting development environment..."
        docker-compose -f docker-compose.dev.yml down
        docker-compose -f docker-compose.dev.yml up -d
        echo "✅ Development environment restarted!"
        ;;
    
    "rebuild")
        echo "🔨 Rebuilding containers..."
        docker-compose -f docker-compose.dev.yml down
        docker-compose -f docker-compose.dev.yml build --no-cache
        docker-compose -f docker-compose.dev.yml up -d
        echo "✅ Containers rebuilt!"
        ;;
    
    "logs")
        docker-compose -f docker-compose.dev.yml logs -f
        ;;
    
    "clean")
        echo "🧹 Cleaning up Docker resources..."
        docker-compose -f docker-compose.dev.yml down -v
        docker system prune -f
        echo "✅ Cleanup complete!"
        ;;
    
    *)
        echo "🛠️  Development Helper Script"
        echo ""
        echo "Usage: ./dev.sh [command]"
        echo ""
        echo "Commands:"
        echo "  start    - Start development environment"
        echo "  stop     - Stop development environment"
        echo "  restart  - Restart services (quick)"
        echo "  rebuild  - Full rebuild (slow, use only when needed)"
        echo "  logs     - View container logs"
        echo "  clean    - Clean up Docker resources"
        echo ""
        echo "For code changes, just edit files - they're live mounted!"
        ;;
esac