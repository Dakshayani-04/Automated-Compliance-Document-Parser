"""RAG (Retrieval Augmented Generation) system for compliance analysis."""
from typing import List, Dict, Optional
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import HumanMessage, SystemMessage
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ComplianceRAG:
    """RAG system for compliance document analysis."""
    
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4-turbo-preview",
        temperature: float = 0.1
    ):
        """
        Initialize RAG system.
        
        Args:
            api_key: OpenAI API key
            model: LLM model to use
            temperature: Temperature for generation
        """
        self.llm = ChatOpenAI(
            openai_api_key=api_key,
            model=model,
            temperature=temperature
        )
        self.model = model
    
    def analyze_requirement(
        self,
        requirement: Dict[str, str],
        context_chunks: List[str],
        document_name: str = "document"
    ) -> Dict[str, any]:
        """
        Analyze if a requirement is met based on context.
        
        Args:
            requirement: Requirement dictionary with id, title, description
            context_chunks: Relevant document chunks
            document_name: Name of the document being analyzed
        
        Returns:
            Analysis result
        """
        if not context_chunks:
            return {
                "requirement_id": requirement.get("id"),
                "requirement_title": requirement.get("title"),
                "is_compliant": False,
                "confidence": "low",
                "explanation": "No relevant content found in the document.",
                "recommendations": [
                    f"Add documentation addressing: {requirement.get('description')}"
                ]
            }
        
        # Prepare context
        context = "\n\n".join([f"[Excerpt {i+1}]:\n{chunk}" for i, chunk in enumerate(context_chunks[:5])])
        
        # Create prompt
        system_message = """You are an expert compliance auditor specializing in information security standards.
Your task is to analyze whether a document meets specific compliance requirements.

Provide a thorough analysis including:
1. Whether the requirement is met (Yes/No/Partial)
2. Your confidence level (High/Medium/Low)
3. Detailed explanation citing specific evidence
4. Specific recommendations if gaps exist"""

        user_message = f"""Analyze the following document excerpts against this compliance requirement:

**Requirement ID**: {requirement.get('id')}
**Requirement Title**: {requirement.get('title')}
**Requirement Description**: {requirement.get('description')}
**Keywords to look for**: {', '.join(requirement.get('keywords', []))}

**Document Excerpts**:
{context}

Based on these excerpts, assess whether the document adequately addresses this requirement.
Provide your analysis in the following format:

COMPLIANCE STATUS: [Fully Compliant / Partially Compliant / Non-Compliant]
CONFIDENCE: [High / Medium / Low]
EXPLANATION: [Detailed explanation with specific citations]
RECOMMENDATIONS: [Specific actionable recommendations, or "None" if fully compliant]
"""
        
        try:
            response = self.llm.invoke([
                SystemMessage(content=system_message),
                HumanMessage(content=user_message)
            ])
            
            analysis_text = response.content
            
            # Parse response
            lines = analysis_text.split('\n')
            parsed = {
                "requirement_id": requirement.get("id"),
                "requirement_title": requirement.get("title"),
                "is_compliant": "non-compliant",
                "confidence": "medium",
                "explanation": "",
                "recommendations": [],
                "raw_analysis": analysis_text
            }
            
            for line in lines:
                line = line.strip()
                if line.startswith("COMPLIANCE STATUS:"):
                    status = line.split(":", 1)[1].strip().lower()
                    if "fully" in status:
                        parsed["is_compliant"] = "fully_compliant"
                    elif "partial" in status:
                        parsed["is_compliant"] = "partially_compliant"
                    else:
                        parsed["is_compliant"] = "non_compliant"
                
                elif line.startswith("CONFIDENCE:"):
                    parsed["confidence"] = line.split(":", 1)[1].strip().lower()
                
                elif line.startswith("EXPLANATION:"):
                    parsed["explanation"] = line.split(":", 1)[1].strip()
                
                elif line.startswith("RECOMMENDATIONS:"):
                    rec_text = line.split(":", 1)[1].strip()
                    if rec_text.lower() != "none":
                        parsed["recommendations"] = [rec_text]
            
            # Capture multi-line explanation and recommendations
            capture_mode = None
            for i, line in enumerate(lines):
                line = line.strip()
                if line.startswith("EXPLANATION:"):
                    capture_mode = "explanation"
                    continue
                elif line.startswith("RECOMMENDATIONS:"):
                    capture_mode = "recommendations"
                    continue
                elif any(line.startswith(key) for key in ["COMPLIANCE STATUS:", "CONFIDENCE:", "EXPLANATION:", "RECOMMENDATIONS:"]):
                    capture_mode = None
                
                if capture_mode == "explanation" and line:
                    if parsed["explanation"]:
                        parsed["explanation"] += " " + line
                    else:
                        parsed["explanation"] = line
                
                elif capture_mode == "recommendations" and line and line.lower() != "none":
                    if line.startswith("-") or line.startswith("•"):
                        parsed["recommendations"].append(line[1:].strip())
                    elif line:
                        if parsed["recommendations"]:
                            parsed["recommendations"][-1] += " " + line
                        else:
                            parsed["recommendations"].append(line)
            
            return parsed
            
        except Exception as e:
            logger.error(f"Error analyzing requirement: {e}")
            return {
                "requirement_id": requirement.get("id"),
                "requirement_title": requirement.get("title"),
                "is_compliant": "unknown",
                "confidence": "low",
                "explanation": f"Error during analysis: {str(e)}",
                "recommendations": ["Manual review required due to analysis error"],
                "error": str(e)
            }
    
    def generate_executive_summary(
        self,
        standard_name: str,
        compliance_results: List[Dict],
        document_name: str = "document"
    ) -> str:
        """
        Generate an executive summary of compliance analysis.
        
        Args:
            standard_name: Name of the compliance standard
            compliance_results: List of compliance check results
            document_name: Name of the document
        
        Returns:
            Executive summary text
        """
        # Prepare statistics
        total = len(compliance_results)
        compliant = sum(1 for r in compliance_results if r.get("is_compliant") == "fully_compliant")
        partial = sum(1 for r in compliance_results if r.get("is_compliant") == "partially_compliant")
        non_compliant = sum(1 for r in compliance_results if r.get("is_compliant") == "non_compliant")
        
        compliance_rate = (compliant / total * 100) if total > 0 else 0
        
        # Get critical gaps
        critical_gaps = [
            r for r in compliance_results
            if r.get("is_compliant") == "non_compliant"
        ][:5]
        
        system_message = """You are an expert compliance consultant writing executive summaries.
Your summaries are concise, professional, and actionable."""

        user_message = f"""Generate an executive summary for a compliance analysis report.

**Document**: {document_name}
**Standard**: {standard_name}
**Total Requirements Checked**: {total}
**Fully Compliant**: {compliant} ({compliance_rate:.1f}%)
**Partially Compliant**: {partial}
**Non-Compliant**: {non_compliant}

**Critical Gaps**:
{chr(10).join([f"- {gap.get('requirement_title', 'Unknown')}: {gap.get('explanation', 'No explanation')[:200]}" for gap in critical_gaps])}

Write a professional 3-4 paragraph executive summary that:
1. Provides overall assessment
2. Highlights strengths
3. Identifies critical gaps and risks
4. Recommends next steps
"""
        
        try:
            response = self.llm.invoke([
                SystemMessage(content=system_message),
                HumanMessage(content=user_message)
            ])
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error generating executive summary: {e}")
            return f"Error generating executive summary: {str(e)}"
    
    def suggest_improvements(
        self,
        non_compliant_items: List[Dict]
    ) -> List[Dict[str, str]]:
        """
        Generate improvement suggestions for non-compliant items.
        
        Args:
            non_compliant_items: List of non-compliant requirement analyses
        
        Returns:
            List of improvement suggestions
        """
        if not non_compliant_items:
            return []
        
        suggestions = []
        
        for item in non_compliant_items[:10]:  # Limit to top 10
            system_message = """You are a compliance consultant providing actionable recommendations."""
            
            user_message = f"""Provide 2-3 specific, actionable recommendations to address this compliance gap:

**Requirement**: {item.get('requirement_title')}
**Current Status**: {item.get('explanation', 'Not addressed')}

Format your response as a bulleted list of concrete actions."""
            
            try:
                response = self.llm.invoke([
                    SystemMessage(content=system_message),
                    HumanMessage(content=user_message)
                ])
                
                suggestions.append({
                    "requirement_id": item.get("requirement_id"),
                    "requirement_title": item.get("requirement_title"),
                    "suggestions": response.content
                })
                
            except Exception as e:
                logger.error(f"Error generating suggestions: {e}")
                suggestions.append({
                    "requirement_id": item.get("requirement_id"),
                    "requirement_title": item.get("requirement_title"),
                    "suggestions": "Unable to generate suggestions due to error",
                    "error": str(e)
                })
        
        return suggestions
