"""
Direct Llama Stack tools client bypassing MCP compatibility issues
"""

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

class LlamaStackToolsClient:
    """
    Direct tool client for Llama Stack bypassing MCP
    Implements the same functionality as MCP server but natively
    """
    
    def __init__(self):
        self.initialized = False
        self.rag_pipeline = None
        self.files_client = None
        self._initialize()
    
    def _initialize(self):
        """Initialize the tools client"""
        try:
            # Import RAG pipeline
            from .feast_rag_pipeline import FeastRAGPipeline
            from .llama_files_client import LlamaStackFilesClient
            
            self.rag_pipeline = FeastRAGPipeline()
            self.files_client = LlamaStackFilesClient()
            self.initialized = True
            logger.info("✅ Direct Llama Stack tools client initialized")
            logger.info(f"📁 Files API client: {self.files_client.initialized}")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize tools client: {e}")
            self.initialized = False
    
    async def get_rag_stats(self) -> Dict[str, Any]:
        """Get RAG pipeline statistics"""
        if not self.initialized:
            return {"error": "Tools client not initialized"}
            
        try:
            if hasattr(self.rag_pipeline, 'get_stats'):
                return await self.rag_pipeline.get_stats()
            else:
                return {
                    "status": "active",
                    "message": "RAG pipeline running",
                    "tools_available": [
                        "get_rag_stats",
                        "fetch_web_content", 
                        "ingest_web_content"
                    ]
                }
        except Exception as e:
            logger.error(f"Error getting RAG stats: {e}")
            return {"error": str(e)}
    
    async def fetch_web_content(self, url: str) -> Dict[str, Any]:
        """Fetch content from web URL using Docling Serve API"""
        try:
            # Use Docling Serve API with correct format
            import aiohttp
            
            async with aiohttp.ClientSession() as session:
                # Call Docling Serve with correct API format
                docling_url = "http://localhost:5001/v1/convert/source"
                payload = {
                    "sources": [
                        {
                            "kind": "http",
                            "url": url
                        }
                    ]
                }
                
                async with session.post(docling_url, json=payload) as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        
                        # Extract document content
                        if "document" in result:
                            doc = result["document"]
                            content = doc.get("md_content", "")
                            filename = doc.get("filename", "")
                            
                            return {
                                "url": url,
                                "content": content,
                                "content_length": len(content),
                                "filename": filename,
                                "method": "docling_serve",
                                "status": result.get("status", "unknown"),
                                "processing_time": result.get("processing_time", 0)
                            }
                        else:
                            return {"error": f"No document in response from {url}"}
                    else:
                        error_text = await resp.text()
                        return {"error": f"Failed to fetch {url}: HTTP {resp.status} - {error_text}"}
                        
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return {"error": str(e)}
    
    async def ingest_web_content_to_rag(self, url: str, custom_title: Optional[str] = None) -> Dict[str, Any]:
        """Fetch web content and ingest it into the RAG pipeline"""
        try:
            # First fetch the content
            fetch_result = await self.fetch_web_content(url)
            
            if 'error' in fetch_result:
                return {"error": f"Failed to fetch content: {fetch_result['error']}"}
            
            content = fetch_result.get('content', '')
            if not content:
                return {"error": "No content retrieved from URL"}
            
            # Use custom title or extract from filename/url
            title = custom_title or fetch_result.get('filename', '') or url.split('/')[-1]
            
            # Ingest into RAG pipeline
            if self.rag_pipeline and hasattr(self.rag_pipeline, 'process_documents'):
                result = await self.rag_pipeline.process_documents(
                    documents=[content],
                    document_titles=[title],
                    source_urls=[url]
                )
                
                return {
                    "url": url,
                    "title": title,
                    "content_length": len(content),
                    "ingestion_result": result,
                    "status": "success"
                }
            else:
                return {
                    "url": url,
                    "title": title, 
                    "content_length": len(content),
                    "status": "content_fetched",
                    "note": "RAG pipeline ingestion not available in this version"
                }
                
        except Exception as e:
            logger.error(f"Error ingesting {url}: {e}")
            return {"error": str(e)}
    
    async def process_uploaded_file(self, file_path: str, filename: Optional[str] = None) -> Dict[str, Any]:
        """Process an uploaded file using Docling Serve API"""
        try:
            import aiohttp
            import os
            
            # Check if file exists
            if not os.path.exists(file_path):
                return {"error": f"File not found: {file_path}"}
            
            # Get file info
            file_size = os.path.getsize(file_path)
            actual_filename = filename or os.path.basename(file_path)
            
            # Prepare file upload
            docling_url = "http://localhost:5001/v1/convert/file"
            
            async with aiohttp.ClientSession() as session:
                with open(file_path, 'rb') as file:
                    # Create multipart form data with correct field name
                    data = aiohttp.FormData()
                    data.add_field('files', file, filename=actual_filename)
                    
                    async with session.post(docling_url, data=data) as resp:
                        if resp.status == 200:
                            result = await resp.json()
                            
                            # Extract document content
                            if "document" in result:
                                doc = result["document"]
                                content = doc.get("md_content", "")
                                doc_filename = doc.get("filename", actual_filename)
                                
                                return {
                                    "file_path": file_path,
                                    "filename": doc_filename,
                                    "original_filename": actual_filename,
                                    "content": content,
                                    "content_length": len(content),
                                    "file_size": file_size,
                                    "method": "docling_serve_upload",
                                    "status": result.get("status", "unknown"),
                                    "processing_time": result.get("processing_time", 0)
                                }
                            else:
                                return {"error": f"No document in response for file: {actual_filename}"}
                        else:
                            error_text = await resp.text()
                            return {"error": f"Failed to process {actual_filename}: HTTP {resp.status} - {error_text}"}
                        
        except Exception as e:
            logger.error(f"Error processing file {file_path}: {e}")
            return {"error": str(e)}
    
    async def ingest_file_to_rag(self, file_path: str, custom_title: Optional[str] = None, filename: Optional[str] = None) -> Dict[str, Any]:
        """Process a file upload and ingest it into the RAG pipeline"""
        try:
            # First process the file
            process_result = await self.process_uploaded_file(file_path, filename)
            
            if 'error' in process_result:
                return {"error": f"Failed to process file: {process_result['error']}"}
            
            content = process_result.get('content', '')
            if not content:
                return {"error": "No content extracted from file"}
            
            # Use custom title or extract from filename
            title = custom_title or process_result.get('filename', '') or process_result.get('original_filename', '')
            
            # Ingest into RAG pipeline
            if self.rag_pipeline and hasattr(self.rag_pipeline, 'process_documents'):
                result = await self.rag_pipeline.process_documents(
                    documents=[content],
                    document_titles=[title],
                    source_urls=[f"file://{file_path}"]
                )
                
                return {
                    "file_path": file_path,
                    "title": title,
                    "content_length": len(content),
                    "file_size": process_result.get('file_size', 0),
                    "ingestion_result": result,
                    "processing_time": process_result.get('processing_time', 0),
                    "status": "success"
                }
            else:
                return {
                    "file_path": file_path,
                    "title": title,
                    "content_length": len(content),
                    "file_size": process_result.get('file_size', 0),
                    "processing_time": process_result.get('processing_time', 0),
                    "status": "file_processed",
                    "note": "RAG pipeline ingestion not available in this version"
                }
                
        except Exception as e:
            logger.error(f"Error ingesting file {file_path}: {e}")
            return {"error": str(e)}
    
    async def upload_file_to_llama_stack(self, file_path: str, custom_title: Optional[str] = None) -> Dict[str, Any]:
        """Upload file to Llama Stack Files API and optionally ingest to RAG"""
        try:
            if not self.files_client or not self.files_client.initialized:
                # Fallback to direct processing
                return await self.process_uploaded_file(file_path)
            
            logger.info(f"📁 Uploading file to Llama Stack Files API: {file_path}")
            
            # Upload to Files API
            upload_result = await self.files_client.upload_file(file_path)
            
            if 'error' in upload_result:
                return {"error": f"Failed to upload to Files API: {upload_result['error']}"}
            
            file_id = upload_result.get('file_id')
            filename = upload_result.get('filename', '')
            
            # Process content for RAG if needed
            title = custom_title or filename
            
            return {
                "file_id": file_id,
                "filename": filename,
                "title": title,
                "upload_status": "success",
                "bytes": upload_result.get('bytes', 0),
                "llama_stack_integration": True,
                "method": "llama_stack_files_api"
            }
            
        except Exception as e:
            logger.error(f"Error uploading file to Llama Stack: {e}")
            return {"error": str(e)}

    async def ingest_llama_stack_file_to_rag(self, file_id: str, custom_title: Optional[str] = None) -> Dict[str, Any]:
        """Ingest a file from Llama Stack Files API into RAG pipeline"""
        try:
            if not self.files_client or not self.files_client.initialized:
                return {"error": "Files API client not available"}
            
            logger.info(f"🗃️ Ingesting Llama Stack file to RAG: {file_id}")
            
            # Get file info
            file_info = await self.files_client.get_file_info(file_id)
            
            if 'error' in file_info:
                return {"error": f"Failed to get file info: {file_info['error']}"}
            
            # Add to vector store through Files API
            vector_result = await self.files_client.upload_to_vector_store(file_id)
            
            if 'error' in vector_result:
                return {"error": f"Failed to add to vector store: {vector_result['error']}"}
            
            filename = file_info.get('filename', '')
            title = custom_title or filename
            
            return {
                "file_id": file_id,
                "vector_file_id": vector_result.get('vector_file_id'),
                "title": title,
                "filename": filename,
                "status": "ingested_to_rag",
                "usage_bytes": vector_result.get('usage_bytes', 0),
                "llama_stack_integration": True,
                "method": "llama_stack_vector_integration"
            }
            
        except Exception as e:
            logger.error(f"Error ingesting Llama Stack file to RAG: {e}")
            return {"error": str(e)}

    async def list_llama_stack_files(self) -> Dict[str, Any]:
        """List files stored in Llama Stack Files API"""
        try:
            if not self.files_client or not self.files_client.initialized:
                return {"error": "Files API client not available"}
            
            return await self.files_client.list_files()
            
        except Exception as e:
            logger.error(f"Error listing Llama Stack files: {e}")
            return {"error": str(e)}

    async def get_files_api_stats(self) -> Dict[str, Any]:
        """Get Llama Stack Files API statistics"""
        try:
            if not self.files_client or not self.files_client.initialized:
                return {
                    "status": "not_available",
                    "files_api_enabled": False
                }
            
            return await self.files_client.get_stats()
            
        except Exception as e:
            logger.error(f"Error getting Files API stats: {e}")
            return {"error": str(e)}

    def get_available_tools(self) -> List[str]:
        """Get list of available tools"""
        return [
            "get_rag_stats",
            "fetch_web_content", 
            "ingest_web_content_to_rag",
            "process_uploaded_file",
            "ingest_file_to_rag",
            "upload_file_to_llama_stack",
            "ingest_llama_stack_file_to_rag",
            "list_llama_stack_files",
            "get_files_api_stats"
        ]
