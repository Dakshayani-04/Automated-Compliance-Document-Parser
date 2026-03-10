"""Text chunking and embeddings generation module."""
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from typing import List, Dict
import logging
import tiktoken

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TextChunker:
    """Split text into chunks for processing."""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize text chunker.
        
        Args:
            chunk_size: Maximum size of each chunk
            chunk_overlap: Number of characters to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
    
    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into chunks.
        
        Args:
            text: Input text to chunk
        
        Returns:
            List of text chunks
        """
        if not text:
            return []
        
        chunks = self.splitter.split_text(text)
        logger.info(f"Split text into {len(chunks)} chunks")
        return chunks
    
    def chunk_documents(self, documents: List[Dict[str, str]]) -> List[Dict[str, any]]:
        """
        Chunk multiple documents with metadata.
        
        Args:
            documents: List of documents with 'text' and 'metadata' keys
        
        Returns:
            List of chunks with preserved metadata
        """
        all_chunks = []
        
        for doc in documents:
            text = doc.get("text", "")
            metadata = doc.get("metadata", {})
            
            chunks = self.chunk_text(text)
            
            for idx, chunk in enumerate(chunks):
                all_chunks.append({
                    "text": chunk,
                    "metadata": {
                        **metadata,
                        "chunk_index": idx,
                        "total_chunks": len(chunks)
                    }
                })
        
        return all_chunks


class EmbeddingGenerator:
    """Generate embeddings for text chunks."""
    
    def __init__(self, api_key: str, model: str = "text-embedding-ada-002"):
        """
        Initialize embedding generator.
        
        Args:
            api_key: OpenAI API key
            model: Embedding model to use
        """
        self.model = model
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=api_key,
            model=model
        )
        
        # Initialize tokenizer for counting tokens
        try:
            self.tokenizer = tiktoken.encoding_for_model(model)
        except KeyError:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
    
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.
        
        Args:
            text: Input text
        
        Returns:
            Number of tokens
        """
        return len(self.tokenizer.encode(text))
    
    def estimate_cost(self, texts: List[str]) -> Dict[str, any]:
        """
        Estimate cost of embedding generation.
        
        Args:
            texts: List of texts to embed
        
        Returns:
            Dictionary with token count and estimated cost
        """
        total_tokens = sum(self.count_tokens(text) for text in texts)
        
        # OpenAI embedding pricing: $0.0001 per 1K tokens (as of 2024)
        estimated_cost = (total_tokens / 1000) * 0.0001
        
        return {
            "total_tokens": total_tokens,
            "estimated_cost_usd": round(estimated_cost, 4),
            "num_texts": len(texts)
        }
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: List of texts to embed
        
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        logger.info(f"Generating embeddings for {len(texts)} texts...")
        cost_info = self.estimate_cost(texts)
        logger.info(f"Estimated cost: ${cost_info['estimated_cost_usd']} ({cost_info['total_tokens']} tokens)")
        
        try:
            embeddings = self.embeddings.embed_documents(texts)
            logger.info(f"Successfully generated {len(embeddings)} embeddings")
            return embeddings
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise
    
    def generate_query_embedding(self, query: str) -> List[float]:
        """
        Generate embedding for a single query.
        
        Args:
            query: Query text
        
        Returns:
            Embedding vector
        """
        try:
            return self.embeddings.embed_query(query)
        except Exception as e:
            logger.error(f"Error generating query embedding: {e}")
            raise


def process_text_for_rag(
    text: str,
    api_key: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> Dict[str, any]:
    """
    Process text for RAG: chunk and generate embeddings.
    
    Args:
        text: Input text
        api_key: OpenAI API key
        chunk_size: Size of chunks
        chunk_overlap: Overlap between chunks
    
    Returns:
        Dictionary with chunks and embeddings
    """
    # Chunk text
    chunker = TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks = chunker.chunk_text(text)
    
    # Generate embeddings
    embedding_gen = EmbeddingGenerator(api_key=api_key)
    embeddings = embedding_gen.generate_embeddings(chunks)
    
    return {
        "chunks": chunks,
        "embeddings": embeddings,
        "num_chunks": len(chunks),
        "embedding_dim": len(embeddings[0]) if embeddings else 0
    }
