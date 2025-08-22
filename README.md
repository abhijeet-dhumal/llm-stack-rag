# 🚀 Advanced RAG Pipeline with Complete Llama Stack Integration

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-green.svg)](https://fastapi.tiangolo.com/)
[![Llama Stack](https://img.shields.io/badge/Llama%20Stack-Latest-red.svg)](https://github.com/meta-llama/llama-stack)
[![Ollama](https://img.shields.io/badge/Ollama-Latest-orange.svg)](https://ollama.com/)
[![Feast](https://img.shields.io/badge/Feast-0.51.0-purple.svg)](https://feast.dev/)
[![Milvus](https://img.shields.io/badge/Milvus--Lite-2.3.0-blue.svg)](https://milvus.io/)

A **production-ready** Retrieval-Augmented Generation (RAG) pipeline with **complete Llama Stack ecosystem integration**. Features **5/5 Llama Stack APIs**, enterprise-grade safety, advanced telemetry, MCP tool integration, and comprehensive document processing capabilities.

## 📸 Web Interface

### Main Dashboard
![Query Results](sample_docs/ui_screenshots/query_results_sources.png)
*Main dashboard showing query results with context-aware responses, source citations, and relevance scoring*

### Document Processing Pipeline
![Document Processing](sample_docs/ui_screenshots/document_processing_pipeline.png)
*Document processing workflow showing upload progress, chunking process, and embedding generation*

### System Dashboard Statistics & Monitoring
![Dashboard Interface](sample_docs/ui_screenshots/system_stats_monitoring.png)
*System statistics dashboard displaying real-time metrics, document counts, and performance indicators*

### QnA
![Upload Interface](sample_docs/ui_screenshots/document_upload_management.png)
*Question and Answer interface with query input, response display, and document source references*

### Query Interface
![Query Interface](sample_docs/ui_screenshots/main_dashboard_query.png)
*Primary query interface with smart question processing and real-time response generation*

## 🏗️ System Architecture

```mermaid
graph TB
    UI[🌐 Web Interface<br/>localhost:8000] --> API[🚀 FastAPI Server<br/>Main RAG Application]
    
    API --> LS[📚 Llama Stack Server<br/>Port: 8321<br/>5/5 APIs Integrated]
    API --> MCP[🔧 MCP Server<br/>Port: 8001<br/>Tool Runtime]
    API --> DOC[📄 Docling Serve<br/>Port: 5001<br/>Document Processing]
    API --> FEAST[🧠 Feast Feature Store<br/>Vector Management]
    
    LS --> |Inference API| OLLAMA[🤖 Ollama<br/>Port: 11434<br/>llama3.2:3b + llama-guard3:1b]
    LS --> |Safety API| SAFETY[🛡️ Safety Shield<br/>Content Filtering]
    LS --> |Telemetry API| TELEM[📊 OpenTelemetry<br/>Performance Monitoring]
    LS --> |Vector_IO API| FAISS[🔍 FAISS Provider<br/>Vector Operations]
    LS --> |Files API| FILES[📁 Local FileSystem<br/>Native File Management]
    
    FEAST --> MILVUS[🗄️ Milvus-Lite<br/>768-dim Vectors<br/>nomic-embed-text-v1]
    
    MCP --> |Tools| WEB[🌐 Web Scraping]
    MCP --> |Tools| RAG[📚 RAG Operations]
    
    DOC --> |Processing| PDF[📄 PDF Parser]
    DOC --> |Processing| DOCX[📝 DOCX Parser]
    DOC --> |Processing| MD[📋 Markdown Parser]
```

### 🔗 **Complete Llama Stack Integration (5/5 APIs)**
- **🧠 Inference API**: LLM text generation via Ollama
- **🛡️ Safety API**: Llama Guard content filtering with configurable shields
- **📊 Telemetry API**: OpenTelemetry tracing and performance metrics  
- **🔍 Vector_IO API**: FAISS-based vector storage and similarity search
- **📁 Files API**: Native file management and metadata storage

### 🔄 Enhanced Processing Flow

```
📄 Document Upload (Web UI / Files API)
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│            🛡️ Safety Input Validation                      │
│      Llama Guard Shield → Content Safety Check             │
└─────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│         📄 Advanced Document Processing                     │
│                                                             │
│ 1. Docling Serve → 2. Smart Parsing → 3. Text Extraction   │
│ 4. Intelligent Chunking → 5. Metadata Enrichment           │
└─────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│              🧠 Vector Processing Pipeline                  │
│                                                             │
│ 1. nomic-embed-text-v1 → 2. 768-dim Embeddings             │
│ 3. Feast Feature Store → 4. Milvus-Lite Storage            │
│ 5. FAISS Indexing → 6. Vector_IO API Registration          │
└─────────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│                🔍 Intelligent Query Processing              │
│                                                             │
│ 1. Safety Validation → 2. Telemetry Tracing                │
│ 3. Vector Search → 4. Context Retrieval                    │
│ 5. LLM Generation → 6. Output Safety Check                 │
│ 7. Performance Logging → 8. Response Return                │
└─────────────────────────────────────────────────────────────┘
```

## ✨ Key Features

### 🎯 **Llama Stack Ecosystem (5/5 APIs)**
- 🧠 **Inference API** - Native LLM integration with Ollama backend
- 🛡️ **Safety API** - Llama Guard content filtering with configurable shields
- 📊 **Telemetry API** - OpenTelemetry tracing, metrics, and performance monitoring
- 🔍 **Vector_IO API** - FAISS-based vector operations and similarity search
- 📁 **Files API** - Native file management with metadata tracking

### 🎯 **Core Enterprise Capabilities**
- 🏪 **Enterprise Feature Store** - Feast for advanced feature management & serving
- 🚀 **High-Performance Vector DB** - Milvus-lite with 768-dimensional vectors
- 🤖 **Advanced LLM Stack** - llama3.2:3b + llama-guard3:1b dual model setup
- 🧠 **Smart Embeddings** - nomic-ai/nomic-embed-text-v1 (768 dimensions)
- 🔒 **100% Local Processing** - Enterprise-grade privacy, no external data transfer
- 🌐 **Modern Web UI** - Real-time monitoring with 5 integrated dashboards

### 🛡️ **Enterprise Safety & Security**
- **Configurable Safety Shields** - Primary/fallback shield configuration
- **Input/Output Validation** - Dual-layer content filtering
- **Graceful Fallback Behavior** - Allow/Block/Warn safety policies
- **Real-time Safety Monitoring** - Live safety validation metrics
- **Configurable Thresholds** - Adjustable safety confidence levels

### 📄 **Advanced Document Processing**
- **Docling Serve Integration** - Enterprise-grade document parsing (Port 5001)
- **Multi-format Support** - PDF, DOCX, Markdown, Text with advanced extraction
- **Intelligent Chunking** - Smart segmentation with contextual overlap
- **Files API Management** - Native Llama Stack file operations
- **Metadata Enrichment** - Comprehensive document metadata tracking
- **Real-time Processing** - Live feedback with progress indicators

### 🔍 **Intelligent Query & Retrieval**
- **Semantic Vector Search** - 768-dimensional similarity matching
- **Safety-Filtered Responses** - Llama Guard validated outputs
- **Telemetry-Traced Operations** - Full request/response monitoring
- **Context-aware Generation** - LLM with retrieved document context
- **Source Attribution** - Detailed citations with confidence scores
- **Configurable Limits** - Flexible result count and context sizing

### 🛠️ **MCP Tool Integration**
- **Web Scraping Tools** - Advanced content extraction and processing
- **RAG Operation Tools** - Document ingestion and query tools
- **Model Context Protocol** - Standardized tool runtime (Port 8001)
- **Dynamic Tool Discovery** - Auto-registration of available tools
- **Tool Chain Execution** - Complex multi-step operations

### 📊 **Performance Monitoring & Telemetry**
- **OpenTelemetry Integration** - Enterprise-grade observability
- **Real-time Metrics** - Request volume, response times, error rates
- **Performance Dashboards** - Live system statistics and health monitoring
- **Trace Analysis** - Complete request lifecycle tracking
- **Custom Metrics** - Configurable performance indicators

## 🛠️ Tech Stack

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| **🚀 Core Framework** | FastAPI | 0.104.1+ | REST API & Web UI |
| **🦙 LLM Orchestration** | Llama Stack | Latest | 5 API ecosystem integration |
| **🏪 Feature Store** | Feast | 0.51.0+ | Vector feature management |
| **🗄️ Vector Database** | Milvus-lite | 2.3.0+ | 768-dim vector storage |
| **🤖 LLM Engine** | Ollama | Latest | Local model serving |
| **🧠 Primary LLM** | llama3.2:3b | 3B params | Text generation & reasoning |
| **🛡️ Safety Model** | llama-guard3:1b | 1B params | Content safety validation |
| **🔤 Embedding Model** | nomic-ai/nomic-embed-text-v1 | 768 dims | Document & query embeddings |
| **🔧 Tool Runtime** | Model Context Protocol | Latest | Standardized tool integration |
| **📄 Document Parser** | Docling Serve | Latest | Advanced document processing |
| **📊 Observability** | OpenTelemetry | Latest | Tracing & performance metrics |
| **🐳 Container Engine** | Podman/Docker | Latest | Production deployment |

### 🌟 **Service Architecture**
| Service | Port | Purpose | Technology |
|---------|------|---------|------------|
| **Main Application** | 8000 | RAG Pipeline API | FastAPI |
| **Llama Stack Server** | 8321 | LLM Orchestration | Llama Stack |
| **MCP Tool Server** | 8001 | Tool Runtime | Model Context Protocol |
| **Docling Serve** | 5001 | Document Processing | Docling |
| **Ollama Engine** | 11434 | Model Serving | Ollama |

## 📋 Prerequisites

- **Python 3.12+** (required)
- **Poetry** (recommended) or pip (alternative)
- **Ollama** (for LLM and safety model serving)
- **Llama Stack** (for 5 API ecosystem integration)
- **At least 12GB RAM** (16GB+ recommended for optimal performance)
- **15GB+ disk space** (for models, vectors, and data)
- **5 available ports** (8000, 8321, 8001, 5001, 11434)

## 🚀 Quick Start

### 1. **Clone and Setup**

#### Option A: Poetry (Recommended)
```bash
# Clone the repository
git clone <repo-url>
cd rag-project

# Install Poetry (if not already installed)
curl -sSL https://install.python-poetry.org | python3 -

# Install dependencies with Poetry
poetry install --with=test,lint

# Activate virtual environment
poetry shell
```

#### Option B: Traditional pip
```bash
# Clone the repository
git clone <repo-url>
cd rag-project

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt
```

### 2. **Initialize Feast Feature Store**

```bash
# Initialize Feast feature store
cd feast_feature_repo
feast apply
cd ..
```

### 3. **Install and Start Required Services**

#### **3.1. Ollama Setup**
```bash
# Start Ollama (in a separate terminal)
ollama serve

# Pull required models
ollama pull llama3.2:3b          # Primary LLM (3B parameters)
ollama pull llama-guard3:1b      # Safety model (1B parameters)

# Verify models are available
ollama list
```

#### **3.2. Llama Stack Setup**
```bash
# Install Llama Stack (if not already installed)
pip install llama-stack

# Start Llama Stack server (in a separate terminal)
cd llamastack
llama-stack-client run --config llamastack-config.yaml

# Verify Llama Stack is running
curl http://localhost:8321/health
```

#### **3.3. MCP Server Setup**
```bash
# Start MCP server (in a separate terminal)
python web_rag_mcp_server.py

# Verify MCP server is running
curl http://localhost:8001/health
```

#### **3.4. Docling Serve Setup**
```bash
# Start Docling Serve (in a separate terminal) 
make start-docling-serve-bg

# Or manually:
# docling-serve --port 5001

# Verify Docling Serve is running
curl http://localhost:5001/health
```

### 4. **Start the RAG Pipeline**

**⚠️ Important**: Ensure all services from step 3 are running before starting the main application.

#### With Poetry:
```bash
# Development mode (auto-reload)
make dev
# or
poetry run uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload

# Production mode
make run
# or
poetry run uvicorn src.api:app --host 0.0.0.0 --port 8000
```

#### With pip:
```bash
# Start the FastAPI server
uvicorn src.api:app --host 0.0.0.0 --port 8000
```

### 5. **Access the Application**

#### **🌐 Web Interfaces**
- **Main RAG Application**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Llama Stack Dashboard**: http://localhost:8321/docs

#### **🔍 Health Checks**
```bash
# Check all services are running
curl http://localhost:8000/health    # Main application
curl http://localhost:8321/health    # Llama Stack
curl http://localhost:8001/health    # MCP Server
curl http://localhost:5001/health    # Docling Serve
curl http://localhost:11434/api/tags # Ollama models
```

## 🔧 API Reference

### Health Check
```bash
curl -X GET "http://localhost:8000/health"
```
**Enhanced Response:**
```json
{
  "status": "healthy",
  "feast_store": true,
  "milvus_connection": true,
  "embedding_model": true,
  "llama_stack": {
    "server_running": true,
    "inference_available": true,
    "safety_available": true,
    "telemetry_available": true,
    "vector_io_available": true,
    "files_available": true,
    "server_url": "http://localhost:8321"
  },
  "safety": {
    "middleware_initialized": true,
    "llama_guard_available": true,
    "model": "llama-guard3:1b"
  },
  "services": {
    "mcp_server": true,
    "docling_serve": true,
    "ollama_engine": true
  },
  "message": "Enterprise RAG pipeline with complete Llama Stack integration"
}
```

### System Statistics
```bash
curl -X GET "http://localhost:8000/stats"
```
**Enhanced Response:**
```json
{
  "pipeline_status": "ready",
  "embedding_model": "nomic-ai/nomic-embed-text-v1",
  "llm_model": "llama3.2:3b",
  "vector_store_stats": {
    "collection_name": "rag_document_embeddings",
    "document_count": 5,
    "chunk_count": 23,
    "backend": "feast_milvus_lite",
    "embedding_dimensions": 768
  },
  "llama_stack_stats": {
    "apis_enabled": 5,
    "inference_requests": 142,
    "safety_validations": 89,
    "telemetry_traces": 142,
    "vector_operations": 67,
    "files_managed": 12
  },
  "performance_metrics": {
    "avg_query_time_ms": 1250,
    "avg_embedding_time_ms": 95,
    "safety_pass_rate": 0.97,
    "cache_hit_ratio": 0.84
  }
}
```

### Document Ingestion
```bash
curl -X POST "http://localhost:8000/ingest" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@sample_docs/sample_document.md"
```
**Response:**
```json
{
  "message": "Successfully ingested sample_document.md with 5 chunks using feast_official",
  "chunks_created": 5,
  "source": "sample_document.md",
  "metadata": {
    "storage_method": "feast_official",
    "status": "success",
    "file_name": "sample_document.md",
    "document_id": "feast_sample_document.md_5"
  }
}
```

### Query Documents
```bash
curl -X POST "http://localhost:8000/query" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What are the key features of this system?",
    "context_limit": 5
  }'
```
**Enhanced Response:**
```json
{
  "answer": "Based on the provided documents, this system features complete Llama Stack integration with 5 APIs, enterprise-grade safety validation, advanced telemetry monitoring, and comprehensive document processing capabilities...",
  "sources": [
    {
      "content": "Enterprise RAG pipeline with complete Llama Stack ecosystem integration...",
      "metadata": {
        "document_title": "README.md",
        "chunk_index": 2,
        "file_path": "/tmp/processed_doc.md",
        "item_id": "42"
      },
      "similarity_score": 0.94
    }
  ],
  "context_used": 3,
  "relevance_scores": [0.94, 0.89, 0.86],
  "safety_filtered": false,
  "trace_id": "trace-abc123def456",
  "performance": {
    "query_time_ms": 1180,
    "embedding_time_ms": 85,
    "retrieval_time_ms": 45,
    "generation_time_ms": 1050
  },
  "llama_stack_metadata": {
    "inference_api_used": true,
    "safety_api_validated": true,
    "telemetry_traced": true,
    "vector_io_searched": true
  }
}
```

### List Documents
```bash
curl -X GET "http://localhost:8000/documents"
```
**Response:**
```json
{
  "documents": [
    {
      "title": "sample_document.md",
      "chunks": 5,
      "status": "processed"
    }
  ],
  "total_count": 1,
  "backend": "feast_milvus"
}
```

### Clear All Documents
```bash
curl -X DELETE "http://localhost:8000/documents"
```
**Response:**
```json
{
  "status": "success",
  "message": "Successfully cleared all documents from Feast Milvus database",
  "backend": "feast_milvus"
}
```

## 🌐 Enhanced Web Interface

The modern web interface provides **5 integrated dashboards**:

### 🏠 **Main Dashboard**
- **📤 Document Upload** - Advanced drag & drop with Docling Serve processing
- **🔍 Intelligent Query** - Safety-validated natural language processing
- **📊 Real-time Statistics** - Live system monitoring and performance metrics

### 🦙 **Llama Stack Dashboard**  
- **🧠 Inference API Status** - LLM model availability and performance
- **🛡️ Safety API Monitoring** - Llama Guard shield configuration and metrics
- **📊 Telemetry Dashboard** - OpenTelemetry traces and performance graphs
- **🔍 Vector_IO Operations** - FAISS provider statistics and operations
- **📁 Files API Management** - Native file operations and metadata tracking

### 🔧 **MCP Tools Dashboard**
- **🌐 Web Scraping Tools** - Advanced content extraction capabilities
- **📚 RAG Operation Tools** - Document processing and query tools
- **🔄 Tool Runtime Status** - Model Context Protocol service monitoring

### 📊 **Performance Analytics**
- **📈 Response Time Trends** - Historical performance analysis
- **📉 Error Rate Monitoring** - System reliability tracking  
- **🎯 Success Rate Metrics** - Operation success statistics
- **🔄 Resource Utilization** - System resource consumption

## 📁 Project Structure

```
rag-project/
├── src/                              # Core application code
│   ├── api.py                       # FastAPI server & main endpoints
│   ├── feast_rag_pipeline.py        # RAG pipeline with Feast integration
│   ├── feast_rag_retriever.py       # Document retrieval operations
│   ├── llama_safety_client.py       # Llama Stack safety API client
│   ├── llama_telemetry_client.py    # Telemetry & performance monitoring
│   ├── llama_files_client.py        # Files API integration
│   ├── llama_tools_client.py        # MCP tools integration
│   ├── llama_document_agent.py      # Advanced document processing
│   └── __init__.py
├── config/                           # Configuration management
│   ├── settings.py                  # Main application settings
│   └── llama_stack_settings.py      # Llama Stack configuration
├── llamastack/                       # Llama Stack server configuration
│   └── config/
│       └── llamastack-config.yaml   # Complete 5 API configuration
├── feast_feature_repo/               # Feast feature store
│   ├── feature_store.yaml           # Milvus backend configuration (768 dims)
│   ├── feature_definitions.py       # Vector feature definitions
│   └── data/                        # Feature store data & vectors
├── static/                           # Enhanced web interface
│   ├── index.html                   # 5-dashboard web UI
│   ├── script.js                    # Frontend with Llama Stack integration
│   └── style.css                    # Modern responsive styling
├── deploy/                           # Production deployment
│   ├── docker-compose.yml           # Multi-service orchestration
│   ├── k8s-deployment.yaml          # Kubernetes manifests
│   └── nginx.conf                   # Load balancer configuration
├── sample_docs/                      # Documentation & examples
│   └── ui_screenshots/              # Current web interface screenshots
├── web_rag_mcp_server.py            # MCP tool runtime server
├── requirements.txt                  # Production dependencies
├── pyproject.toml                   # Poetry configuration
└── README.md                        # This comprehensive guide
```

## 🔧 Configuration

### Feast Feature Store (`feast_feature_repo/feature_store.yaml`)
```yaml
project: rag
provider: local
registry: data/registry.db
online_store:
  type: milvus
  path: data/online_store.db
  vector_enabled: true
  embedding_dim: 768                    # Updated for nomic-ai/nomic-embed-text-v1
  index_type: "FLAT"
  metric_type: "COSINE"
offline_store:
  type: file
entity_key_serialization_version: 3
auth:
  type: no_auth
```

### Llama Stack Configuration (`llamastack/config/llamastack-config.yaml`)
```yaml
version: '2'
distribution_spec:
  name: custom-rag
  description: "Enterprise RAG with 5 Llama Stack APIs"

# All 5 Llama Stack APIs enabled
apis:
- inference      # LLM text generation
- safety         # Content filtering
- telemetry      # Performance monitoring  
- vector_io      # Vector operations
- tool_runtime   # MCP tool integration
- files          # File management

providers:
  inference:
  - provider_type: remote::ollama
    config:
      url: http://localhost:11434

  safety:
  - provider_type: inline::llama-guard
    config:
      model: llama-guard3:1b
      ollama_url: http://localhost:11434

  telemetry:
  - provider_type: inline::meta-reference
    config:
      enable_console_spans: true

  vector_io:
  - provider_type: inline::faiss
    
  tool_runtime:
  - provider_type: remote::model-context-protocol
    config:
      mcp_endpoint: http://localhost:8001/sse

  files:
  - provider_type: inline::localfs
    config:
      storage_dir: ../../volumes/llamastack/files/

# Model definitions
models:
- model_id: "llama3.2:3b"
  provider_id: ollama
  model_type: llm

- model_id: "llama-guard3:1b"  
  provider_id: ollama
  model_type: llm

# Safety shields
shields:
- shield_id: llama_guard
  provider_id: llama-guard-safety
  model_id: "llama-guard3:1b"
```

### Environment Variables
```bash
# Core service configuration
export FEAST_REPO_PATH="feast_feature_repo"
export OLLAMA_HOST="localhost"
export OLLAMA_PORT="11434"

# Model configuration
export LLM_MODEL="llama3.2:3b"
export SAFETY_MODEL="llama-guard3:1b"
export EMBEDDING_MODEL="nomic-ai/nomic-embed-text-v1"

# Llama Stack configuration
export LLAMA_STACK_HOST="localhost"
export LLAMA_STACK_PORT="8321"
export LLAMA_ENABLE_SAFETY="true"
export LLAMA_ENABLE_TELEMETRY="true"
export LLAMA_SAFETY_SHIELD_PRIMARY="llama_guard"
export LLAMA_SAFETY_FALLBACK_BEHAVIOR="allow"

# Service ports
export MCP_SERVER_PORT="8001"
export DOCLING_SERVE_PORT="5001"
export RAG_API_PORT="8000"

# Performance tuning
export RAG_EMBEDDING_BATCH_SIZE="32"
export RAG_VECTOR_DIMENSIONS="768"
export RAG_MAX_CONTEXT_LENGTH="4096"
```

## 🔍 Troubleshooting

### Common Issues

1. **Vector dimension mismatch (768 vs other)**
   ```bash
   # Stop all services first
   pkill -f "uvicorn\|llama-stack\|docling"
   
   # Remove existing database files
   rm -f feast_feature_repo/data/*.db*
   rm -rf volumes/milvus/
   
   # Re-initialize with correct 768 dimensions
   cd feast_feature_repo && feast apply
   ```

2. **Llama Stack service not starting**
   ```bash
   # Check Llama Stack installation
   pip install llama-stack
   
   # Verify configuration
   cd llamastack && llama-stack-client --help
   
   # Check port availability
   lsof -i :8321
   ```

3. **Safety shields not working (400 errors)**
   ```bash
   # Check if llama-guard3:1b model is available
   ollama list | grep guard
   
   # Pull safety model if missing
   ollama pull llama-guard3:1b
   
   # Restart Llama Stack with updated config
   cd llamastack && llama-stack-client run --config llamastack-config.yaml
   ```

4. **MCP server connection failed**
   ```bash
   # Start MCP server
   python web_rag_mcp_server.py
   
   # Verify MCP server is running
   curl http://localhost:8001/health
   ```

5. **Docling Serve not responding**
   ```bash
   # Start Docling Serve
   make start-docling-serve-bg
   
   # Or manually
   docling-serve --port 5001
   
   # Check service status
   curl http://localhost:5001/health
   ```

6. **All services health check**
   ```bash
   # Check all required services
   make health-check
   
   # Or manually verify each service
   curl http://localhost:8000/health    # Main app
   curl http://localhost:8321/health    # Llama Stack  
   curl http://localhost:8001/health    # MCP Server
   curl http://localhost:5001/health    # Docling Serve
   curl http://localhost:11434/api/tags # Ollama models
   ```

### Debug Commands
```bash
# Service status checks
curl http://localhost:8000/health      # RAG pipeline status
curl http://localhost:8000/stats       # System statistics
curl http://localhost:8321/health      # Llama Stack status
curl http://localhost:8001/health      # MCP server status
curl http://localhost:5001/health      # Docling Serve status

# Model and API checks
curl http://localhost:11434/api/tags   # Available Ollama models
curl http://localhost:8321/docs        # Llama Stack API docs
curl http://localhost:8000/telemetry/performance  # Telemetry data

# Feast feature store verification
cd feast_feature_repo
feast entities list                    # List entities
feast feature-views list              # List feature views
feast materialize-incremental $(date -u +"%Y-%m-%dT%H:%M:%S")  # Update features

# Vector database diagnostics
python -c "
from src.feast_rag_pipeline import FeastRAGPipeline
pipeline = FeastRAGPipeline()
stats = pipeline.get_database_stats()
print(f'Database stats: {stats}')
"
```

## 🚀 Performance Optimization

### Resource Requirements
- **Minimum**: 12GB RAM, 6 CPU cores, 15GB storage
- **Recommended**: 16GB RAM, 8 CPU cores, 25GB storage  
- **Optimal**: 32GB RAM, 16 CPU cores, 50GB SSD
- **Enterprise**: 64GB RAM, 32 CPU cores, 100GB NVMe SSD

### Model Selection & Configuration
```bash
# Standard configuration (balanced performance)
ollama pull llama3.2:3b              # Primary LLM (3B params)
ollama pull llama-guard3:1b           # Safety model (1B params)

# High-performance configuration (better quality)
ollama pull llama3.2:7b              # Larger LLM (7B params)
# Update config/llama_stack_settings.py: default_model = "llama3.2:7b"

# Resource-constrained configuration (faster inference)
ollama pull llama3.2:1b              # Smaller LLM (1B params)
# Update config/llama_stack_settings.py: default_model = "llama3.2:1b"

# Verify GPU acceleration (if available)
ollama run llama3.2:3b --verbose     # Check if GPU is used
```

### Performance Tuning
```bash
# Embedding batch size optimization
export RAG_EMBEDDING_BATCH_SIZE="64"     # Increase for better throughput
export RAG_VECTOR_DIMENSIONS="768"       # Fixed for nomic-embed-text-v1
export RAG_MAX_CONTEXT_LENGTH="8192"     # Increase for longer documents

# Llama Stack configuration optimization
export LLAMA_CONNECTION_TIMEOUT="60"     # Increase for complex queries
export LLAMA_RETRY_ATTEMPTS="5"          # Improve reliability

# Feast feature store optimization  
export FEAST_BATCH_SIZE="1000"           # Larger batches for bulk operations
export MILVUS_INDEX_TYPE="IVF_FLAT"      # For larger datasets
```

### Enterprise Architecture Benefits
- ✅ **Complete Llama Stack Integration**: All 5 APIs natively integrated
- ✅ **Enterprise Safety**: Configurable Llama Guard with fallback policies
- ✅ **Advanced Observability**: OpenTelemetry tracing and performance monitoring
- ✅ **Simplified Deployment**: File-based Milvus, no external vector DB containers
- ✅ **Standardized Tools**: MCP protocol for extensible tool integration
- ✅ **Production Ready**: Proven Feast + Llama Stack + Ollama architecture
- ✅ **Scalable Processing**: Docling Serve for enterprise document handling
- ✅ **Portable**: Single file databases with easy backup/restore

## 🚀 Deployment

### **🐳 Docker Compose (Recommended)**
```bash
# Using the deploy directory
cd deploy
./run.sh

# Or manually with docker-compose
docker-compose up --build -d
```

### **☸️ Kubernetes**
```bash
# Apply Kubernetes manifests
kubectl apply -f deploy/k8s-deployment.yaml

# Check deployment status
kubectl get pods -n feast-rag-pipeline
```

### **🔧 Environment Configuration**
Set environment variables for customization:
```bash
export RAG_API_PORT=9000
export RAG_LLM_MODEL=llama3.2:7b
export RAG_DEBUG_MODE=true
```

### **📋 Production Checklist**
- [ ] Configure persistent volumes for Feast data
- [ ] Set appropriate resource limits (CPU/Memory)
- [ ] Configure Ollama models for your use case
- [ ] Set up monitoring and logging
- [ ] Configure backup for Milvus database

📖 **Full deployment guide**: [`deploy/README.md`](deploy/README.md)

## 🧪 Testing

Run the test suite to verify your setup:

#### With Poetry (Recommended):
```bash
# Run all tests with verbose output
make test
# or
poetry run pytest -v

# Run tests with coverage
make test-cov
# or
poetry run pytest --cov=src --cov-report=html

# Run specific test class
poetry run pytest tests/test_rag_pipeline.py::TestFeastRAGPipeline -v

# Stop on first failure
poetry run pytest -x

# Format code before testing
make format

# Run all linting checks
make lint
```

#### With pip:
```bash
# Run all tests with verbose output
python -m pytest tests/test_rag_pipeline.py -v

# Run tests with coverage (install pytest-cov first)
pip install pytest-cov
python -m pytest tests/test_rag_pipeline.py --cov=src

# Run specific test class
python -m pytest tests/test_rag_pipeline.py::TestFeastRAGPipeline -v

# Stop on first failure
python -m pytest tests/test_rag_pipeline.py -x
```

**Test Coverage:**
- ✅ Pipeline initialization & error handling
- ✅ Document processing with Feast integration
- ✅ Query processing and retrieval
- ✅ Collection clearing operations
- ✅ Embedding generation functionality

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

### 🦙 **Llama Stack Ecosystem**
- [Llama Stack](https://github.com/meta-llama/llama-stack) - Complete LLM application framework
- [Meta AI](https://ai.meta.com/) - Llama models and safety research
- [Ollama](https://ollama.com/) - Local LLM serving platform

### 🏗️ **Core Infrastructure**
- [Feast](https://feast.dev/) - Feature store for ML applications
- [Milvus](https://milvus.io/) - Vector database for AI applications
- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [OpenTelemetry](https://opentelemetry.io/) - Observability framework

### 🔧 **Tools & Integration**
- [Model Context Protocol (MCP)](https://github.com/anthropic/model-context-protocol) - Standardized tool integration
- [Docling](https://github.com/DS4SD/docling) - Enterprise document processing
- [nomic-ai](https://github.com/nomic-ai/nomic) - High-quality embedding models

### 🛡️ **Safety & Security**
- [Llama Guard](https://ai.meta.com/research/publications/llama-guard-llm-based-input-output-safeguard-for-human-ai-conversations/) - LLM-based safety validation
- [PyMilvus](https://github.com/milvus-io/pymilvus) - Python SDK for vector operations

### 🚀 **Development Tools**
- [Poetry](https://python-poetry.org/) - Dependency management
- [Sentence Transformers](https://www.sbert.net/) - Embedding model framework
- [Pydantic](https://pydantic.dev/) - Data validation and settings management

---
