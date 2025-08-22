"""
Llama Stack vector operations wrapper using actual Llama Stack vector providers
"""

import logging
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class LlamaVectorWrapper:
    """
    Wrapper class that provides unified vector operations interface
    Uses actual Llama Stack vector providers and vector_io APIs
    """

    def __init__(self, use_llama_stack: bool = False, **kwargs):
        self.use_llama_stack = use_llama_stack
        self.llama_vector_client = None
        self.feast_retriever = None
        self.config = kwargs

        if self.use_llama_stack:
            self._initialize_llama_stack()

    def _initialize_llama_stack(self):
        """Initialize Llama Stack vector operations using the client"""
        try:
            # Use Llama Stack client to connect to the running server
            from llama_stack_client import LlamaStackClient

            # Get server URL from config or use default
            server_url = self.config.get("llama_stack_url", "http://localhost:8321")

            # Initialize the client
            self.llama_vector_client = LlamaStackClient(base_url=server_url)
            logger.info(
                f"✅ Llama Stack vector client initialized successfully, connecting to {server_url}"
            )

        except ImportError as e:
            logger.error(f"Failed to import Llama Stack client: {e}")
            logger.warning("Falling back to Feast vector operations")
            self.use_llama_stack = False
        except Exception as e:
            logger.error(f"Failed to initialize Llama Stack vector client: {e}")
            logger.warning("Falling back to Feast vector operations")
            self.use_llama_stack = False

    def set_feast_retriever(self, feast_retriever):
        """Set the Feast retriever for fallback operations"""
        self.feast_retriever = feast_retriever
        logger.info("✅ Feast retriever set for vector operations")

    async def insert_chunks(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Insert chunks into vector database

        Args:
            chunks: List of chunk dictionaries with text, metadata, etc.

        Returns:
            Insertion result with metadata
        """
        if self.use_llama_stack and self.llama_vector_client:
            return await self._llama_stack_insert(chunks)
        else:
            return await self._feast_insert(chunks)

    async def _feast_insert(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Insert chunks using Feast (existing implementation)"""
        try:
            if not self.feast_retriever:
                raise ValueError("Feast retriever not available")

            # Use existing Feast insertion logic
            # This maintains backward compatibility
            result = await self.feast_retriever.insert_chunks(chunks)
            logger.info(f"✅ Inserted {len(chunks)} chunks using Feast")
            return result

        except Exception as e:
            logger.error(f"Feast insertion failed: {e}")
            raise

    async def _llama_stack_insert(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Insert chunks using Llama Stack client"""
        try:
            # Use Llama Stack client to make API calls to the server
            # Convert chunks to the format expected by the client
            llama_chunks = []
            for chunk in chunks:
                llama_chunk = {
                    "content": chunk.get("chunk_text", ""),
                    "metadata": {
                        "document_title": chunk.get("document_title", ""),
                        "chunk_index": chunk.get("chunk_index", 0),
                        "file_path": chunk.get("file_path", ""),
                        "chunk_length": chunk.get("chunk_length", 0),
                    },
                }
                llama_chunks.append(llama_chunk)

            # Insert using Llama Stack client
            await self.llama_vector_client.vector_io.insert_chunks(llama_chunks)

            logger.info(f"✅ Inserted {len(chunks)} chunks using Llama Stack client")
            return {
                "status": "success",
                "chunks_inserted": len(chunks),
                "method": "llama_stack_client",
                "details": "Chunks inserted via Llama Stack client API",
            }

        except Exception as e:
            logger.error(f"Llama Stack insertion failed: {e}")
            # Fall back to Feast
            logger.warning("Falling back to Feast insertion")
            return await self._feast_insert(chunks)

    async def query_chunks(
        self, query: str, top_k: int = 5, filters: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[Dict[str, Any]], List[float]]:
        """
        Query chunks from vector database

        Args:
            query: Query text
            top_k: Number of top results to return
            filters: Optional filters for the query

        Returns:
            Tuple of (chunks, scores)
        """
        if self.use_llama_stack and self.llama_vector_client:
            return await self._llama_stack_query(query, top_k, filters)
        else:
            return await self._feast_query(query, top_k, filters)

    async def _feast_query(
        self, query: str, top_k: int = 5, filters: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[Dict[str, Any]], List[float]]:
        """Query chunks using Feast (existing implementation)"""
        try:
            if not self.feast_retriever:
                raise ValueError("Feast retriever not available")

            # Use existing Feast query logic
            results = await self.feast_retriever.retrieve_documents(query, top_k)

            # Extract chunks and scores
            chunks = []
            scores = []
            for result in results:
                chunks.append(
                    {
                        "chunk_text": result.get("chunk_text", ""),
                        "document_title": result.get("document_title", ""),
                        "chunk_index": result.get("chunk_index", 0),
                        "file_path": result.get("file_path", ""),
                        "similarity_score": result.get("similarity_score", 0.0),
                    }
                )
                scores.append(result.get("similarity_score", 0.0))

            logger.info(f"✅ Retrieved {len(chunks)} chunks using Feast")
            return chunks, scores

        except Exception as e:
            logger.error(f"Feast query failed: {e}")
            raise

    async def _llama_stack_query(
        self, query: str, top_k: int = 5, filters: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[Dict[str, Any]], List[float]]:
        """Query chunks using Llama Stack vector_io"""
        try:
            from llama_stack.apis.vector_io import QueryChunksRequest

            # Create query request
            request = QueryChunksRequest(
                query=query, top_k=top_k, filters=filters or {}
            )

            # Query using Llama Stack vector_io
            response = await self.llama_vector_client.query_chunks(request)

            # Convert response to our format
            chunks = []
            scores = []

            for chunk_result in response.chunks:
                chunks.append(
                    {
                        "chunk_text": str(chunk_result.content),
                        "document_title": chunk_result.metadata.get(
                            "document_title", ""
                        ),
                        "chunk_index": chunk_result.metadata.get("chunk_index", 0),
                        "file_path": chunk_result.metadata.get("file_path", ""),
                        "similarity_score": getattr(chunk_result, "score", 0.0),
                    }
                )
                scores.append(getattr(chunk_result, "score", 0.0))

            logger.info(
                f"✅ Retrieved {len(chunks)} chunks using Llama Stack vector_io"
            )
            return chunks, scores

        except Exception as e:
            logger.error(f"Llama Stack query failed: {e}")
            # Fall back to Feast
            logger.warning("Falling back to Feast query")
            return await self._feast_query(query, top_k, filters)

    async def delete_chunks(
        self, filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Delete chunks from vector database

        Args:
            filters: Optional filters for deletion

        Returns:
            Deletion result
        """
        if self.use_llama_stack and self.llama_vector_client:
            return await self._llama_stack_delete(filters)
        else:
            return await self._feast_delete(filters)

    async def _feast_delete(
        self, filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Delete chunks using Feast (existing implementation)"""
        try:
            if not self.feast_retriever:
                raise ValueError("Feast retriever not available")

            # Use existing Feast deletion logic
            result = await self.feast_retriever.clear_all_documents()
            logger.info("✅ Deleted chunks using Feast")
            return result

        except Exception as e:
            logger.error(f"Feast deletion failed: {e}")
            raise

    async def _llama_stack_delete(
        self, filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Delete chunks using Llama Stack vector_io"""
        try:
            # Use Llama Stack vector_io delete functionality
            if hasattr(self.llama_vector_client, "delete_chunks"):
                await self.llama_vector_client.delete_chunks(filters or {})
                logger.info("✅ Deleted chunks using Llama Stack vector_io")
                return {
                    "status": "success",
                    "method": "llama_stack_vector_io",
                    "details": "Chunks deleted via Llama Stack vector_io",
                }
            else:
                # Fall back to Feast if delete method not available
                logger.info("Llama Stack delete method not available, using Feast")
                return await self._feast_delete(filters)

        except Exception as e:
            logger.error(f"Llama Stack deletion failed: {e}")
            # Fall back to Feast
            logger.warning("Falling back to Feast deletion")
            return await self._feast_delete(filters)

    def get_status(self) -> Dict[str, Any]:
        """Get current status of the vector wrapper"""
        return {
            "use_llama_stack": self.use_llama_stack,
            "llama_vector_client_available": self.llama_vector_client is not None,
            "feast_retriever_available": self.feast_retriever is not None,
            "config": self.config,
        }

    def switch_to_llama_stack(self) -> bool:
        """Switch to Llama Stack vector operations"""
        try:
            self._initialize_llama_stack()
            return self.use_llama_stack
        except Exception as e:
            logger.error(f"Failed to switch to Llama Stack: {e}")
            return False

    def switch_to_feast(self) -> bool:
        """Switch to Feast vector operations"""
        try:
            self.use_llama_stack = False
            return True
        except Exception as e:
            logger.error(f"Failed to switch to Feast: {e}")
            return False
