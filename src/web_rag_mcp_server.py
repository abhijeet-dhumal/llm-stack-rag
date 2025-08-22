#!/usr/bin/env python3
"""
Web RAG MCP Server
Provides tools for fetching web content and ingesting it into the RAG pipeline
"""

import asyncio
import logging
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import aiohttp
from fastmcp import FastMCP
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize MCP server
mcp = FastMCP("WebRAG")

# Import our RAG pipeline
import sys
import os

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Now import with proper module path
from src.feast_rag_pipeline import FeastRAGPipeline

# Global RAG pipeline instance
rag_pipeline = None


async def initialize_rag_pipeline():
    """Initialize the RAG pipeline"""
    global rag_pipeline
    try:
        logger.info("🚀 Initializing RAG pipeline for MCP server...")
        rag_pipeline = FeastRAGPipeline()
        logger.info("✅ RAG pipeline initialized successfully")
    except Exception as e:
        logger.error(f"❌ Failed to initialize RAG pipeline: {e}")
        raise


@mcp.tool()
async def fetch_web_content(
    url: str, extract_method: str = "docling_serve"
) -> Dict[str, Any]:
    """
    Fetch and extract content from a web URL using Docling Serve API.

    Args:
        url: The web URL to fetch content from
        extract_method: Always uses 'docling_serve' for consistent processing

    Returns:
        Dictionary containing extracted content and metadata
    """
    try:
        logger.info(f"🌐 Fetching content from: {url} via Docling Serve")

        # Validate URL
        parsed_url = urlparse(url)
        if not parsed_url.scheme or not parsed_url.netloc:
            return {"success": False, "error": "Invalid URL format", "url": url}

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
                    return {
                        "success": False,
                        "error": f"Docling Serve API error: HTTP {response.status} - {error_text}",
                        "url": url,
                    }
                
                result = await response.json()

        # Extract content from Docling Serve response
        if not result or result.get("status") != "success" or "document" not in result:
            error_msg = f"Docling Serve error: {result.get('errors', ['Unknown error'])}" if result else "No response from Docling Serve"
            return {
                "success": False,
                "error": error_msg,
                "url": url,
            }

        # Get the document from the response
        document = result["document"]
        
        # Extract title and content based on actual Docling Serve response structure
        title = document.get("filename", "")
        extracted_content = ""
        
        # Get document content - Docling Serve returns in md_content field
        if document.get("md_content"):
            extracted_content = document["md_content"]
        elif document.get("text_content"):
            extracted_content = document["text_content"]
        elif document.get("html_content"):
            extracted_content = document["html_content"]
        
        # If no content extracted, return error
        if not extracted_content:
            return {
                "success": False,
                "error": f"No extractable content found in Docling Serve response. Available fields: {list(document.keys())}",
                "url": url,
            }

        # Clean and prepare content
        extracted_content = extracted_content.strip()
        if not title:
            title = f"Web Content from {parsed_url.netloc}"

        result_data = {
            "success": True,
            "url": url,
            "title": title,
            "content": extracted_content,
            "content_length": len(extracted_content),
            "extraction_method": "docling_serve",
            "content_type": "application/json",  # From Docling Serve API
            "domain": parsed_url.netloc,
            "metadata": {
                "source_url": url,
                "extraction_method": "docling_serve",
                "content_type": "application/json",
                "domain": parsed_url.netloc,
                "title": title,
                "docling_document": document,  # Include full document for debugging
            },
        }

        logger.info(
            f"✅ Successfully extracted {len(extracted_content)} characters from {url} via Docling Serve"
        )
        return result_data

    except asyncio.TimeoutError:
        return {
            "success": False,
            "error": "Request timeout - Docling Serve took too long to respond",
            "url": url,
        }
    except Exception as e:
        logger.error(f"❌ Error fetching content from {url} via Docling Serve: {e}")
        return {"success": False, "error": str(e), "url": url}


@mcp.tool()
async def ingest_web_content_to_rag(
    url: str, extract_method: str = "docling_serve", custom_title: Optional[str] = None
) -> Dict[str, Any]:
    """
    Fetch web content and directly ingest it into the RAG pipeline.

    Args:
        url: The web URL to fetch and ingest
        extract_method: Method to use for content extraction
        custom_title: Optional custom title for the document

    Returns:
        Dictionary containing ingestion results
    """
    try:
        if not rag_pipeline:
            return {
                "success": False,
                "error": "RAG pipeline not initialized",
                "url": url,
            }

        logger.info(f"🔄 Fetching and ingesting content from: {url}")

        # First, fetch the content
        content_result = await fetch_web_content(url, extract_method)

        if not content_result["success"]:
            return content_result

        # Prepare content for ingestion
        title = custom_title or content_result["title"]
        content = content_result["content"]

        # Create a temporary file with the content
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        ) as tmp_file:
            # Write content in markdown format
            tmp_file.write(f"# {title}\n\n")
            tmp_file.write(f"**Source:** {url}\n\n")
            tmp_file.write(f"**Extracted using:** {extract_method}\n\n")
            tmp_file.write("---\n\n")
            tmp_file.write(content)
            tmp_file_path = tmp_file.name

        try:
            # Ingest into RAG pipeline
            ingestion_result = await rag_pipeline.process_document(
                file_path=tmp_file_path, original_filename=f"{title}.md"
            )

            # Clean up temporary file
            Path(tmp_file_path).unlink()

            if ingestion_result.get("status") == "success":
                result = {
                    "success": True,
                    "url": url,
                    "title": title,
                    "content_length": len(content),
                    "chunks_created": ingestion_result.get("chunks_created", 0),
                    "storage_method": ingestion_result.get("storage_method", "unknown"),
                    "extraction_method": extract_method,
                    "message": f"Successfully ingested web content from {url} with {ingestion_result.get('chunks_created', 0)} chunks",
                }
                logger.info(
                    f"✅ Successfully ingested content from {url} - {ingestion_result.get('chunks_created', 0)} chunks created"
                )
                return result
            else:
                return {
                    "success": False,
                    "error": f"RAG ingestion failed: {ingestion_result.get('message', 'Unknown error')}",
                    "url": url,
                }

        except Exception as e:
            # Clean up temporary file on error
            try:
                Path(tmp_file_path).unlink()
            except:
                pass
            raise e

    except Exception as e:
        logger.error(f"❌ Error ingesting content from {url}: {e}")
        return {"success": False, "error": str(e), "url": url}


@mcp.tool()
async def batch_ingest_urls(
    urls: List[str], extract_method: str = "trafilatura"
) -> Dict[str, Any]:
    """
    Batch ingest multiple URLs into the RAG pipeline.

    Args:
        urls: List of URLs to fetch and ingest
        extract_method: Method to use for content extraction

    Returns:
        Dictionary containing batch ingestion results
    """
    try:
        logger.info(f"📚 Starting batch ingestion of {len(urls)} URLs")

        results = []
        successful = 0
        failed = 0

        for i, url in enumerate(urls, 1):
            logger.info(f"🔄 Processing URL {i}/{len(urls)}: {url}")

            result = await ingest_web_content_to_rag(url, extract_method)
            results.append(result)

            if result["success"]:
                successful += 1
                logger.info(f"✅ Successfully processed {url}")
            else:
                failed += 1
                logger.error(
                    f"❌ Failed to process {url}: {result.get('error', 'Unknown error')}"
                )

        summary = {
            "success": True,
            "total_urls": len(urls),
            "successful": successful,
            "failed": failed,
            "success_rate": f"{(successful/len(urls)*100):.1f}%",
            "results": results,
            "message": f"Batch ingestion completed: {successful}/{len(urls)} URLs processed successfully",
        }

        logger.info(f"📊 Batch ingestion summary: {successful}/{len(urls)} successful")
        return summary

    except Exception as e:
        logger.error(f"❌ Error in batch ingestion: {e}")
        return {
            "success": False,
            "error": str(e),
            "total_urls": len(urls) if urls else 0,
        }


@mcp.tool()
async def search_ingested_content(query: str, top_k: int = 5) -> Dict[str, Any]:
    """
    Search through ingested content using the RAG pipeline.

    Args:
        query: Search query
        top_k: Number of top results to return

    Returns:
        Dictionary containing search results
    """
    try:
        if not rag_pipeline:
            return {"success": False, "error": "RAG pipeline not initialized"}

        logger.info(f"🔍 Searching for: {query}")

        # Use the RAG pipeline to search
        search_result = await rag_pipeline.query_documents(question=query, top_k=top_k)

        return {
            "success": True,
            "query": query,
            "answer": search_result.get("answer", ""),
            "sources": search_result.get("context_documents", []),
            "retrieved_chunks": search_result.get("retrieved_chunks", 0),
            "retrieval_method": search_result.get("retrieval_method", "unknown"),
        }

    except Exception as e:
        logger.error(f"❌ Error searching content: {e}")
        return {"success": False, "error": str(e), "query": query}


@mcp.tool()
async def get_rag_stats() -> Dict[str, Any]:
    """
    Get statistics about the RAG pipeline and ingested content.

    Returns:
        Dictionary containing RAG pipeline statistics
    """
    try:
        if not rag_pipeline:
            return {"success": False, "error": "RAG pipeline not initialized"}

        # Get database statistics
        stats = await rag_pipeline.get_database_stats()

        return {
            "success": True,
            "stats": stats,
            "pipeline_status": "ready" if rag_pipeline else "not_initialized",
        }

    except Exception as e:
        logger.error(f"❌ Error getting RAG stats: {e}")
        return {"success": False, "error": str(e)}


@mcp.tool()
async def process_document_url(
    url: str, force_format: Optional[str] = None
) -> Dict[str, Any]:
    """
    Process a document URL using Docling for advanced format support.
    Supports PDF, DOCX, PPTX, XLSX, HTML, images, and more.

    Args:
        url: The document URL to process
        force_format: Optional format to force (pdf, docx, html, etc.)

    Returns:
        Dictionary containing processed document content and metadata
    """
    try:
        logger.info(f"📄 Processing document from URL: {url}")

        # Download the document to a temporary file
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=60) as response:
                if response.status != 200:
                    return {
                        "success": False,
                        "error": f"HTTP {response.status}: {response.reason}",
                        "url": url,
                    }

                content_type = response.headers.get("content-type", "")
                content = await response.read()

        # Determine file extension from URL or content type
        parsed_url = urlparse(url)
        file_extension = Path(parsed_url.path).suffix.lower()
        
        if not file_extension:
            # Try to determine from content type
            if "pdf" in content_type:
                file_extension = ".pdf"
            elif "word" in content_type or "officedocument" in content_type:
                file_extension = ".docx"
            elif "powerpoint" in content_type or "presentation" in content_type:
                file_extension = ".pptx"
            elif "excel" in content_type or "spreadsheet" in content_type:
                file_extension = ".xlsx"
            elif "html" in content_type:
                file_extension = ".html"
            else:
                file_extension = ".html"  # Default fallback

        # Override with forced format if provided
        if force_format:
            file_extension = f".{force_format.lower()}"

        # Create temporary file with appropriate extension
        with tempfile.NamedTemporaryFile(suffix=file_extension, delete=False) as tmp_file:
            tmp_file.write(content)
            tmp_file_path = tmp_file.name

        try:
            # Initialize Docling converter
            converter = DocumentConverter()
            
            # Convert the document
            logger.info(f"🔧 Converting document with Docling (detected format: {file_extension})")
            result = converter.convert(tmp_file_path)
            
            # Extract content in different formats
            markdown_content = result.document.export_to_markdown()
            
            # Try to get JSON representation for metadata
            try:
                json_content = result.document.export_to_json()
                doc_json = json.loads(json_content) if isinstance(json_content, str) else json_content
            except:
                doc_json = {}
            
            # Extract metadata
            title = ""
            try:
                doc_metadata = getattr(result.document, 'metadata', None)
                title = getattr(doc_metadata, 'title', '') if doc_metadata else ""
                if not title and 'title' in doc_json:
                    title = doc_json['title']
                if not title:
                    title = f"Document from {parsed_url.netloc}"
            except:
                title = f"Document from {parsed_url.netloc}"

            # Clean up temporary file
            Path(tmp_file_path).unlink()

            return {
                "success": True,
                "url": url,
                "title": title,
                "content": markdown_content,
                "content_length": len(markdown_content),
                "format": file_extension.lstrip('.'),
                "content_type": content_type,
                "extraction_method": "docling",
                "metadata": {
                    "source_url": url,
                    "format": file_extension.lstrip('.'),
                    "content_type": content_type,
                    "title": title,
                    "docling_metadata": doc_json.get('metadata', {}) if doc_json else {},
                },
                "message": f"Successfully processed {file_extension} document using Docling"
            }

        except Exception as docling_error:
            # Clean up temporary file
            try:
                Path(tmp_file_path).unlink()
            except:
                pass
            
            logger.error(f"❌ Docling processing failed: {docling_error}")
            return {
                "success": False,
                "error": f"Document processing failed: {str(docling_error)}",
                "url": url,
                "format": file_extension.lstrip('.'),
            }

    except Exception as e:
        logger.error(f"❌ Error processing document from {url}: {e}")
        return {"success": False, "error": str(e), "url": url}


@mcp.tool()
async def extract_links_from_page(
    url: str, filter_domain: bool = True
) -> Dict[str, Any]:
    """
    Extract all links from a web page for potential batch processing.

    Args:
        url: The web URL to extract links from
        filter_domain: Whether to only return links from the same domain

    Returns:
        Dictionary containing extracted links
    """
    try:
        logger.info(f"🔗 Extracting links from: {url}")

        parsed_base_url = urlparse(url)
        base_domain = parsed_base_url.netloc

        # Fetch the web page
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=30) as response:
                if response.status != 200:
                    return {
                        "success": False,
                        "error": f"HTTP {response.status}: {response.reason}",
                        "url": url,
                    }

                html_content = await response.text()

        # Parse HTML and extract links
        soup = BeautifulSoup(html_content, "html.parser")
        links = []

        for link_tag in soup.find_all("a", href=True):
            href = link_tag["href"]

            # Convert relative URLs to absolute
            if href.startswith("/"):
                full_url = urljoin(url, href)
            elif href.startswith("http"):
                full_url = href
            else:
                full_url = urljoin(url, href)

            # Filter by domain if requested
            if filter_domain:
                parsed_link = urlparse(full_url)
                if parsed_link.netloc != base_domain:
                    continue

            # Get link text
            link_text = link_tag.get_text(strip=True)

            links.append(
                {"url": full_url, "text": link_text, "title": link_tag.get("title", "")}
            )

        # Remove duplicates
        unique_links = []
        seen_urls = set()
        for link in links:
            if link["url"] not in seen_urls:
                unique_links.append(link)
                seen_urls.add(link["url"])

        return {
            "success": True,
            "source_url": url,
            "total_links": len(unique_links),
            "domain_filtered": filter_domain,
            "base_domain": base_domain,
            "links": unique_links,
        }

    except Exception as e:
        logger.error(f"❌ Error extracting links from {url}: {e}")
        return {"success": False, "error": str(e), "url": url}


def main():
    """Main function to start the MCP server"""
    try:
        # Initialize RAG pipeline synchronously
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(initialize_rag_pipeline())
        
        # Start MCP server
        logger.info("🚀 Starting Web RAG MCP Server on http://localhost:8001/sse")
        logger.info("📋 Available tools:")
        logger.info("  - fetch_web_content: Extract content from any web URL (supports trafilatura, readability, beautifulsoup, docling)")
        logger.info("  - process_document_url: Advanced document processing using Docling (PDF, DOCX, PPTX, XLSX, HTML, images)")
        logger.info("  - ingest_web_content_to_rag: Fetch and ingest web content into RAG")
        logger.info("  - batch_ingest_urls: Batch process multiple URLs")
        logger.info("  - search_ingested_content: Search through ingested content")
        logger.info("  - get_rag_stats: Get RAG pipeline statistics")
        logger.info("  - extract_links_from_page: Extract links from a web page")
        logger.info("")
        logger.info("🔧 Docling Integration Features:")
        logger.info("  - Advanced PDF understanding with layout, reading order, tables")
        logger.info("  - Support for DOCX, PPTX, XLSX, HTML, images (PNG, TIFF, JPEG)")
        logger.info("  - OCR support for scanned documents")
        logger.info("  - Unified DoclingDocument representation")
        logger.info("  - Export to Markdown, HTML, JSON formats")

        # Run the MCP server
        mcp.run(transport="sse", port=8001)

    except Exception as e:
        logger.error(f"❌ Failed to start MCP server: {e}")
        raise


if __name__ == "__main__":
    main()
