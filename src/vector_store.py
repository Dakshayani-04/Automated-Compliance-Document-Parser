"""Vector database operations using FAISS."""
import faiss
import numpy as np
import pickle
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VectorDatabase:
    """FAISS-based vector database for document embeddings."""
    
    def __init__(self, dimension: int = 1536, index_path: Optional[str] = None):
        """
        Initialize vector database.
        
        Args:
            dimension: Dimension of embedding vectors (1536 for OpenAI ada-002)
            index_path: Path to save/load the index
        """
        self.dimension = dimension
        self.index_path = Path(index_path) if index_path else None
        self.index = None
        self.metadata = []
        self.texts = []
        
        if self.index_path and self.index_path.exists():
            self.load()
        else:
            self._create_index()
    
    def _create_index(self):
        """Create a new FAISS index."""
        # Using IndexFlatL2 for exact L2 distance search
        # For larger datasets, consider IndexIVFFlat or IndexHNSWFlat
        self.index = faiss.IndexFlatL2(self.dimension)
        logger.info(f"Created new FAISS index with dimension {self.dimension}")
    
    def add_documents(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadata: Optional[List[Dict]] = None
    ):
        """
        Add documents to the vector database.
        
        Args:
            texts: List of text chunks
            embeddings: List of embedding vectors
            metadata: Optional metadata for each document
        """
        if len(texts) != len(embeddings):
            raise ValueError("Number of texts and embeddings must match")
        
        # Convert embeddings to numpy array
        embeddings_array = np.array(embeddings, dtype=np.float32)
        
        # Add to FAISS index
        self.index.add(embeddings_array)
        
        # Store texts and metadata
        self.texts.extend(texts)
        
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{} for _ in texts])
        
        logger.info(f"Added {len(texts)} documents to index. Total: {self.index.ntotal}")
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, any]]:
        """
        Search for similar documents.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            score_threshold: Optional similarity score threshold
        
        Returns:
            List of results with text, metadata, and similarity scores
        """
        if self.index.ntotal == 0:
            logger.warning("Index is empty")
            return []
        
        # Convert query to numpy array
        query_array = np.array([query_embedding], dtype=np.float32)
        
        # Search
        distances, indices = self.index.search(query_array, min(top_k, self.index.ntotal))
        
        # Prepare results
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx == -1:  # FAISS returns -1 for invalid results
                continue
            
            # Convert L2 distance to similarity score (0-1 range)
            # Lower distance = higher similarity
            similarity_score = 1 / (1 + dist)
            
            if score_threshold and similarity_score < score_threshold:
                continue
            
            results.append({
                "text": self.texts[idx],
                "metadata": self.metadata[idx],
                "similarity_score": float(similarity_score),
                "distance": float(dist)
            })
        
        logger.info(f"Found {len(results)} results for query")
        return results
    
    def save(self, path: Optional[str] = None):
        """
        Save the index and metadata to disk.
        
        Args:
            path: Directory path to save files
        """
        save_path = Path(path) if path else self.index_path
        
        if not save_path:
            raise ValueError("No save path specified")
        
        save_path.mkdir(parents=True, exist_ok=True)
        
        # Save FAISS index
        index_file = save_path / "faiss_index.bin"
        faiss.write_index(self.index, str(index_file))
        
        # Save texts and metadata
        data_file = save_path / "data.pkl"
        with open(data_file, 'wb') as f:
            pickle.dump({
                "texts": self.texts,
                "metadata": self.metadata,
                "dimension": self.dimension
            }, f)
        
        logger.info(f"Saved index to {save_path}")
    
    def load(self, path: Optional[str] = None):
        """
        Load the index and metadata from disk.
        
        Args:
            path: Directory path to load files from
        """
        load_path = Path(path) if path else self.index_path
        
        if not load_path or not load_path.exists():
            raise FileNotFoundError(f"Index path not found: {load_path}")
        
        # Load FAISS index
        index_file = load_path / "faiss_index.bin"
        if not index_file.exists():
            raise FileNotFoundError(f"Index file not found: {index_file}")
        
        self.index = faiss.read_index(str(index_file))
        
        # Load texts and metadata
        data_file = load_path / "data.pkl"
        if not data_file.exists():
            raise FileNotFoundError(f"Data file not found: {data_file}")
        
        with open(data_file, 'rb') as f:
            data = pickle.load(f)
            self.texts = data["texts"]
            self.metadata = data["metadata"]
            self.dimension = data["dimension"]
        
        logger.info(f"Loaded index from {load_path} with {self.index.ntotal} documents")
    
    def clear(self):
        """Clear all data from the index."""
        self._create_index()
        self.texts = []
        self.metadata = []
        logger.info("Cleared all data from index")
    
    def get_stats(self) -> Dict[str, any]:
        """Get statistics about the vector database."""
        return {
            "total_documents": self.index.ntotal if self.index else 0,
            "dimension": self.dimension,
            "index_type": type(self.index).__name__ if self.index else None,
            "has_texts": len(self.texts),
            "has_metadata": len(self.metadata)
        }


class DocumentStore:
    """High-level document store combining embeddings and vector search."""
    
    def __init__(self, api_key: str, index_path: str, dimension: int = 1536):
        """
        Initialize document store.
        
        Args:
            api_key: OpenAI API key
            index_path: Path to vector database
            dimension: Embedding dimension
        """
        self.api_key = api_key
        self.vector_db = VectorDatabase(dimension=dimension, index_path=index_path)
        
        # Import here to avoid circular dependency
        from src.text_processor import EmbeddingGenerator
        self.embedding_generator = EmbeddingGenerator(api_key=api_key)
    
    def add_document(self, text: str, metadata: Optional[Dict] = None):
        """
        Add a document to the store.
        
        Args:
            text: Document text
            metadata: Optional metadata
        """
        # Generate embedding
        embedding = self.embedding_generator.generate_query_embedding(text)
        
        # Add to vector database
        self.vector_db.add_documents(
            texts=[text],
            embeddings=[embedding],
            metadata=[metadata] if metadata else None
        )
    
    def add_documents_batch(
        self,
        texts: List[str],
        metadata: Optional[List[Dict]] = None
    ):
        """
        Add multiple documents to the store.
        
        Args:
            texts: List of document texts
            metadata: Optional list of metadata dicts
        """
        # Generate embeddings
        embeddings = self.embedding_generator.generate_embeddings(texts)
        
        # Add to vector database
        self.vector_db.add_documents(
            texts=texts,
            embeddings=embeddings,
            metadata=metadata
        )
    
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, any]]:
        """
        Search for similar documents.
        
        Args:
            query: Search query
            top_k: Number of results
        
        Returns:
            List of search results
        """
        # Generate query embedding
        query_embedding = self.embedding_generator.generate_query_embedding(query)
        
        # Search vector database
        return self.vector_db.search(query_embedding, top_k=top_k)
    
    def save(self):
        """Save the document store."""
        self.vector_db.save()
    
    def get_stats(self) -> Dict[str, any]:
        """Get document store statistics."""
        return self.vector_db.get_stats()
