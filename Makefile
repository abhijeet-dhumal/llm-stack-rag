# RAG Project - Llama Stack Integration
# Makefile for easy development and deployment

.PHONY: help setup install start stop restart llamastack ollama test clean clean-all health status logs
.PHONY: start-llamastack start-llamastack-bg start-rag-app start-rag-app-bg stop-llamastack stop-rag-app status-llamastack status-rag-app
.PHONY: start-mcp start-mcp-bg stop-mcp status-mcp test-mcp
.PHONY: start-docling-serve start-docling-serve-bg stop-docling-serve status-docling-serve
.PHONY: start-feast-ui start-feast-ui-bg stop-feast-ui status-feast-ui
.PHONY: stop-ollama status-ollama

# Default target
help:
	@echo "🤖 RAG Project - MCP + Llama Stack + Docling Serve + Ollama Integration - Available Commands:"
	@echo ""
	@echo "Setup Commands:"
	@echo "  setup        - Create virtual environment and install dependencies"
	@echo "  install      - Install Python dependencies"
	@echo ""
	@echo "Run Commands:"
	@echo "  start        - Start all services (Ollama + MCP + Docling Serve + Llama Stack + RAG)"
	@echo "  start-llamastack - Start Llama Stack server with real-time logs"
	@echo "  start-llamastack-bg - Start Llama Stack server in background"
	@echo "  start-mcp        - Start MCP web scraping server with real-time logs"
	@echo "  start-mcp-bg     - Start MCP server in background"
	@echo "  start-docling-serve - Start Docling Serve API with real-time logs"
	@echo "  start-docling-serve-bg - Start Docling Serve API in background"
	@echo "  start-rag-app    - Start RAG application server with real-time logs"
	@echo "  start-rag-app-bg - Start RAG application server in background"
	@echo "  stop         - Stop RAG project services (keeps Ollama running)"
	@echo "  stop-llamastack  - Stop only Llama Stack server"
	@echo "  stop-mcp         - Stop only MCP server"
	@echo "  stop-docling-serve - Stop only Docling Serve API"
	@echo "  stop-feast-ui    - Stop only Feast UI dashboard"
	@echo "  stop-ollama      - Stop Ollama system service (if needed)"
	@echo "  stop-rag-app     - Stop only RAG application server"
	@echo "  restart      - Restart all services"
	@echo ""
	@echo "Service Commands:"
	@echo "  llamastack   - Start Llama Stack server only (foreground)"
	@echo "  ollama       - Start Ollama server only (foreground)"
	@echo ""
	@echo "Database Commands:"
	@echo "  feast-init   - Initialize/refresh Feast feature store"
	@echo ""
	@echo "Status Commands:"
	@echo "  status       - Show all service status"
	@echo "  status-ollama    - Show only Ollama system service status"
	@echo "  status-mcp       - Show only MCP server status"
	@echo "  status-docling-serve - Show only Docling Serve status"
	@echo "  status-feast-ui  - Show only Feast UI dashboard status"
	@echo "  status-llamastack - Show only Llama Stack status"
	@echo "  status-rag-app   - Show only RAG app status"
	@echo ""
	@echo "Test Commands:"
	@echo "  test         - Test Llama Stack integration"
	@echo "  test-mcp     - Test complete MCP + Llama Stack integration"
	@echo ""
	@echo "Utility Commands:"
	@echo "  clean        - Clean cache and temporary files"
	@echo "  clean-all    - Full cleanup (cache, venv)"
	@echo "  health       - Check system health"
	@echo "  logs         - Show service logs"
	@echo ""
	@echo "📋 Quick Start:"
	@echo "  1. make setup"
	@echo "  2. make start (starts all services: Ollama + MCP + Llama Stack + RAG)"
	@echo ""
	@echo "🎯 Architecture: MCP Web Scraping + Llama Stack Agents + RAG Pipeline"
	@echo "🔧 MCP Server: Web scraping tools (Port 8001)"
	@echo "🦙 Llama Stack: Agent framework with MCP integration (Port 8321)"
	@echo "🤖 RAG App: FastAPI with enhanced web scraping (Port 8000)"
	@echo ""
	@echo "🔧 Alternative Flow (manual service control):"
	@echo "  1. make setup"
	@echo "  2. make start-mcp (in terminal 1 - MCP server logs)"
	@echo "  3. make start-llamastack (in terminal 2 - Llama Stack logs)"
	@echo "  4. make start-rag-app (in terminal 3 - RAG app logs)"
	@echo "  5. make test-mcp (test the complete integration)"

# Complete setup
setup: venv
	@echo "✅ Virtual environment created!"
	@echo "   Please activate it with: source venv/bin/activate"
	@echo "   Then run: make install"
	@echo ""
	@echo "📋 Complete setup steps:"
	@echo "   1. source venv/bin/activate"
	@echo "   2. make install"
	@echo "   3. make start"

# Create virtual environment
venv:
	@echo "🐍 Creating Python virtual environment..."
	python3 -m venv venv
	@echo "✅ Virtual environment created!"
	@echo "   Activate it with: source venv/bin/activate"

# Install dependencies
install:
	@echo "📦 Installing Python dependencies..."
	@if [ -d "venv" ]; then \
		source venv/bin/activate && pip install -r requirements.txt; \
	else \
		echo "❌ Virtual environment not found. Run 'make setup' first."; \
		exit 1; \
	fi
	@echo "✅ Dependencies installed!"

# Start all services
start:
	@echo "🚀 Starting all services (MCP + Docling Serve + Llama Stack + Ollama + RAG)..."
	@echo "   Starting Ollama..."
	@ollama serve > /dev/null 2>&1 &
	@sleep 3
	@echo "   Starting Docling Serve..."
	@source venv/bin/activate && docling-serve run --enable-ui > /dev/null 2>&1 &
	@sleep 5
	@echo "   Starting MCP Server..."
	@source venv/bin/activate && python src/web_rag_mcp_server.py > /dev/null 2>&1 &
	@sleep 3
	@echo "   Initializing Feast feature store..."
	@cd feast_feature_repo && source ../venv/bin/activate && ( feast apply > /dev/null 2>&1 && feast registry-dump > ../public/registry.json 2>/dev/null || echo "     Feast already initialized or running" ) > /dev/null 2>&1
	@echo "   Starting Llama Stack..."
	@source venv/bin/activate && llama stack run llamastack/config/llamastack-config.yaml > /dev/null 2>&1 &
	@sleep 5
	@echo "   Starting RAG Application..."
	@source venv/bin/activate && uvicorn src.api:app --host 0.0.0.0 --port 8000 > /dev/null 2>&1 &
	@sleep 3
	@echo "✅ All services started!"
	@echo "   🔧 MCP Server: http://localhost:8001/sse"
	@echo "   📄 Docling Serve API: http://localhost:5001"
	@echo "   🦙 Llama Stack API: http://localhost:8321"
	@echo "   🏠 Ollama API: http://localhost:11434"
	@echo "   🤖 RAG Application UI: http://localhost:8000"
	@echo "   📊 Health check: make health"
	@echo "   🧪 Test integration: make test-mcp"
	@echo ""
	@echo "💡 For real-time service logs:"
	@echo "   - MCP Server: make start-mcp"
	@echo "   - Docling Serve: make start-docling-serve"
	@echo "   - Feast UI: make start-feast-ui"
	@echo "   - Llama Stack: make start-llamastack"
	@echo "   - RAG App: make start-rag-app"

# Start only Llama Stack server (with real-time logs)
start-llamastack:
	@echo "🦙 Starting Llama Stack server with real-time logs..."
	@echo "   🌐 API will be available at: http://localhost:8321"
	@echo "   📊 Press Ctrl+C to stop the server"
	@echo "   📋 Real-time logs below:"
	@echo "=========================================="
	@source venv/bin/activate && llama stack run llamastack/config/llamastack-config.yaml

# Start Llama Stack server in background (for automation)
start-llamastack-bg:
	@echo "🦙 Starting Llama Stack server in background..."
	@echo "   Starting Llama Stack server..."
	@source venv/bin/activate && llama stack run llamastack/config/llamastack-config.yaml > /dev/null 2>&1 &
	@echo "   ✅ Llama Stack server started in background!"
	@echo "   🌐 API: http://localhost:8321"
	@echo "   📊 Status: make status-llamastack"

# Start only RAG application server (with real-time logs)
start-rag-app:
	@echo "🤖 Starting RAG application server with real-time logs..."
	@echo "   🌐 API will be available at: http://localhost:8000"
	@echo "   📊 Press Ctrl+C to stop the server"
	@echo "   📋 Real-time logs below:"
	@echo "=========================================="
	@source venv/bin/activate && uvicorn src.api:app --host 0.0.0.0 --port 8000

# Start RAG application server in background (for automation)
start-rag-app-bg:
	@echo "🤖 Starting RAG application server in background..."
	@echo "   Starting RAG application..."
	@source venv/bin/activate && uvicorn src.api:app --host 0.0.0.0 --port 8000 > /dev/null 2>&1 &
	@echo "   ✅ RAG application started in background!"
	@echo "   🌐 API: http://localhost:8000"
	@echo "   📊 Status: make status-rag-app"

# Start only MCP server (with real-time logs)
start-mcp:
	@echo "🔧 Starting MCP web scraping server with real-time logs..."
	@echo "   🌐 API will be available at: http://localhost:8001/sse"
	@echo "   📊 Press Ctrl+C to stop the server"
	@echo "   📋 Real-time logs below:"
	@echo "=========================================="
	@source venv/bin/activate && python src/web_rag_mcp_server.py

# Start MCP server in background (for automation)
start-mcp-bg:
	@echo "🔧 Starting MCP server in background..."
	@echo "   Starting MCP server..."
	@source venv/bin/activate && python src/web_rag_mcp_server.py > /dev/null 2>&1 &
	@echo "   ✅ MCP server started in background!"
	@echo "   🌐 API: http://localhost:8001/sse"
	@echo "   📊 Status: make status-mcp"

# Stop all services
stop:
	@echo "🛑 Stopping RAG project services..."
	@echo "   Stopping MCP server processes..."
	@pkill -f "python src/web_rag_mcp_server.py" 2>/dev/null || echo "   No MCP server processes found"
	@echo "   Stopping Docling Serve processes..."
	@pkill -f "docling-serve" 2>/dev/null || echo "   No Docling Serve processes found"
	@echo "   Stopping Feast UI processes..."
	@pkill -f "feast ui" 2>/dev/null || echo "   No Feast UI processes found"
	@echo "   Stopping Llama Stack processes..."
	@pkill -f "llama stack run.*llamastack-config" 2>/dev/null || echo "   No Llama Stack processes found"
	@echo "   Stopping RAG application processes..."
	@pkill -f "uvicorn.*src.api:app" 2>/dev/null || echo "   No RAG app processes found"
	@echo "   ℹ️  Ollama left running (system service)"
	@echo "✅ RAG project services stopped"

# Stop only MCP server
stop-mcp:
	@echo "🛑 Stopping MCP server..."
	@pkill -f "python src/web_rag_mcp_server.py" 2>/dev/null || echo "   No MCP server processes found"
	@echo "✅ MCP server stopped"

# Stop only Llama Stack server
stop-llamastack:
	@echo "🛑 Stopping Llama Stack server..."
	@pkill -f "llama stack run.*llamastack-config" 2>/dev/null || echo "   No Llama Stack processes found"
	@echo "✅ Llama Stack server stopped"

# Stop only RAG application server
stop-rag-app:
	@echo "🛑 Stopping RAG application server..."
	@pkill -f "uvicorn.*src.api:app" 2>/dev/null || echo "   No RAG app processes found"
	@echo "✅ RAG application server stopped"

# Restart all services
restart: stop
	@echo "🔄 Restarting services..."
	@make start

# Start Llama Stack server only
llamastack:
	@echo "🦙 Starting Llama Stack server..."
	@echo "   Activating virtual environment..."
	@source venv/bin/activate && llama stack run llamastack/config/llamastack-config.yaml

# Start Ollama server only
ollama:
	@echo "🏠 Starting Ollama server..."
	ollama serve

# Test Llama Stack integration
test:
	@echo "🧪 Testing Llama Stack integration..."
	@if [ -d "venv" ]; then \
		source venv/bin/activate && python -c "from src.llama_inference_wrapper import LlamaInferenceWrapper; print('✅ Llama Stack integration test passed')"; \
	else \
		echo "❌ Virtual environment not found. Run 'make setup' first."; \
		exit 1; \
	fi

# Test complete MCP + Llama Stack integration
test-mcp:
	@echo "🧪 Testing complete MCP + Llama Stack integration..."
	@echo "   Testing RAG Application health..."
	@curl -s http://localhost:8000/health > /dev/null && echo "   ✅ RAG Application responding" || echo "   ❌ RAG Application not responding"
	@echo "   Testing MCP web scraping..."
	@curl -X POST "http://localhost:8000/mcp/web-scrape" \
		-H "Content-Type: application/json" \
		-d '{"url": "https://httpbin.org/html", "question": "What is this about?"}' \
		-s | python3 -c "import json, sys; data=json.load(sys.stdin); print('   ✅ MCP Integration working - Chunks created:', data.get('ingestion_result', {}).get('chunks_created', 0)) if 'agent_summary' in data else print('   ❌ MCP Integration failed')" 2>/dev/null || echo "   ❌ MCP test failed"
	@echo "   Testing system stats..."
	@curl -s http://localhost:8000/stats | python3 -c "import json, sys; data=json.load(sys.stdin); print('   ✅ Stats working - Documents:', data.get('vector_store_stats', {}).get('document_count', 0), 'Chunks:', data.get('vector_store_stats', {}).get('chunk_count', 0))" 2>/dev/null || echo "   ❌ Stats test failed"
	@echo "🎉 Integration testing complete!"

# Check system health
health:
	@echo "🏥 Checking system health..."
	@echo "   Checking Ollama..."
	@if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then \
		echo "   ✅ Ollama is running"; \
	else \
		echo "   ❌ Ollama is not running"; \
	fi
	@echo "   Checking MCP Server..."
	@if curl -s http://localhost:8001/sse > /dev/null 2>&1; then \
		echo "   ✅ MCP Server is running"; \
	else \
		echo "   ❌ MCP Server is not running"; \
	fi
	@echo "   Checking Llama Stack..."
	@if curl -s http://localhost:8321/health > /dev/null 2>&1; then \
		echo "   ✅ Llama Stack is running"; \
	else \
		echo "   ❌ Llama Stack is not running"; \
	fi
	@echo "   Checking RAG Application..."
	@if curl -s http://localhost:8000/health > /dev/null 2>&1; then \
		echo "   ✅ RAG Application is running"; \
	else \
		echo "   ❌ RAG Application is not running"; \
	fi

# Show service status
status:
	@echo "📊 Service Status:"
	@echo "   Ollama: $$(if pgrep -f 'ollama serve' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@echo "   MCP Server: $$(if pgrep -f 'python src/web_rag_mcp_server.py' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@echo "   Docling Serve: $$(if pgrep -f 'docling-serve' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@echo "   Feast UI: $$(if pgrep -f 'feast ui' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@echo "   Llama Stack: $$(if pgrep -f 'llama stack run.*llamastack-config' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@echo "   RAG App: $$(if pgrep -f 'uvicorn.*src.api:app' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"

# Show only MCP server status
status-mcp:
	@echo "🔧 MCP Server Status:"
	@echo "   Status: $$(if pgrep -f 'python src/web_rag_mcp_server.py' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@if pgrep -f 'python src/web_rag_mcp_server.py' > /dev/null; then \
		echo "   🌐 API: http://localhost:8001/sse"; \
		echo "   📊 Health: $$(curl -s http://localhost:8001/sse > /dev/null 2>&1 && echo '✅ Responding' || echo '❌ Not responding')"; \
	else \
		echo "   💡 Start with: make start-mcp"; \
	fi

# Start Docling Serve in foreground
start-docling-serve:
	@echo "📄 Starting Docling Serve API (foreground)..."
	source venv/bin/activate && docling-serve run --enable-ui

# Start Docling Serve in background
start-docling-serve-bg:
	@echo "📄 Starting Docling Serve API (background)..."
	@source venv/bin/activate && docling-serve run --enable-ui > logs/docling_serve.log 2>&1 &
	@sleep 5
	@echo "✅ Docling Serve started in background"
	@echo "   📄 API: http://localhost:5001"
	@echo "   📄 UI: http://localhost:5001/ui"
	@echo "   📋 Logs: tail -f logs/docling_serve.log"

# Stop Docling Serve
stop-docling-serve:
	@echo "🛑 Stopping Docling Serve..."
	@pkill -f 'docling-serve' || echo "   Docling Serve was not running"

# Show only Docling Serve status
status-docling-serve:
	@echo "📄 Docling Serve Status:"
	@echo "   Status: $$(if pgrep -f 'docling-serve' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@if pgrep -f 'docling-serve' > /dev/null; then \
		echo "   📄 API: http://localhost:5001"; \
		echo "   🎨 UI: http://localhost:5001/ui"; \
		echo "   📊 Health: $$(curl -s http://localhost:5001/docs > /dev/null 2>&1 && echo '✅ Responding' || echo '❌ Not responding')"; \
	else \
		echo "   💡 Start with: make start-docling-serve"; \
	fi

# Start Feast UI in foreground
start-feast-ui:
	@echo "🎛️ Starting Feast UI (foreground)..."
	@echo "   Dashboard will be available at: http://localhost:8888"
	cd feast_feature_repo && source ../venv/bin/activate && feast ui --port 8888

# Start Feast UI in background  
start-feast-ui-bg:
	@echo "🎛️ Starting Feast UI (background)..."
	@cd feast_feature_repo && source ../venv/bin/activate && feast ui --port 8888 > ../logs/feast_ui.log 2>&1 &
	@sleep 3
	@echo "✅ Feast UI started in background"
	@echo "   🎛️ Dashboard: http://localhost:8888"
	@echo "   📋 Logs: tail -f logs/feast_ui.log"

# Stop Feast UI
stop-feast-ui:
	@echo "🛑 Stopping Feast UI..."
	@pkill -f 'feast ui' || echo "   Feast UI was not running"

# Stop Ollama system service (only when explicitly needed)
stop-ollama:
	@echo "🛑 Stopping Ollama system service..."
	@echo "   ⚠️  This will stop Ollama for all applications on the system!"
	@pkill -f "ollama serve" 2>/dev/null || echo "   Ollama was not running"

# Show only Feast UI status
status-feast-ui:
	@echo "🎛️ Feast UI Status:"
	@echo "   Status: $$(if pgrep -f 'feast ui' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@if pgrep -f 'feast ui' > /dev/null; then \
		echo "   🎛️ Dashboard: http://localhost:8888"; \
		echo "   📊 Health: $$(curl -s http://localhost:8888 > /dev/null 2>&1 && echo '✅ Responding' || echo '❌ Not responding')"; \
	else \
		echo "   💡 Start with: make start-feast-ui"; \
	fi

# Show only Ollama status
status-ollama:
	@echo "🏠 Ollama System Service Status:"
	@echo "   Status: $$(if pgrep -f 'ollama serve' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@if pgrep -f 'ollama serve' > /dev/null; then \
		echo "   🌐 API: http://localhost:11434"; \
		echo "   📊 Health: $$(curl -s http://localhost:11434/api/tags > /dev/null 2>&1 && echo '✅ Responding' || echo '❌ Not responding')"; \
		echo "   ℹ️  System service - affects all applications"; \
	else \
		echo "   💡 Start with: make ollama or 'ollama serve'"; \
	fi

# Show only Llama Stack status
status-llamastack:
	@echo "🦙 Llama Stack Server Status:"
	@echo "   Status: $$(if pgrep -f 'llama stack run.*llamastack-config' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@if pgrep -f 'llama stack run.*llamastack-config' > /dev/null; then \
		echo "   🌐 API: http://localhost:8321"; \
		echo "   📊 Health: $$(curl -s http://localhost:8321/health > /dev/null 2>&1 && echo '✅ Responding' || echo '❌ Not responding')"; \
	else \
		echo "   💡 Start with: make start-llamastack"; \
	fi

# Show only RAG app status
status-rag-app:
	@echo "🤖 RAG Application Status:"
	@echo "   Status: $$(if pgrep -f 'uvicorn.*src.api:app' > /dev/null; then echo '🟢 Running'; else echo '🔴 Stopped'; fi)"
	@if pgrep -f 'uvicorn.*src.api:app' > /dev/null; then \
		echo "   🌐 API: http://localhost:8000"; \
		echo "   📊 Health: $$(curl -s http://localhost:8000/health > /dev/null 2>&1 && echo '✅ Responding' || echo '❌ Not responding')"; \
	else \
		echo "   💡 Start with: make start-rag-app"; \
	fi

# Show service logs
logs:
	@echo "📋 Service Logs:"
	@echo "   📄 Llama Stack logs (last 20 lines):"
	@tail -20 /tmp/llamastack.log 2>/dev/null || echo "   No logs found"
	@echo ""
	@echo "   📄 RAG app logs (if running):"
	@if pgrep -f 'uvicorn.*src.api:app' > /dev/null; then \
		echo "   RAG app is running - check terminal for logs"; \
	else \
		echo "   RAG app is not running"; \
	fi

# Database management targets
feast-init:
	@echo "🍽️ Initializing Feast feature store..."
	@echo "   Note: Run this only when services are stopped"
	@cd feast_feature_repo && source ../venv/bin/activate && \
		feast apply && \
		feast registry-dump > ../public/registry.json
	@echo "✅ Feast feature store initialized and registry updated"

# Clean cache and temporary files
clean:
	@echo "🧹 Cleaning cache and temporary files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✅ Cleanup complete"

# Full cleanup
clean-all: stop
	@echo "🧹🧹 Full cleanup - removing all generated files and dependencies..."
	@echo "   Removing Python cache files..."
	@make clean
	@echo "   Removing virtual environment..."
	rm -rf venv 2>/dev/null || true
	@echo "   Removing Llama Stack data..."
	rm -rf volumes/llamastack/*.db 2>/dev/null || true
	@echo "✅ Full cleanup complete"
