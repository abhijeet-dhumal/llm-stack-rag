"""
FastAPI application for the RAG Pipeline
Provides REST API endpoints for document ingestion and querying
"""

import logging
import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config.settings import get_settings

from .feast_rag_pipeline import FeastRAGPipeline
from .llama_safety_client import LlamaStackSafetyClient
from .llama_telemetry_client import LlamaStackTelemetryClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global instances
feast_pipeline = None
batch_processor = None
safety_client = None
telemetry_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle"""
    global feast_pipeline, batch_processor

    # Startup
    logger.info("Starting Feast RAG Pipeline initialization...")
    try:
        # Initialize pipeline synchronously during startup
        await initialize_pipeline()
        yield
    except Exception as e:
        logger.error(f"Failed to start Feast RAG Pipeline: {str(e)}")
        raise

    # Shutdown
    logger.info("Shutting down Feast RAG Pipeline...")


async def initialize_pipeline():
    """Initialize the Feast RAG pipeline and middleware asynchronously"""
    global feast_pipeline, batch_processor, safety_client, telemetry_client
    try:
        logger.info("Initializing Feast RAG Pipeline...")
        pipeline = FeastRAGPipeline()
        feast_pipeline = pipeline
        batch_processor = None

        # Initialize Llama Stack safety client
        logger.info("Initializing Llama Stack Safety Client...")
        safety_client = LlamaStackSafetyClient(
            server_url=settings.llama_stack.llama_stack_url,
            settings=settings.llama_stack
        )

        # Initialize Llama Stack telemetry client
        logger.info("Initializing Llama Stack Telemetry Client...")
        telemetry_client = LlamaStackTelemetryClient()

        logger.info(
            f"All components initialized successfully: "
            f"Pipeline={feast_pipeline is not None}, "
            f"Safety={safety_client is not None}, "
            f"Telemetry={telemetry_client is not None}"
        )
        logger.info(f"Pipeline feast_store: {feast_pipeline.feast_store is not None}")
    except Exception as e:
        logger.error(f"Failed to initialize components: {str(e)}")
        feast_pipeline = None
        batch_processor = None
        safety_client = None
        telemetry_client = None


settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title=settings.api_title,
    description="A RAG pipeline using Feast feature store with file-based milvus-lite for simplified vector storage and retrieval",
    version="2.1.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=settings.allowed_methods,
    allow_headers=settings.allowed_headers,
)

# Mount static files
static_dir = Path(__file__).parent.parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# Pydantic models
class QueryRequest(BaseModel):
    question: str = Field(..., description="The question to ask")
    context_limit: int = Field(
        5, ge=1, le=20, description="Maximum number of context chunks to use"
    )


class QueryResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    context_used: int
    relevance_scores: List[float]
    safety_filtered: bool = Field(
        default=False, description="Whether response was filtered for safety"
    )
    trace_id: Optional[str] = Field(None, description="Telemetry trace ID")


class IngestionResponse(BaseModel):
    message: str
    chunks_created: int
    source: str
    metadata: Dict[str, Any]


class StatsResponse(BaseModel):
    pipeline_status: str
    vector_store_stats: Dict[str, Any]
    embedding_model: str
    llm_model: str


class BatchIngestionRequest(BaseModel):
    file_paths: List[str] = Field(..., description="List of file paths to ingest")


class BatchIngestionResponse(BaseModel):
    results: List[Dict[str, Any]]
    total_files: int
    successful: int
    failed: int


@app.get("/")
async def root():
    """Serve the main UI"""
    static_dir = Path(__file__).parent.parent / "static"
    index_file = static_dir / "index.html"

    if index_file.exists():
        return FileResponse(str(index_file))
    else:
        return {
            "message": "Local RAG Pipeline API",
            "version": "1.0.0",
            "status": "running",
            "note": "UI not found - static files may not be available",
        }


@app.get("/api", response_model=Dict[str, str])
async def api_info():
    """API information endpoint"""
    return {
        "message": "Local RAG Pipeline API",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check Feast store status
        feast_status = (
            feast_pipeline.feast_store is not None if feast_pipeline else False
        )

        # Check Milvus connection
        milvus_status = False
        if feast_pipeline and feast_pipeline.feast_retriever:
            try:
                # Try to get stats to check Milvus connection
                stats = await feast_pipeline.get_stats()
                milvus_status = (
                    stats.get("vector_store_stats", {}).get("document_count", 0) >= 0
                )
            except Exception:
                milvus_status = False

        # Check embedding model
        embedding_status = (
            feast_pipeline.embedding_model is not None if feast_pipeline else False
        )

        # Get Llama Stack status
        llama_stack_config = settings.llama_stack.get_feature_status()
        
        # Check if Llama Stack server is actually running
        llama_stack_server_running = False
        if llama_stack_config.get("llama_stack_enabled", False):
            try:
                import aiohttp
                async with aiohttp.ClientSession() as session:
                    server_url = llama_stack_config.get("server_url", "http://localhost:8321")
                    async with session.get(f"{server_url}/health", timeout=3) as response:
                        llama_stack_server_running = response.status == 200
            except Exception:
                llama_stack_server_running = False
        
        # Combine config and server status
        llama_stack_status = {
            **llama_stack_config,
            "server_running": llama_stack_server_running,
            "status": "connected" if llama_stack_server_running else "disconnected"
        }

        # Check safety client status
        safety_status = safety_client is not None
        safety_model_status = False
        if safety_client:
            try:
                test_result = await safety_client.test_connection()
                safety_model_status = test_result.get("status") == "success"
            except Exception:
                safety_model_status = False

        # Check telemetry middleware status
        telemetry_status = telemetry_client is not None

        return {
            "status": "healthy",
            "feast_store": feast_status,
            "milvus_connection": milvus_status,
            "embedding_model": embedding_status,
            "llama_stack": llama_stack_status,
            "safety": {
                "middleware_initialized": safety_status,
                "llama_guard_available": safety_model_status,
                "model": "llama-guard3:1b" if safety_client else None,
            },
            "telemetry": {
                "client_initialized": telemetry_status,
                "active_traces": (
                    len(telemetry_client.active_traces)
                    if telemetry_client
                    else 0
                ),
                "total_metrics": (
                    telemetry_client.metrics_count if telemetry_client else 0
                ),
                "backend": (
                    "opentelemetry" if telemetry_client and telemetry_client.initialized else "fallback"
                ),
            },
            "message": "Feast RAG pipeline is running with safety and telemetry",
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "status": "unhealthy",
                "error": str(e),
                "message": "Health check failed",
            },
        )


@app.post("/ingest", response_model=IngestionResponse)
async def ingest_document(file: UploadFile = File(...)):
    """Ingest a document into the Feast RAG system"""
    if feast_pipeline is None:
        raise HTTPException(
            status_code=503,
            detail="Feast RAG pipeline is still initializing. Please wait for initialization to complete.",
        )

    if not file.filename.endswith((".pdf", ".md", ".txt", ".docx")):
        raise HTTPException(
            status_code=400,
            detail="Supported file types: PDF, Markdown, Text, and Word documents.",
        )

    # Create temporary file with correct extension
    file_extension = Path(file.filename).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp_file:
        try:
            # Read and save uploaded file
            content = await file.read()
            tmp_file.write(content)
            tmp_file.flush()  # Ensure content is written to disk
            tmp_file_path = tmp_file.name

            logger.info(f"Processing uploaded file: {file.filename}")

            # Process the document with Feast pipeline (async)
            result = await feast_pipeline.process_document(tmp_file_path, file.filename)

            # Check if processing failed
            if result.get("status") == "error":
                error_msg = result.get("message", "Unknown error during processing")
                logger.error(f"Failed to ingest document {file.filename}: {error_msg}")
                raise HTTPException(
                    status_code=500, detail=f"Failed to ingest document: {error_msg}"
                )

            # Adapt result format for API response (match IngestionResponse model)
            storage_method = result.get("storage_method", "feast")
            chunks_created = result.get("chunks_created", 0)

            # Create appropriate message based on success/failure
            if chunks_created > 0:
                message = f"Successfully ingested {file.filename} with {chunks_created} chunks using {storage_method}"
            else:
                message = f"Processed {file.filename} but no chunks were created using {storage_method}"

            adapted_result = {
                "message": message,
                "chunks_created": chunks_created,
                "source": file.filename,
                "metadata": {
                    "storage_method": storage_method,
                    "status": result.get("status", "success"),
                    "file_name": result.get("file_name", file.filename),
                    "document_id": f"feast_{file.filename}_{chunks_created}",
                },
            }

            logger.info(
                f"Processed: {file.filename} with {chunks_created} chunks (status: {result.get('status')})"
            )
            return IngestionResponse(**adapted_result)

        except Exception as e:
            logger.error(f"Error ingesting document {file.filename}: {str(e)}")
            raise HTTPException(
                status_code=500, detail=f"Failed to ingest document: {str(e)}"
            )
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)


@app.post("/ingest/batch", response_model=BatchIngestionResponse)
async def ingest_documents_batch(
    background_tasks: BackgroundTasks, request: BatchIngestionRequest
):
    """Ingest multiple documents in batch"""
    if not request.file_paths:
        raise HTTPException(status_code=400, detail="No file paths provided")

    # Validate file paths
    valid_paths = []
    for file_path in request.file_paths:
        if not os.path.exists(file_path):
            logger.warning(f"File not found: {file_path}")
            continue
        if not file_path.endswith((".pdf", ".md", ".txt", ".docx")):
            logger.warning(f"Skipping unsupported file: {file_path}")
            continue
        valid_paths.append(file_path)

    if not valid_paths:
        raise HTTPException(
            status_code=400,
            detail="No valid files found (supported: PDF, Markdown, Text, Word)",
        )

    try:
        # Process documents in batch
        results = await batch_processor.process_documents_batch(valid_paths)

        # Count successful and failed
        successful = sum(1 for r in results if r["status"] == "success")
        failed = sum(1 for r in results if r["status"] == "error")

        logger.info(
            f"Batch ingestion completed: {successful} successful, {failed} failed"
        )

        return BatchIngestionResponse(
            results=results,
            total_files=len(valid_paths),
            successful=successful,
            failed=failed,
        )

    except Exception as e:
        logger.error(f"Batch ingestion failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch ingestion failed: {str(e)}")


@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """Query the Feast RAG system with safety and telemetry"""
    if feast_pipeline is None:
        raise HTTPException(
            status_code=503,
            detail="Feast RAG pipeline is still initializing. Please wait for initialization to complete.",
        )

    if not safety_client or not telemetry_client:
        raise HTTPException(
            status_code=503, detail="Safety or telemetry client not initialized"
        )

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    # Start telemetry trace
    async with telemetry_client.trace_operation(
        "query_documents",
        None  # parent_trace_id
    ) as (trace_id, span_id):
        try:
            logger.info(f"Processing query: {request.question[:100]}...")

            # Safety check on input
            telemetry_client.add_span_log(
                trace_id, span_id, "Starting input safety validation"
            )
            async with telemetry_client.trace_operation(
                "safety_input_validation", trace_id
            ) as (_, safety_span_id):
                safety_result = await safety_client.validate_input(request.question)
                telemetry_client.record_metric(
                    "safety_check_count", 1, "count"
                )

                if not safety_result.get("is_safe", True):
                    telemetry_client.record_metric(
                        "safety_violations", 1, "count", type="input"
                    )
                    telemetry_client.add_span_log(
                        trace_id,
                        safety_span_id,
                        f"Safety violation detected: {safety_result.get('violations', ['Unknown'])[0]}",
                    )

                    raise HTTPException(
                        status_code=400,
                        detail={
                            "error": "Query blocked due to safety violation",
                            "violation": (
                                safety_result.violation.model_dump()
                                if safety_result.violation
                                else None
                            ),
                            "user_message": (
                                safety_result.violation.user_message
                                if safety_result.violation
                                else "Content violates safety guidelines"
                            ),
                        },
                    )

            # Process query with RAG pipeline
            telemetry_client.add_span_log(
                trace_id, span_id, "Starting RAG pipeline processing"
            )
            async with telemetry_client.trace_operation(
                "rag_processing", trace_id
            ) as (_, rag_span_id):
                # Use Feast pipeline's async query method
                result = await feast_pipeline.query_documents(
                    request.question, top_k=request.context_limit
                )

                # Record RAG metrics
                context_docs = result.get("context_documents", [])
                telemetry_client.record_metric(
                    "documents_retrieved", len(context_docs), "count"
                )
                telemetry_client.record_metric(
                    "context_chunks_used", result.get("retrieved_chunks", 0), "count"
                )

                relevance_scores = [
                    doc.get("similarity_score", 0.0) for doc in context_docs
                ]
                if relevance_scores:
                    avg_relevance = sum(relevance_scores) / len(relevance_scores)
                    telemetry_client.record_metric(
                        "average_relevance_score", avg_relevance, "score"
                    )

            # Safety check on output
            telemetry_client.add_span_log(
                trace_id, span_id, "Starting output safety validation"
            )
            async with telemetry_client.trace_operation(
                "safety_output_validation", trace_id
            ) as (_, output_safety_span_id):
                output_safety_result = await safety_client.validate_output(
                    result.get("answer", "")
                )
                telemetry_client.record_metric(
                    "output_safety_check_count", 1, "count"
                )

                safety_filtered = False
                if not output_safety_result.get("is_safe", True):
                    telemetry_client.record_metric(
                        "safety_violations", 1, "count", type="output"
                    )
                    telemetry_client.add_span_log(
                        trace_id,
                        output_safety_span_id,
                        f"Output safety violation: {output_safety_result.violation.category if output_safety_result.violation else 'Unknown'}",
                    )

                    # Filter the response instead of blocking
                    result["answer"] = (
                        "I cannot provide that information due to safety guidelines. Please rephrase your question."
                    )
                    safety_filtered = True

            # Adapt result format for API response (match QueryResponse model)
            context_docs = result.get("context_documents", [])
            adapted_result = {
                "answer": result.get("answer", ""),
                "sources": [
                    {
                        "content": doc.get("text", ""),
                        "metadata": doc.get("metadata", {}),
                        "similarity_score": doc.get("similarity_score", 0.0),
                    }
                    for doc in context_docs
                ],
                "context_used": result.get("retrieved_chunks", 0),
                "relevance_scores": [
                    doc.get("similarity_score", 0.0) for doc in context_docs
                ],
                "safety_filtered": safety_filtered,
                "trace_id": trace_id,
            }

            logger.info(
                f"Query processed successfully, found {adapted_result['context_used']} relevant chunks using feast"
            )

            # Record success metrics
            telemetry_client.record_metric("successful_queries", 1, "count")
            telemetry_client.add_span_log(
                trace_id,
                span_id,
                f"Query completed successfully with {len(context_docs)} sources",
            )

            return QueryResponse(**adapted_result)

        except HTTPException:
            # Re-raise HTTP exceptions (like safety violations)
            telemetry_client.record_metric(
                "failed_queries", 1, "count", reason="safety_violation"
            )
            raise
        except Exception as e:
            logger.error(f"Query processing failed: {str(e)}")
            telemetry_client.record_metric(
                "failed_queries", 1, "count", reason="processing_error"
            )
            telemetry_client.add_span_log(
                trace_id, span_id, f"Query processing failed: {str(e)}", "error"
            )
            raise HTTPException(
                status_code=500, detail=f"Query processing failed: {str(e)}"
            )


@app.get("/stats", response_model=StatsResponse)
async def get_pipeline_stats():
    """Get pipeline statistics"""
    try:
        if feast_pipeline is None:
            # Pipeline not initialized yet
            stats = {
                "pipeline_status": "initializing",
                "embedding_model": settings.embedding_model,
                "llm_model": settings.llm_model,
                "vector_store_stats": {
                    "collection_name": "rag_document_embeddings",
                    "document_count": 0,
                    "backend": "feast_milvus_initializing",
                },
            }
        else:
            # Get real database statistics
            db_stats = await feast_pipeline.get_database_stats()

            stats = {
                "pipeline_status": "ready",
                "embedding_model": settings.embedding_model,
                "llm_model": settings.llm_model,
                "vector_store_stats": {
                    "collection_name": db_stats.get(
                        "collection_name", "rag_document_embeddings"
                    ),
                    "document_count": db_stats.get("document_count", 0),
                    "chunk_count": db_stats.get("chunk_count", 0),
                    "backend": db_stats.get("backend", "feast_milvus_lite"),
                },
            }

        return StatsResponse(**stats)
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


@app.post("/agent/scrape-and-query")
async def agent_scrape_and_query(request: dict):
    """
    Agent-like endpoint that scrapes web content and queries it using Docling Serve
    Demonstrates how MCP tools would be used by Llama Stack agents
    """
    try:
        url = request.get("url")
        question = request.get("question", "What is this content about?")
        
        if not url:
            raise HTTPException(status_code=400, detail="URL is required")
        
        logger.info(f"🤖 Agent starting web scraping task for: {url} via Docling Serve")
        
        # Step 1: Fetch web content via Docling Serve API (simulating MCP tool call)
        logger.info(f"🌐 Agent calling Docling Serve API...")
        import aiohttp
        import tempfile
        from pathlib import Path
        import json
        
        # Call Docling Serve API for document conversion
        docling_serve_url = "http://localhost:5001/v1/convert/source"
        
        payload = {
            "sources": [{"kind": "http", "url": url}]
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                docling_serve_url,
                json=payload,
                headers={"Content-Type": "application/json", "accept": "application/json"},
                timeout=60
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise HTTPException(status_code=400, detail=f"Docling Serve API error: HTTP {response.status} - {error_text}")
                
                result = await response.json()

        # Extract content from Docling Serve response
        if not result or result.get("status") != "success" or "document" not in result:
            error_msg = f"Docling Serve error: {result.get('errors', ['Unknown error'])}" if result else "No response from Docling Serve"
            raise HTTPException(status_code=400, detail=error_msg)

        # Get the document from the response
        document = result["document"]
        
        # Extract title and content based on actual Docling Serve response structure
        title = document.get("filename", "")
        clean_content = ""
        
        # Get document content - Docling Serve returns in md_content field
        if document.get("md_content"):
            clean_content = document["md_content"]
        elif document.get("text_content"):
            clean_content = document["text_content"]
        elif document.get("html_content"):
            clean_content = document["html_content"]
        
        # Fallback title if none found
        if not title:
            from urllib.parse import urlparse
            parsed_url = urlparse(url)
            title = f"Web Content from {parsed_url.netloc}"
        
        # Ensure we have content
        if not clean_content:
            raise HTTPException(status_code=400, detail=f"No extractable content found in Docling Serve response. Available fields: {list(document.keys())}")
        
        clean_content = clean_content.strip()
        logger.info(f"✅ Docling Serve extracted {len(clean_content)} characters from {url}")
        
        # Step 2: Ingest content into RAG (simulating MCP tool call)
        logger.info(f"🔄 Agent calling ingest_web_content_to_rag tool...")
        
        # Create temporary file with content
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as tmp_file:
            tmp_file.write(f"# {title}\n\n")
            tmp_file.write(f"**Source:** {url}\n\n")
            tmp_file.write(f"**Extracted by Agent:** Docling Serve web scraping agent\n\n")
            tmp_file.write("---\n\n")
            tmp_file.write(clean_content)
            tmp_file_path = tmp_file.name
        
        try:
            # Ingest into RAG pipeline
            ingest_result = await feast_pipeline.process_document(
                file_path=tmp_file_path,
                original_filename=f"{title}.md"
            )
            
            # Clean up
            Path(tmp_file_path).unlink()
            
            logger.info(f"✅ Agent ingested content: {ingest_result.get('chunks_created', 0)} chunks created")
            
        except Exception as e:
            # Clean up on error
            try:
                Path(tmp_file_path).unlink()
            except:
                pass
            raise e
        
        # Step 3: Query the ingested content (simulating MCP tool call)
        logger.info(f"🔍 Agent calling search_ingested_content tool...")
        
        query_result = await feast_pipeline.query_documents(
            question=question,
            top_k=3
        )
        
        logger.info(f"✅ Agent completed web scraping and query task via Docling Serve")
        
        # Return agent response
        return {
            "agent_task": "scrape_and_query",
            "url": url,
            "question": question,
            "web_content": {
                "title": title,
                "content_length": len(clean_content),
                "extraction_method": "docling_serve"
            },
            "ingestion_result": {
                "status": ingest_result.get("status"),
                "chunks_created": ingest_result.get("chunks_created", 0),
                "storage_method": ingest_result.get("storage_method")
            },
            "query_result": {
                "answer": query_result.get("answer"),
                "retrieved_chunks": query_result.get("retrieved_chunks", 0),
                "retrieval_method": query_result.get("retrieval_method"),
                "source_documents": query_result.get("source_documents", [])[:2]  # Limit to 2 for response size
            },
            "agent_summary": f"Successfully scraped {url} via Docling Serve, ingested {ingest_result.get('chunks_created', 0)} chunks, and answered: {question}"
        }
        
    except Exception as e:
        logger.error(f"❌ Agent task failed: {e}")
        raise HTTPException(status_code=500, detail=f"Agent task failed: {str(e)}")


@app.post("/mcp/web-scrape")
async def mcp_web_scrape(request: dict):
    """
    Use Llama Stack agents with MCP tools to scrape web content
    This is the proper way to use our MCP server integration
    """
    try:
        url = request.get("url")
        question = request.get("question", "What is the main content of this page?")
        extraction_method = request.get("extraction_method", "beautifulsoup")
        
        if not url:
            raise HTTPException(status_code=400, detail="URL is required")
        
        logger.info(f"🤖 MCP Web Scraping via Llama Stack for: {url}")
        
        # Check if we have Llama Stack agent client available  
        if not feast_pipeline or not hasattr(feast_pipeline, 'document_agent'):
            logger.info("ℹ️ Llama Stack agent not configured, using direct web scraping approach")
            # Use direct agent endpoint which works reliably
            return await agent_scrape_and_query(request)
        
        # Use Llama Stack agent with MCP tools
        logger.info(f"🦙 Using Llama Stack agent with MCP tools")
        
        # Create agent session
        agent_client = feast_pipeline.document_agent.agent_client
        
        # Use correct Llama Stack Agent API
        try:
            # Step 1: Create an agent first (required before session)
            from llama_stack_client.types.agent_create_params import AgentConfig
            
            agent_config = AgentConfig(
                model="llama3.2:3b",
                instructions=f"""You are a helpful web scraping and RAG assistant. 

The user wants you to help with:
- URL: {url}
- Question: {question}
- Extraction method: {extraction_method}

Please provide a comprehensive response about web content analysis and help answer their question to the best of your ability.""",
                enable_session_persistence=True
            )
            
            # Create agent using correct API
            create_response = await agent_client.agents.create_agent(agent_config=agent_config)
            agent_id = create_response.agent_id
            logger.info(f"✅ Created agent: {agent_id}")
            
            # Step 2: Create session using correct API  
            session_response = await agent_client.agents.create_agent_session(
                agent_id=agent_id,
                session_name=f"web-scrape-{url.split('/')[-1][:20]}"
            )
            session_id = session_response.session_id
            
        except Exception as e:
            logger.error(f"Failed to create agent/session with correct API: {e}")
            logger.info("🔄 Falling back to direct agent endpoint...")
            return await agent_scrape_and_query(request)
        
        logger.info(f"✅ Created agent session: {session_id}")
        
        # Prepare the agent message 
        agent_message = f"""
I need help with web scraping and content analysis:

URL to analyze: {url}
Question to answer: {question}
Preferred extraction method: {extraction_method}

Please provide guidance on:
1. How to approach scraping content from this URL
2. What extraction method would be most effective 
3. How to analyze the content to answer the question
4. Best practices for web scraping and content processing

Please be comprehensive and helpful in your response.
"""
        
        # Send message to agent using correct API
        logger.info(f"📤 Sending message to Llama Stack agent...")
        try:
            # Use the correct create_agent_turn API
            response = await agent_client.agents.create_agent_turn(
                agent_id=agent_id,
                session_id=session_id,
                messages=[{
                    "role": "user",
                    "content": agent_message
                }],
                stream=False  # Get complete response
            )
        except Exception as e:
            logger.error(f"Failed to create agent turn: {e}")
            logger.info("🔄 Falling back to direct agent endpoint...")
            return await agent_scrape_and_query(request)
        
        logger.info(f"✅ Agent response received")
        
        # Extract agent response (Turn object has output_message directly)
        agent_response = response.output_message.content if response.output_message else "No response from agent"
        
        # Extract tool executions if available
        tool_executions = []
        for step in response.steps:
            if step.step_type == "tool_execution":
                tool_executions.append({
                    "step_id": step.step_id,
                    "tools_used": [tc.tool_name for tc in step.tool_calls] if hasattr(step, 'tool_calls') else []
                })
        
        logger.info(f"✅ Llama Stack agent processing completed successfully")
        
        # Return structured response
        return {
            "mcp_task": "web_scrape_guidance_via_llamastack",
            "url": url,
            "question": question,
            "extraction_method": extraction_method,
            "agent_id": agent_id,
            "session_id": session_id,
            "turn_id": response.turn_id,
            "agent_response": agent_response,
            "tool_executions": tool_executions,
            "status": "success",
            "method": "llamastack_agent_guidance",
            "note": "Using Llama Stack Agent for web scraping guidance and analysis"
        }
        
    except Exception as e:
        logger.error(f"❌ MCP web scraping via Llama Stack failed: {e}")
        logger.info(f"🔄 Falling back to direct agent endpoint...")
        
        # Fallback to the direct agent endpoint
        try:
            return await agent_scrape_and_query(request)
        except Exception as fallback_error:
            logger.error(f"❌ Fallback also failed: {fallback_error}")
            raise HTTPException(status_code=500, detail=f"MCP web scraping failed: {str(e)}")


@app.post("/mcp/batch-scrape")
async def mcp_batch_scrape(request: dict):
    """
    Use Llama Stack agents with MCP tools to scrape multiple URLs
    """
    try:
        urls = request.get("urls", [])
        extraction_method = request.get("extraction_method", "beautifulsoup")
        
        if not urls:
            raise HTTPException(status_code=400, detail="URLs list is required")
        
        logger.info(f"🤖 MCP Batch Web Scraping via Llama Stack for {len(urls)} URLs")
        
        results = []
        
        for i, url in enumerate(urls):
            logger.info(f"📄 Processing URL {i+1}/{len(urls)}: {url}")
            
            try:
                # Use the single scrape endpoint for each URL
                result = await mcp_web_scrape({
                    "url": url,
                    "question": "What is the main content of this page?",
                    "extraction_method": extraction_method
                })
                
                results.append({
                    "url": url,
                    "success": True,
                    "result": result
                })
                
            except Exception as e:
                logger.error(f"❌ Failed to scrape {url}: {e}")
                results.append({
                    "url": url,
                    "success": False,
                    "error": str(e)
                })
        
        success_count = sum(1 for r in results if r["success"])
        
        return {
            "mcp_task": "batch_web_scrape_via_llamastack",
            "total_urls": len(urls),
            "successful": success_count,
            "failed": len(urls) - success_count,
            "extraction_method": extraction_method,
            "results": results,
            "status": "completed",
            "method": "llama_stack_mcp_integration"
        }
        
    except Exception as e:
        logger.error(f"❌ MCP batch web scraping failed: {e}")
        raise HTTPException(status_code=500, detail=f"MCP batch scraping failed: {str(e)}")


@app.get("/documents", response_model=Dict[str, Any])
async def list_documents():
    """List ingested documents from Feast"""
    if feast_pipeline is None:
        return {
            "documents": [],
            "total_documents": 0,
            "collection_name": "rag_document_embeddings",
            "backend": "feast_milvus_unavailable",
            "status": "active",
        }

    try:
        documents_data = await feast_pipeline.get_documents_list()
        return {
            "documents": documents_data.get("documents", []),
            "total_documents": documents_data.get("total_documents", 0),
            "collection_name": documents_data.get(
                "collection_name", "rag_document_embeddings"
            ),
            "backend": documents_data.get("backend", "feast_milvus_lite"),
            "status": "active",
        }
    except Exception as e:
        logger.error(f"Error listing documents from Feast: {str(e)}")
        return {
            "documents": [],
            "total_documents": 0,
            "collection_name": "rag_document_embeddings",
            "backend": "feast_milvus_lite_error",
            "status": "active",
        }


@app.delete("/documents")
async def clear_documents():
    """Clear all documents from the vector store"""
    if feast_pipeline is None:
        raise HTTPException(
            status_code=503,
            detail="Feast RAG pipeline is still initializing. Please wait for initialization to complete.",
        )

    try:
        await feast_pipeline.clear_collection()
        
        # Refresh Feast configuration after clearing to prevent UI errors
        try:
            import subprocess
            import os
            
            # Re-apply Feast configuration to refresh registry
            feast_repo_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "feast_feature_repo")
            subprocess.run(["feast", "apply"], cwd=feast_repo_path, capture_output=True, check=False)
            
            # Update public registry file for UI
            result = subprocess.run(["feast", "registry-dump"], cwd=feast_repo_path, capture_output=True, text=True)
            if result.returncode == 0:
                public_registry_path = os.path.join(os.path.dirname(feast_repo_path), "public", "registry.json")
                with open(public_registry_path, 'w') as f:
                    f.write(result.stdout)
                logger.info("✅ Refreshed Feast configuration and public registry files")
        except Exception as refresh_error:
            logger.warning(f"Failed to refresh Feast config after clearing: {refresh_error}")
        
        return {
            "status": "success",
            "message": "Successfully cleared all documents from Feast Milvus database",
            "backend": "feast_milvus",
        }
    except Exception as e:
        logger.error(f"Error clearing documents: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"Failed to clear documents: {str(e)}"
        )


@app.get("/feast-ui-status")
async def feast_ui_status():
    """Check if Feast UI is running"""
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get('http://localhost:8888', timeout=5) as response:
                if response.status == 200:
                    return {
                        "status": "running",
                        "url": "http://localhost:8888", 
                        "message": "Feast UI is accessible"
                    }
                else:
                    return {
                        "status": "error", 
                        "url": "http://localhost:8888",
                        "message": f"Feast UI returned status {response.status}"
                    }
    except Exception as e:
        return {
            "status": "not_running",
            "url": "http://localhost:8888", 
            "message": f"Feast UI not accessible: {str(e)}"
        }

@app.get("/models")
async def list_models():
    """List available models"""
    try:
        return {
            "embedding_model": settings.embedding_model,
            "llm_model": settings.llm_model,
            "vector_store": "feast_milvus",
            "feature_store": "feast",
            "status": "active",
        }
    except Exception as e:
        logger.error(f"Error listing models: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list models: {str(e)}")


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler"""
    logger.error(f"HTTP {exc.status_code}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "type": "http_error"},
    )


# Safety and Telemetry Endpoints


@app.get("/safety/stats")
async def get_safety_stats():
    """Get safety statistics and recent violations"""
    if not safety_client:
        raise HTTPException(status_code=503, detail="Safety client not initialized")

    try:
        stats = safety_client.get_stats()
        return {"status": "success", "data": stats}
    except Exception as e:
        logger.error(f"Failed to get safety stats: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get safety stats: {str(e)}"
        )


@app.post("/safety/test")
async def test_safety_connection():
    """Test safety middleware connection"""
    if not safety_client:
        raise HTTPException(status_code=503, detail="Safety client not initialized")

    try:
        result = await safety_client.test_connection()
        return result
    except Exception as e:
        logger.error(f"Safety connection test failed: {e}")
        raise HTTPException(status_code=500, detail=f"Safety test failed: {str(e)}")


@app.get("/telemetry/performance")
async def get_performance_summary():
    """Get performance summary from telemetry data"""
    if not telemetry_client:
        raise HTTPException(
            status_code=503, detail="Telemetry client not initialized"
        )

    try:
        # Get telemetry stats instead of performance summary
        stats = telemetry_client.get_stats()
        return {"status": "success", "data": stats}
    except Exception as e:
        logger.error(f"Failed to get performance summary: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get performance summary: {str(e)}"
        )


@app.get("/telemetry/activity")
async def get_recent_activity():
    """Get recent telemetry activity"""
    if not telemetry_client:
        raise HTTPException(
            status_code=503, detail="Telemetry client not initialized"
        )

    try:
        # Get telemetry stats for activity summary
        stats = telemetry_client.get_stats()
        return {"status": "success", "data": {
            "active_traces": stats.get("active_traces", 0),
            "total_metrics": stats.get("total_metrics", 0),
            "provider": stats.get("provider", "unknown")
        }}
    except Exception as e:
        logger.error(f"Failed to get recent activity: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get recent activity: {str(e)}"
        )


@app.get("/telemetry/trace/{trace_id}")
async def get_trace_details(trace_id: str):
    """Get detailed information about a specific trace"""
    if not telemetry_client:
        raise HTTPException(
            status_code=503, detail="Telemetry client not initialized"
        )

    try:
        trace_details = await telemetry_client.get_trace_summary(trace_id)
        if not trace_details:
            raise HTTPException(status_code=404, detail="Trace not found")

        return {"status": "success", "data": trace_details}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get trace details: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get trace details: {str(e)}"
        )


@app.post("/telemetry/cleanup")
async def cleanup_old_telemetry_data():
    """Clean up old telemetry data"""
    if not telemetry_client:
        raise HTTPException(
            status_code=503, detail="Telemetry client not initialized"
        )

    try:
        # For now, just return success - Llama Stack handles cleanup automatically
        return {
            "status": "success", 
            "message": "Telemetry cleanup requested (handled by Llama Stack)",
            "data": {"cleanup_requested": True}
        }
    except Exception as e:
        logger.error(f"Failed to cleanup telemetry data: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to cleanup telemetry data: {str(e)}"
        )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler"""
    logger.error(f"Unexpected error: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred", "type": "server_error"},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_reload,
        log_level="info",
    )
