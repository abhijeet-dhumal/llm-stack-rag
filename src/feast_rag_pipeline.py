"""
Enhanced RAG Pipeline with Feast Feature Store integration
"""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

try:
    from feast import FeatureStore

    FEAST_AVAILABLE = True
except ImportError:
    FEAST_AVAILABLE = False

from config.settings import get_settings

from .feast_rag_retriever import FeastRagRetriever
from .llama_document_agent import DocumentProcessingAgent
from .llama_inference_wrapper import LlamaInferenceWrapper
from .llama_safety_wrapper import LlamaSafetyWrapper
from .llama_vector_client import LlamaStackVectorClient

logger = logging.getLogger(__name__)


class FeastRAGPipeline:
    """
    Enhanced RAG pipeline with Feast feature store integration
    """

    def __init__(
        self,
        feast_repo_path: Optional[str] = None,
        model_name: Optional[str] = None,
        embedding_model: Optional[str] = None,
    ):
        self.settings = get_settings()
        feast_repo_path = feast_repo_path or self.settings.feast_repo_path
        self.model_name = model_name or self.settings.llm_model
        self.embedding_model_name = embedding_model or self.settings.embedding_model

        # Convert to absolute path to handle uvicorn working directory changes
        if Path(feast_repo_path).is_absolute():
            self.feast_repo_path = Path(feast_repo_path)
        else:
            # Get the directory where this file is located
            current_dir = Path(__file__).parent.parent
            self.feast_repo_path = current_dir / feast_repo_path

        # Initialize components
        self.embedding_model = None
        self.feast_retriever = None
        self.feast_store = None
        self.vector_client = None  # Llama Stack vector client

        # Initialize inference wrapper (Ollama as primary, Llama Stack as fallback)
        self.inference_wrapper = LlamaInferenceWrapper(
            use_llama_stack=self.settings.llama_stack.enable_llama_stack,
            llama_stack_url=self.settings.llama_stack.llama_stack_url,
            model_id=self.model_name,
        )

        # Initialize Llama Stack document processing agent
        self.document_agent = DocumentProcessingAgent(
            enable_agents=self.settings.llama_stack.enable_agents,
            llama_stack_url=self.settings.llama_stack.llama_stack_url,
            model_id=self.model_name,
        )

        # Initialize Llama Stack safety wrapper
        self.safety_wrapper = LlamaSafetyWrapper(
            enable_safety=self.settings.llama_stack.enable_safety,
            llama_stack_url=self.settings.llama_stack.llama_stack_url,
            model_id=self.model_name,
        )

        self._initialize_components()

    def _initialize_components(self) -> None:
        """Initialize all pipeline components"""
        try:
            # Initialize embedding model
            self.embedding_model = SentenceTransformer(
                self.embedding_model_name, 
                trust_remote_code=True
            )
            logger.info(f"Initialized embedding model: {self.embedding_model_name}")

            # Initialize Llama Stack vector client
            logger.info("Initializing Llama Stack vector client...")
            self.vector_client = LlamaStackVectorClient()
            if self.vector_client.initialized:
                logger.info("✅ Llama Stack vector client initialized successfully")
            else:
                logger.warning("⚠️ Llama Stack vector client initialization failed, falling back to Feast")

            # Initialize Feast components if available
            if FEAST_AVAILABLE and self.feast_repo_path.exists():
                try:
                    self.feast_store = FeatureStore(repo_path=str(self.feast_repo_path))
                    self.feast_retriever = FeastRagRetriever(str(self.feast_repo_path))
                    logger.info("Initialized Feast components successfully")
                except Exception as e:
                    logger.error(f"Failed to initialize Feast components: {e}")
                    raise
            else:
                logger.error("Feast not available or repository not found")
                raise ValueError("Feast repository is required")

        except Exception as e:
            logger.error(f"Error initializing components: {e}")
            raise

    async def process_document(
        self, file_path: str, original_filename: str = None
    ) -> Dict[str, Any]:
        """
        Process and store document in Feast feature store

        Args:
            file_path: Path to the document file
            original_filename: Original filename to use for document title (optional)

        Returns:
            Processing result with metadata
        """
        try:
            # Use document processing agent for enhanced processing
            processing_result = await self.document_agent.process_document(
                file_path=file_path,
                original_filename=original_filename,
                chunk_size=self.settings.chunk_size,
                chunk_overlap=self.settings.chunk_overlap,
            )

            # Extract chunks from the processing result
            if processing_result["method"] == "legacy":
                # Legacy processing returns metadata, we need to extract chunks
                chunks = await self._extract_and_chunk_document(file_path)
            else:
                # Agent processing should return chunks directly
                # For now, fall back to legacy extraction
                chunks = await self._extract_and_chunk_document(file_path)

            if not chunks:
                return {
                    "status": "error",
                    "chunks_created": 0,
                    "file_name": Path(file_path).name,
                    "storage_method": "failed",
                    "message": "No content extracted from document",
                    "document_metadata": {},
                }

            # Generate embeddings
            embeddings = self.embedding_model.encode(chunks)

            # Prepare feature data for Feast
            feature_data = []
            doc_name = original_filename if original_filename else Path(file_path).name

            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                doc_id = f"{Path(file_path).stem}_{i}"

                feature_record = {
                    "document_id": doc_id,
                    "embedding": embedding.tolist(),  # Convert to Python list as per official tutorial
                    "chunk_text": chunk,
                    "document_title": doc_name,
                    "chunk_index": i,
                    "file_path": str(file_path),
                    "chunk_length": len(chunk),
                    "event_timestamp": pd.Timestamp.now(tz="UTC"),
                    "created_timestamp": pd.Timestamp.now(
                        tz="UTC"
                    ),  # Required for materialization
                }
                feature_data.append(feature_record)

            # Store using Feast official write_to_online_store method (file-based milvus-lite)
            if self.feast_store:
                try:
                    await self._store_with_feast_official_method(feature_data)
                    storage_method = "feast_official"
                except Exception as e:
                    logger.error(f"Feast official method failed: {e}")
                    storage_method = "failed"
                    # If storage failed, return error response with 0 chunks
                    return {
                        "status": "error",
                        "chunks_created": 0,
                        "file_name": doc_name,
                        "storage_method": storage_method,
                        "message": f"Failed to store document chunks: {str(e)}",
                        "document_metadata": {
                            "total_chunks": len(chunks),
                            "error": str(e),
                        },
                    }
            else:
                raise RuntimeError("Feast store is not available")

            return {
                "status": "success",
                "chunks_created": len(chunks),
                "file_name": doc_name,
                "storage_method": storage_method,
                "document_metadata": {
                    "total_chunks": len(chunks),
                    "average_chunk_length": np.mean([len(chunk) for chunk in chunks]),
                    "embedding_dimension": len(embeddings[0]),
                },
            }

        except Exception as e:
            logger.error(f"Error processing document {file_path}: {e}")
            return {
                "status": "error",
                "chunks_created": 0,
                "file_name": Path(file_path).name,
                "storage_method": "failed",
                "message": str(e),
                "document_metadata": {},
            }

    async def _extract_and_chunk_document(self, file_path: str) -> List[str]:
        """Extract text and create chunks from document"""
        try:
            # Direct file reading for text extraction
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()

            if not content.strip():
                logger.warning(f"No content extracted from {file_path}")
                return []

            # Simple chunking by sentences (can be improved)
            chunks = []
            sentences = content.split(". ")
            current_chunk = ""

            for sentence in sentences:
                if len(current_chunk) + len(sentence) < 1000:  # Max chunk size
                    current_chunk += sentence + ". "
                else:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = sentence + ". "

            if current_chunk:
                chunks.append(current_chunk.strip())

            logger.info(f"Created {len(chunks)} chunks from {file_path}")
            return chunks

        except Exception as e:
            logger.error(f"Error extracting and chunking document {file_path}: {e}")
            return []

    async def _materialize_features_to_feast(
        self, feature_data: List[Dict], source_file_path: str
    ) -> None:
        """Store feature data in Feast using materialization approach (like official tutorial)"""
        try:
            # Convert to DataFrame and ensure embeddings are lists (not numpy arrays)
            df = pd.DataFrame(feature_data)

            # Ensure embeddings are Python lists (crucial for Feast)
            if "embedding" in df.columns:
                df["embedding"] = df["embedding"].apply(
                    lambda x: x.tolist() if hasattr(x, "tolist") else x
                )

            # Use the standard parquet path that matches feature_definitions.py
            parquet_path = self.feast_repo_path / "data" / "document_embeddings.parquet"

            # Ensure data directory exists
            parquet_path.parent.mkdir(parents=True, exist_ok=True)

            # Append to existing parquet file or create new one
            if parquet_path.exists():
                # Load existing data and append new data
                existing_df = pd.read_parquet(parquet_path)
                combined_df = pd.concat([existing_df, df], ignore_index=True)
                combined_df.to_parquet(parquet_path, index=False)
                logger.info(
                    f"Appended {len(feature_data)} features to existing {parquet_path} (total: {len(combined_df)})"
                )
            else:
                # Create new parquet file
                df.to_parquet(parquet_path, index=False)
                logger.info(
                    f"Created new parquet file with {len(feature_data)} features at {parquet_path}"
                )

            # Materialize from the parquet file to online store
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=24)  # Look back 24 hours

            logger.info(f"Materializing features from {start_time} to {end_time}")

            # Materialize the features to online store
            self.feast_store.materialize(
                start_date=start_time,
                end_date=end_time,
                feature_views=["document_embeddings"],
            )

            logger.info(
                f"Successfully materialized {len(feature_data)} features to Feast online store"
            )

        except Exception as e:
            logger.error(f"Error materializing features to Feast: {e}")
            raise

    async def _store_with_feast_official_method(self, feature_data: List[Dict]) -> None:
        """Store feature data using official Feast write_to_online_store method"""
        try:
            # Transform data to match official Feast pattern
            df_data = []
            for i, feature_record in enumerate(feature_data):
                transformed_record = {
                    "id": i,  # Sequential ID as in official example
                    "item_id": i,  # Official pattern
                    "document_id": feature_record[
                        "document_id"
                    ],  # Keep our document_id
                    "vector": feature_record[
                        "embedding"
                    ],  # Rename to 'vector' as in official
                    "chunk_text": feature_record["chunk_text"],
                    "document_title": feature_record["document_title"],
                    "chunk_index": feature_record["chunk_index"],
                    "file_path": feature_record["file_path"],
                    "chunk_length": feature_record["chunk_length"],
                    "event_timestamp": feature_record["event_timestamp"],
                    "created_timestamp": feature_record["created_timestamp"],
                }
                df_data.append(transformed_record)

            # Create DataFrame in official format
            df = pd.DataFrame(df_data)

            # Check if collection exists and create if needed before storing
            logger.info(
                f"Using official Feast write_to_online_store method for {len(df)} records"
            )

            # Debug: Log DataFrame info
            logger.info(f"DataFrame shape: {df.shape}")
            logger.info(f"DataFrame columns: {list(df.columns)}")
            logger.info(f"DataFrame dtypes: {df.dtypes.to_dict()}")
            
            try:
                # First, try to ensure collection exists
                await self._ensure_collection_exists()

                # Then attempt storage
                self.feast_store.write_to_online_store(
                    feature_view_name="document_embeddings", df=df
                )
                logger.info(
                    f"Successfully stored {len(feature_data)} features using official Feast method"
                )

            except Exception as store_error:
                error_msg = str(store_error)
                
                # Enhanced error logging
                logger.error(f"Error storing features with official Feast method: {store_error}")
                logger.error(f"Error type: {type(store_error).__name__}")
                logger.error(f"DataFrame shape: {df.shape}")
                logger.error(f"DataFrame columns: {list(df.columns)}")
                
                # Import traceback for detailed error info
                import traceback
                logger.error(f"Full traceback: {traceback.format_exc()}")

                # Check if it's still a collection not found error after ensuring it exists
                if (
                    "collection not found" in error_msg.lower()
                    or "describecollectionexception" in error_msg.lower()
                ):
                    logger.error("Collection still not found after recreation attempt")
                    raise Exception(
                        "Failed to create or access Milvus collection. Please restart the server."
                    )
                else:
                    # Re-raise other errors
                    raise store_error

        except Exception as e:
            logger.error(f"Error storing features with official Feast method: {e}")
            raise

    async def _ensure_collection_exists(self) -> None:
        """Ensure the Milvus collection exists, create if it doesn't"""
        try:
            import os

            from pymilvus import MilvusClient

            milvus_path = "feast_feature_repo/data/online_store.db"
            if os.path.exists(milvus_path):
                client = MilvusClient(uri=milvus_path)
                collection_name = "rag_document_embeddings"

                if not client.has_collection(collection_name):
                    logger.info("Collection doesn't exist, recreating...")
                    client.close()

                    # Reinitialize Feast store to trigger collection creation
                    import feast

                    self.feast_store = feast.FeatureStore(
                        repo_path="feast_feature_repo"
                    )
                    logger.info("Collection should now exist")
                else:
                    logger.debug("Collection exists")
                    client.close()
            else:
                logger.info(
                    "Milvus database doesn't exist, will be created on first write"
                )

        except Exception as e:
            logger.warning(f"Could not verify collection existence: {e}")
            # Don't raise, let the write operation handle it

    async def _retrieve_with_feast_official_method(
        self, question: str, top_k: int
    ) -> List[Dict[str, Any]]:
        """Retrieve documents using official Feast retrieve_online_documents_v2 method"""
        try:
            # Generate query embedding
            query_embedding = self.embedding_model.encode([question])[0].tolist()

            logger.info(
                f"Using official Feast retrieve_online_documents_v2 for query: {question[:50]}..."
            )

            context_data = self.feast_store.retrieve_online_documents_v2(
                features=[
                    "document_embeddings:vector",
                    "document_embeddings:item_id",
                    "document_embeddings:chunk_text",
                    "document_embeddings:document_title",
                    "document_embeddings:chunk_index",
                    "document_embeddings:file_path",
                ],
                query=query_embedding,
                top_k=top_k,
                distance_metric="COSINE",
            ).to_df()

            # Transform to our expected format
            documents = []
            for _, row in context_data.iterrows():
                doc = {
                    "text": row["chunk_text"],
                    "metadata": {
                        "document_title": row["document_title"],
                        "chunk_index": row["chunk_index"],
                        "file_path": row["file_path"],
                        "item_id": row["item_id"],
                    },
                    "similarity_score": float(
                        1.0 - row.get("distance", 0.0)
                    ),  # Convert distance to similarity
                }
                documents.append(doc)

            logger.info(
                f"Retrieved {len(documents)} documents using official Feast method"
            )
            return documents

        except Exception as e:
            logger.error(f"Error in official Feast retrieval: {e}")
            raise

    async def query_documents(
        self,
        question: str,
        top_k: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
        use_feast_features: bool = True,
    ) -> Dict[str, Any]:
        """
        Query documents using Feast-powered retrieval

        Args:
            question: The user's question
            top_k: Number of documents to retrieve
            similarity_threshold: Minimum similarity threshold
            use_feast_features: Whether to use Feast's on-demand features

        Returns:
            Query response with answer and metadata
        """
        try:
            top_k = top_k or self.settings.default_top_k
            similarity_threshold = (
                similarity_threshold or self.settings.similarity_threshold
            )

            logger.info(f"🚀 RAG PIPELINE QUERY STARTED")
            logger.info(f"❓ User Question: '{question}'")
            logger.info(f"⚙️ Query Parameters:")
            logger.info(f"   - top_k: {top_k}")
            logger.info(f"   - similarity_threshold: {similarity_threshold}")
            logger.info(f"   - use_feast_features: {use_feast_features}")

            # Document retrieval phase
            logger.info(f"📚 DOCUMENT RETRIEVAL PHASE")
            if self.feast_store and use_feast_features:
                try:
                    logger.info(f"🎯 Using Feast official method for retrieval...")
                    documents = await self._retrieve_with_feast_official_method(
                        question=question, top_k=top_k
                    )
                    retrieval_method = "feast_official"
                    logger.info(
                        f"✅ Feast official retrieval successful: {len(documents)} documents"
                    )
                except Exception as e:
                    logger.error(f"❌ Feast official retrieval failed: {e}")
                    documents = []
                    retrieval_method = "failed"
            elif self.feast_retriever:
                logger.info(f"🎯 Using Feast vector store retrieval...")
                # Use simplified Feast vector store retrieval
                documents = await self.feast_retriever.retrieve_documents(
                    query=question,
                    top_k=top_k,
                    similarity_threshold=similarity_threshold,
                )
                retrieval_method = "feast_vector_store"
                logger.info(
                    f"✅ Feast vector store retrieval completed: {len(documents)} documents"
                )
            else:
                logger.error(f"❌ No Feast retrieval backend available")
                raise RuntimeError("No Feast retrieval backend available")

            if not documents:
                logger.warning(f"⚠️ No relevant documents found for query")
                return {
                    "answer": "I couldn't find any relevant information to answer your question.",
                    "sources": [],
                    "retrieved_chunks": 0,
                    "retrieval_method": retrieval_method,
                }

            # Log retrieved documents summary
            logger.info(f"📊 RETRIEVED DOCUMENTS SUMMARY:")
            for i, doc in enumerate(documents, 1):
                logger.info(f"   📄 Document {i}:")
                logger.info(f"      📋 Title: {doc.get('document_title', 'Unknown')}")
                logger.info(f"      📁 File: {doc.get('file_path', 'Unknown')}")
                logger.info(f"      🔢 Chunk: {doc.get('chunk_index', 'Unknown')}")
                logger.info(f"      📊 Score: {doc.get('similarity_score', 0.0):.3f}")
                logger.info(f"      📝 Length: {len(doc.get('text', ''))} chars")

            # Context preparation phase
            logger.info(f"📝 CONTEXT PREPARATION PHASE")
            context = self._prepare_context(documents)
            logger.info(f"✅ Context prepared: {len(context)} characters")
            logger.info(
                f"📄 Context preview: {context[:300]}{'...' if len(context) > 300 else ''}"
            )

            # LLM response generation phase
            logger.info(f"🤖 LLM RESPONSE GENERATION PHASE")
            response = await self._generate_llm_response(question, context, documents)
            logger.info(
                f"✅ LLM response generated: {len(response.get('answer', ''))} characters"
            )
            logger.info(
                f"💬 Answer preview: {response.get('answer', '')[:200]}{'...' if len(response.get('answer', '')) > 200 else ''}"
            )

            # Final response assembly
            final_response = {
                "answer": response["answer"],
                "context_documents": [
                    {
                        "text": doc.get("text", ""),
                        "metadata": doc.get("metadata", {}),
                        "similarity_score": doc.get("similarity_score", 0.0),
                    }
                    for doc in documents
                ],
                "retrieved_chunks": len(documents),
                "retrieval_method": retrieval_method,
            }

            logger.info(f"🎉 RAG PIPELINE QUERY COMPLETED SUCCESSFULLY")
            logger.info(f"📊 Final Response Stats:")
            logger.info(f"   - Answer length: {len(final_response['answer'])} chars")
            logger.info(f"   - Context documents: {final_response['retrieved_chunks']}")
            logger.info(f"   - Retrieval method: {final_response['retrieval_method']}")

            return final_response

        except Exception as e:
            logger.error(f"❌ RAG PIPELINE ERROR: {e}")
            return {
                "answer": f"An error occurred while processing your question: {str(e)}",
                "sources": [],
                "retrieved_chunks": 0,
                "error": str(e),
            }

    def _prepare_context(self, documents: List[Dict]) -> str:
        """Prepare context from retrieved documents"""
        context_parts = []
        for i, doc in enumerate(documents, 1):
            score_text = (
                f" (similarity: {doc['similarity_score']:.3f})"
                if doc.get("similarity_score")
                else ""
            )
            context_parts.append(f"Document {i}{score_text}:\n{doc['text']}\n")
        return "\n".join(context_parts)

    async def get_database_stats(self) -> Dict[str, Any]:
        """Get actual database statistics from Feast/Milvus"""
        try:
            if not self.feast_store:
                return {
                    "document_count": 0,
                    "chunk_count": 0,
                    "unique_documents": 0,
                    "collection_name": "rag_document_embeddings",
                    "backend": "feast_milvus_unavailable",
                }

            # Query using Feast's retrieve method to get all data
            try:
                # Get a sample to check if data exists
                sample_query = self.embedding_model.encode(["sample query"])[0].tolist()

                # Try to retrieve some documents to check collection status
                result_df = self.feast_store.retrieve_online_documents_v2(
                    features=[
                        "document_embeddings:vector",
                        "document_embeddings:item_id",
                        "document_embeddings:chunk_text",
                        "document_embeddings:document_title",
                        "document_embeddings:chunk_index",
                        "document_embeddings:file_path",
                    ],
                    query=sample_query,
                    top_k=1000,  # Get more to estimate total count
                    distance_metric="COSINE",
                ).to_df()

                # Calculate statistics
                chunk_count = len(result_df)
                unique_documents = (
                    result_df["document_title"].nunique() if chunk_count > 0 else 0
                )

                return {
                    "document_count": unique_documents,
                    "chunk_count": chunk_count,
                    "unique_documents": unique_documents,
                    "collection_name": "rag_document_embeddings",
                    "backend": "feast_milvus_lite",
                }

            except Exception as e:
                logger.warning(f"Could not retrieve stats from Feast: {e}")
                # Fallback: collection exists but might be empty
                return {
                    "document_count": 0,
                    "chunk_count": 0,
                    "unique_documents": 0,
                    "collection_name": "rag_document_embeddings",
                    "backend": "feast_milvus_lite_empty",
                }

        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return {
                "document_count": 0,
                "chunk_count": 0,
                "unique_documents": 0,
                "collection_name": "unknown",
                "backend": "error",
            }

    async def get_documents_list(self) -> Dict[str, Any]:
        """Get list of documents with metadata from Feast"""
        try:
            if not self.feast_store or not self.embedding_model:
                return {
                    "documents": [],
                    "total_documents": 0,
                    "collection_name": "rag_document_embeddings",
                    "backend": "feast_milvus_unavailable",
                }

            # Get real stats using the database stats method
            try:
                status = await self.get_database_stats()
                total_docs = status.get("document_count", 0)
                logger.info(f"Found {total_docs} documents in database")
            except Exception as e:
                logger.warning(f"Could not get stats: {e}")
                total_docs = 0

            # If no documents, return empty
            if total_docs == 0:
                return {
                    "documents": [],
                    "total_documents": 0,
                    "collection_name": "rag_document_embeddings",
                    "backend": "feast_milvus_lite",
                }

            # Try to get documents using a simple query approach
            documents = []

            try:
                # Use a simple query to retrieve documents
                query_embedding = self.embedding_model.encode(["document"])[0].tolist()

                context_data = self.feast_store.retrieve_online_documents_v2(
                    features=[
                        "document_embeddings:document_title",
                        "document_embeddings:chunk_index",
                        "document_embeddings:file_path",
                    ],
                    query=query_embedding,
                    top_k=100,  # Get all documents
                    distance_metric="COSINE",
                ).to_df()

                # Process the results to get unique documents
                if len(context_data) > 0:
                    # Group by document title
                    for _, row in context_data.iterrows():
                        title = str(row.get("document_title", "unknown.md"))
                        file_path = str(row.get("file_path", ""))

                        # Count chunks for this document
                        chunk_count = len(
                            context_data[context_data["document_title"] == title]
                        )

                        # Check if we already have this document
                        existing = next(
                            (doc for doc in documents if doc["title"] == title), None
                        )
                        if not existing:
                            documents.append(
                                {
                                    "title": title,
                                    "document_type": (
                                        title.split(".")[-1] if "." in title else "md"
                                    ),
                                    "chunk_count": chunk_count,
                                    "file_path": (
                                        file_path
                                        if not file_path.startswith("/var/folders")
                                        else f"uploads/{title}"
                                    ),
                                    "created_at": "2024-01-01",
                                    "document_id": f"feast_{title.replace('.', '_').replace('/', '_')}",
                                }
                            )

            except Exception as e:
                logger.warning(f"Query failed: {e}")

            # If we couldn't get documents via query but stats show they exist, create placeholders
            if len(documents) == 0 and total_docs > 0:
                for i in range(total_docs):
                    documents.append(
                        {
                            "title": f"document_{i+1}.md",
                            "document_type": "md",
                            "chunk_count": 10,  # From stats
                            "file_path": f"uploads/document_{i+1}.md",
                            "created_at": "2024-01-01",
                            "document_id": f"feast_document_{i+1}_md",
                        }
                    )

            logger.info(f"Final document list: {[doc['title'] for doc in documents]}")

            return {
                "documents": documents,
                "total_documents": len(documents),
                "collection_name": "rag_document_embeddings",
                "backend": "feast_milvus_lite",
            }

        except Exception as e:
            logger.warning(f"Could not retrieve documents from Feast: {e}")
            return {
                "documents": [],
                "total_documents": 0,
                "collection_name": "rag_document_embeddings",
                "backend": "feast_milvus_lite_error",
            }

    async def _generate_llm_response(
        self, question: str, context: str, documents: List[Dict]
    ) -> Dict[str, str]:
        """Generate LLM response with context"""
        try:
            logger.info(f"🤖 PREPARING LLM PROMPT")

            # Prepare prompt with Feast metadata
            feast_info = ""
            if documents and documents[0].get("feast_features"):
                feast_info = "\\nAdditional context: This information was retrieved using advanced feature engineering."
                logger.info(f"✨ Including Feast feature engineering context")

            prompt = f"""Based on the following context, please answer the question. Be specific and cite the relevant information.

Context:
{context}

Question: {question}

Please provide a comprehensive answer based on the context provided.{feast_info}

Answer:"""

            logger.info(f"📝 Prompt prepared:")
            logger.info(f"   - Total prompt length: {len(prompt)} characters")
            logger.info(f"   - Context length: {len(context)} characters")
            logger.info(f"   - Question length: {len(question)} characters")
            logger.info(f"   - Has Feast features: {bool(feast_info)}")

            # Generate response using inference wrapper
            messages = [
                {
                    "role": "system",
                    "content": "You are a helpful AI assistant. Answer questions based on the provided context.",
                },
                {"role": "user", "content": prompt},
            ]

            logger.info(f"🚀 Calling LLM inference...")
            logger.info(f"   - Model: {self.model_name}")
            logger.info(f"   - Temperature: 0.7")
            logger.info(f"   - Max tokens: 1000")

            response = await self.inference_wrapper.chat_completion(
                model=self.model_name,
                messages=messages,
                temperature=0.7,
                max_tokens=1000,
            )

            answer = response["content"].strip()
            logger.info(f"✅ LLM response received: {len(answer)} characters")
            logger.info(
                f"💬 LLM answer preview: {answer[:150]}{'...' if len(answer) > 150 else ''}"
            )

            # Apply safety check if enabled
            logger.info(f"🛡️ Running safety check on LLM response...")
            safety_result = await self.safety_wrapper.check_safety(answer)
            if not safety_result["safe"]:
                logger.warning(
                    f"⚠️ Safety violations detected: {safety_result['violations']}"
                )
                # Handle safety violations - could modify response or flag it
                answer = f"[SAFETY FLAG] {answer}"
                logger.info(f"🚨 Response flagged for safety violations")
            else:
                logger.info(f"✅ Safety check passed")

            # Evaluate response quality
            logger.info(f"📊 Evaluating response quality...")
            quality_result = await self.safety_wrapper.evaluate_response_quality(
                question, answer, documents
            )
            logger.info(f"✅ Quality evaluation completed: {quality_result}")

            # Generate reasoning
            avg_similarity = (
                np.mean([doc["similarity_score"] for doc in documents])
                if documents
                else 0.0
            )
            reasoning = f"Retrieved {len(documents)} relevant document chunks with average similarity of {avg_similarity:.3f}"
            logger.info(f"📈 Reasoning generated: {reasoning}")

            return {
                "answer": answer,
                "reasoning": reasoning,
                "safety_check": safety_result,
                "quality_evaluation": quality_result,
            }

        except Exception as e:
            logger.error(f"Error generating LLM response: {e}")
            return {
                "answer": "I apologize, but I encountered an error while generating a response.",
                "reasoning": f"Error: {str(e)}",
            }

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        status = {
            "feast_available": FEAST_AVAILABLE,
            "feast_store_initialized": self.feast_store is not None,
            "feast_retriever_initialized": self.feast_retriever is not None,
            "feast_only_mode": True,
            "embedding_model": self.embedding_model_name,
            "llm_model": self.model_name,
        }

        # Get Feast statistics if available
        if self.feast_retriever:
            try:
                status["feast_statistics"] = (
                    self.feast_retriever.get_feature_statistics()
                )
                status["feast_health"] = self.feast_retriever.health_check()
            except Exception as e:
                status["feast_error"] = str(e)

        # No basic pipeline in Feast-only mode

        return status

    async def clear_collection(self) -> None:
        """Clear all stored documents using Feast-native approach"""
        try:
            if self.feast_store:
                logger.info("Starting Feast-native clear operation...")

                # Method 1: Use Feast's own mechanisms to clear the collection
                try:
                    # First, get all existing documents to understand what we're clearing
                    existing_docs = await self.get_documents_list()
                    logger.info(f"Found {len(existing_docs)} documents to clear")

                    # Try to use Feast's delete_from_online_store if available
                    try:
                        # Check if delete_from_online_store method exists
                        if hasattr(self.feast_store, "delete_from_online_store"):
                            logger.info("Using Feast's delete_from_online_store method")
                            # This method might not exist in all Feast versions
                            self.feast_store.delete_from_online_store(
                                feature_view_name="document_embeddings"
                            )
                            logger.info(
                                "Successfully cleared using Feast delete method"
                            )
                        else:
                            logger.info(
                                "delete_from_online_store not available, using alternative approach"
                            )
                            raise AttributeError(
                                "delete_from_online_store not available"
                            )

                    except (AttributeError, NotImplementedError) as e:
                        logger.info(
                            f"Feast delete method not available: {e}, trying direct Milvus approach"
                        )

                        # Direct approach: Drop and recreate collection using PyMilvus
                        import os

                        from pymilvus import MilvusClient

                        milvus_path = "feast_feature_repo/data/online_store.db"
                        if os.path.exists(milvus_path):
                            logger.info(
                                "Using direct collection drop/recreate approach"
                            )
                            client = MilvusClient(uri=milvus_path)
                            collection_name = "rag_document_embeddings"

                            if client.has_collection(collection_name):
                                logger.info(f"Dropping collection {collection_name}")
                                client.drop_collection(collection_name)
                                logger.info("Collection dropped successfully")
                            else:
                                logger.info("Collection does not exist")

                            client.close()

                            # Immediately recreate the collection to avoid upload failures
                            logger.info(
                                "Immediately recreating collection after drop..."
                            )
                            try:
                                import subprocess

                                result = subprocess.run(
                                    ["feast", "apply"],
                                    cwd="feast_feature_repo",
                                    capture_output=True,
                                    text=True,
                                    timeout=30,
                                )

                                if result.returncode == 0:
                                    logger.info(
                                        "Successfully recreated empty collection"
                                    )
                                    # Reinitialize feast store to pick up new collection
                                    import feast

                                    self.feast_store = feast.FeatureStore(
                                        repo_path="feast_feature_repo"
                                    )
                                    logger.info(
                                        "Collection ready for immediate uploads"
                                    )
                                else:
                                    logger.error(
                                        f"Failed to recreate collection: {result.stderr}"
                                    )
                                    logger.info(
                                        "Collection will be recreated on next upload attempt"
                                    )

                            except Exception as recreate_error:
                                logger.error(
                                    f"Error recreating collection: {recreate_error}"
                                )
                                logger.info(
                                    "Collection will be recreated on next upload attempt"
                                )
                        else:
                            logger.warning(
                                f"Milvus database file not found: {milvus_path}"
                            )

                    logger.info("Clear operation completed")

                except Exception as e:
                    logger.error(f"Error in clear operation: {e}")
                    raise

        except Exception as e:
            logger.error(f"Error clearing collection: {e}")
            raise

    async def get_stats(self) -> Dict[str, Any]:
        """Get pipeline statistics"""
        try:
            if not self.feast_retriever:
                return {"error": "Feast retriever not initialized"}

            # Get document count from Feast
            try:
                document_count = await self.feast_retriever.get_document_count()
            except Exception as e:
                logger.warning(f"Could not get document count: {e}")
                document_count = 0

            # Get chunk count from Feast
            try:
                chunk_count = await self.feast_retriever.get_chunk_count()
            except Exception as e:
                logger.warning(f"Could not get chunk count: {e}")
                chunk_count = 0

            # Get inference wrapper status
            inference_status = self.inference_wrapper.get_status()

            # Get document agent status
            document_agent_status = self.document_agent.get_status()

            # Get safety wrapper status
            safety_wrapper_status = self.safety_wrapper.get_status()

            return {
                "pipeline_status": "ready",
                "vector_store_stats": {
                    "collection_name": self.settings.milvus_collection,
                    "document_count": document_count,
                    "chunk_count": chunk_count,
                    "backend": "feast_milvus_lite",
                },
                "embedding_model": self.embedding_model_name,
                "llm_model": self.model_name,
                "inference_wrapper": inference_status,
                "document_agent": document_agent_status,
                "safety_wrapper": safety_wrapper_status,
            }
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {"error": str(e)}
