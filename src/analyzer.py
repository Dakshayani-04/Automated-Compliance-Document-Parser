"""Main orchestrator for compliance document analysis."""
from typing import Dict, List
from pathlib import Path
import logging

from src.pdf_extractor import PDFExtractor
from src.text_processor import TextChunker, EmbeddingGenerator
from src.vector_store import VectorDatabase
from src.compliance_checker import ComplianceChecker
from src.rag_system import ComplianceRAG

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ComplianceAnalyzer:
    """Main orchestrator for compliance document analysis."""
    
    def __init__(
        self,
        api_key: str,
        vector_db_path: str,
        compliance_rules_path: str = "./compliance_rules/standards.json",
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):
        """
        Initialize compliance analyzer.
        
        Args:
            api_key: OpenAI API key
            vector_db_path: Path for vector database
            compliance_rules_path: Path to compliance rules
            chunk_size: Text chunk size
            chunk_overlap: Chunk overlap
        """
        self.api_key = api_key
        self.vector_db_path = vector_db_path
        
        # Initialize components
        self.chunker = TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        self.embedding_gen = EmbeddingGenerator(api_key=api_key)
        self.compliance_checker = ComplianceChecker(rules_path=compliance_rules_path)
        self.rag = ComplianceRAG(api_key=api_key)
        
        # Vector database will be created per document
        self.vector_db = None
    
    def analyze_document(
        self,
        pdf_path: str,
        standard: str,
        document_name: str = None
    ) -> Dict[str, any]:
        """
        Analyze a document for compliance with a standard.
        
        Args:
            pdf_path: Path to PDF document
            standard: Compliance standard to check against
            document_name: Optional name for the document
        
        Returns:
            Comprehensive analysis results
        """
        if document_name is None:
            document_name = Path(pdf_path).stem
        
        logger.info(f"Starting compliance analysis for {document_name} against {standard}")
        
        # Step 1: Extract text from PDF
        logger.info("Step 1: Extracting text from PDF...")
        try:
            extractor = PDFExtractor(pdf_path)
            extraction_result = extractor.extract(method="auto")
            full_text = extraction_result["full_text"]
            logger.info(f"Extracted {len(full_text)} characters from PDF")
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            return {
                "error": f"Failed to extract PDF: {str(e)}",
                "status": "failed"
            }
        
        # Step 2: Chunk text
        logger.info("Step 2: Chunking text...")
        chunks = self.chunker.chunk_text(full_text)
        logger.info(f"Created {len(chunks)} chunks")
        
        # Step 3: Generate embeddings
        logger.info("Step 3: Generating embeddings...")
        try:
            embeddings = self.embedding_gen.generate_embeddings(chunks)
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return {
                "error": f"Failed to generate embeddings: {str(e)}",
                "status": "failed"
            }
        
        # Step 4: Create vector database
        logger.info("Step 4: Creating vector database...")
        self.vector_db = VectorDatabase(
            dimension=len(embeddings[0]) if embeddings else 1536,
            index_path=None  # In-memory for single document analysis
        )
        self.vector_db.add_documents(
            texts=chunks,
            embeddings=embeddings,
            metadata=[{"chunk_index": i, "document": document_name} for i in range(len(chunks))]
        )
        
        # Step 5: Get compliance requirements
        logger.info(f"Step 5: Loading {standard} requirements...")
        requirements = self.compliance_checker.get_all_requirements(standard)
        
        if not requirements:
            return {
                "error": f"Unknown standard: {standard}",
                "status": "failed",
                "available_standards": self.compliance_checker.get_available_standards()
            }
        
        logger.info(f"Checking {len(requirements)} requirements")
        
        # Step 6: Analyze each requirement
        logger.info("Step 6: Analyzing requirements with RAG...")
        analysis_results = []
        
        for idx, req in enumerate(requirements, 1):
            logger.info(f"Analyzing requirement {idx}/{len(requirements)}: {req['id']}")
            
            # Search for relevant chunks
            query = f"{req['title']} {req['description']} {' '.join(req['keywords'])}"
            query_embedding = self.embedding_gen.generate_query_embedding(query)
            search_results = self.vector_db.search(query_embedding, top_k=5)
            
            # Get text chunks from search results
            context_chunks = [result["text"] for result in search_results]
            
            # Analyze with RAG
            analysis = self.rag.analyze_requirement(
                requirement=req,
                context_chunks=context_chunks,
                document_name=document_name
            )
            
            # Add search results to analysis
            analysis["evidence"] = search_results[:3]  # Top 3 evidence pieces
            
            analysis_results.append(analysis)
        
        # Step 7: Generate summary
        logger.info("Step 7: Generating compliance summary...")
        summary = self._generate_summary(standard, analysis_results, document_name)
        
        # Step 8: Generate executive summary
        logger.info("Step 8: Generating executive summary...")
        executive_summary = self.rag.generate_executive_summary(
            standard_name=standard,
            compliance_results=analysis_results,
            document_name=document_name
        )
        
        logger.info("Analysis complete!")
        
        return {
            "status": "success",
            "document_name": document_name,
            "standard": standard,
            "summary": summary,
            "executive_summary": executive_summary,
            "detailed_results": analysis_results,
            "metadata": {
                "total_pages": extraction_result.get("metadata", {}).get("pages", 0),
                "total_chunks": len(chunks),
                "total_requirements": len(requirements)
            }
        }
    
    def _generate_summary(
        self,
        standard: str,
        results: List[Dict],
        document_name: str
    ) -> Dict[str, any]:
        """Generate summary statistics."""
        total = len(results)
        fully_compliant = sum(1 for r in results if r.get("is_compliant") == "fully_compliant")
        partially_compliant = sum(1 for r in results if r.get("is_compliant") == "partially_compliant")
        non_compliant = sum(1 for r in results if r.get("is_compliant") == "non_compliant")
        unknown = sum(1 for r in results if r.get("is_compliant") not in ["fully_compliant", "partially_compliant", "non_compliant"])
        
        compliance_score = (
            (fully_compliant * 1.0 + partially_compliant * 0.5) / total * 100
        ) if total > 0 else 0
        
        # Identify gaps
        gaps = [
            {
                "requirement_id": r["requirement_id"],
                "requirement_title": r["requirement_title"],
                "status": r["is_compliant"],
                "confidence": r.get("confidence", "unknown"),
                "explanation": r.get("explanation", "")[:200] + "..."
            }
            for r in results
            if r.get("is_compliant") in ["non_compliant", "partially_compliant"]
        ]
        
        return {
            "document": document_name,
            "standard": standard,
            "overall_compliance_score": round(compliance_score, 2),
            "total_requirements": total,
            "breakdown": {
                "fully_compliant": fully_compliant,
                "partially_compliant": partially_compliant,
                "non_compliant": non_compliant,
                "unknown": unknown
            },
            "compliance_gaps": gaps
        }
    
    def get_available_standards(self) -> List[str]:
        """Get list of available compliance standards."""
        return self.compliance_checker.get_available_standards()
