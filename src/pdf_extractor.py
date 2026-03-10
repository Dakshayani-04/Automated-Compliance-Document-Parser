"""PDF text extraction module using PyMuPDF and pdfplumber."""
import fitz  # PyMuPDF
import pdfplumber
from typing import Dict, List, Optional
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFExtractor:
    """Extract text and metadata from PDF documents."""
    
    def __init__(self, pdf_path: str):
        """
        Initialize PDF extractor.
        
        Args:
            pdf_path: Path to the PDF file
        """
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    def extract_with_pymupdf(self) -> Dict[str, any]:
        """
        Extract text using PyMuPDF (faster, better for simple PDFs).
        
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            doc = fitz.open(self.pdf_path)
            
            metadata = {
                "title": doc.metadata.get("title", ""),
                "author": doc.metadata.get("author", ""),
                "subject": doc.metadata.get("subject", ""),
                "pages": doc.page_count,
            }
            
            full_text = ""
            page_texts = []
            
            for page_num in range(doc.page_count):
                page = doc[page_num]
                text = page.get_text()
                page_texts.append({
                    "page_number": page_num + 1,
                    "text": text
                })
                full_text += f"\n\n--- Page {page_num + 1} ---\n\n{text}"
            
            doc.close()
            
            return {
                "metadata": metadata,
                "full_text": full_text.strip(),
                "pages": page_texts,
                "extraction_method": "pymupdf"
            }
            
        except Exception as e:
            logger.error(f"Error extracting PDF with PyMuPDF: {e}")
            raise
    
    def extract_with_pdfplumber(self) -> Dict[str, any]:
        """
        Extract text using pdfplumber (better for tables and complex layouts).
        
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            full_text = ""
            page_texts = []
            tables = []
            
            with pdfplumber.open(self.pdf_path) as pdf:
                metadata = {
                    "pages": len(pdf.pages),
                    "metadata": pdf.metadata
                }
                
                for page_num, page in enumerate(pdf.pages):
                    # Extract text
                    text = page.extract_text() or ""
                    page_texts.append({
                        "page_number": page_num + 1,
                        "text": text
                    })
                    full_text += f"\n\n--- Page {page_num + 1} ---\n\n{text}"
                    
                    # Extract tables
                    page_tables = page.extract_tables()
                    if page_tables:
                        for table_idx, table in enumerate(page_tables):
                            tables.append({
                                "page": page_num + 1,
                                "table_index": table_idx,
                                "data": table
                            })
            
            return {
                "metadata": metadata,
                "full_text": full_text.strip(),
                "pages": page_texts,
                "tables": tables,
                "extraction_method": "pdfplumber"
            }
            
        except Exception as e:
            logger.error(f"Error extracting PDF with pdfplumber: {e}")
            raise
    
    def extract(self, method: str = "auto") -> Dict[str, any]:
        """
        Extract text from PDF using specified method.
        
        Args:
            method: Extraction method ("pymupdf", "pdfplumber", or "auto")
        
        Returns:
            Dictionary with extracted text and metadata
        """
        if method == "pymupdf":
            return self.extract_with_pymupdf()
        elif method == "pdfplumber":
            return self.extract_with_pdfplumber()
        else:  # auto
            # Try PyMuPDF first (faster)
            try:
                result = self.extract_with_pymupdf()
                # If text is too sparse, try pdfplumber
                if len(result["full_text"]) < 100:
                    logger.info("PyMuPDF extracted minimal text, trying pdfplumber...")
                    return self.extract_with_pdfplumber()
                return result
            except Exception as e:
                logger.warning(f"PyMuPDF failed, falling back to pdfplumber: {e}")
                return self.extract_with_pdfplumber()


def extract_text_from_pdf(pdf_path: str, method: str = "auto") -> str:
    """
    Convenience function to extract text from PDF.
    
    Args:
        pdf_path: Path to the PDF file
        method: Extraction method ("pymupdf", "pdfplumber", or "auto")
    
    Returns:
        Extracted text as string
    """
    extractor = PDFExtractor(pdf_path)
    result = extractor.extract(method)
    return result["full_text"]
