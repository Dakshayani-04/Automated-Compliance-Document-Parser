"""Compliance checker module for analyzing documents against standards."""
from typing import Dict, List, Optional
import json
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ComplianceChecker:
    """Check documents against compliance standards."""
    
    def __init__(self, rules_path: str = "./compliance_rules/standards.json"):
        """
        Initialize compliance checker.
        
        Args:
            rules_path: Path to compliance rules JSON file
        """
        self.rules_path = Path(rules_path)
        self.standards = self._load_standards()
    
    def _load_standards(self) -> Dict:
        """Load compliance standards from JSON file."""
        if not self.rules_path.exists():
            logger.warning(f"Compliance rules file not found: {self.rules_path}")
            return {}
        
        with open(self.rules_path, 'r') as f:
            standards = json.load(f)
        
        logger.info(f"Loaded {len(standards)} compliance standards")
        return standards
    
    def get_available_standards(self) -> List[str]:
        """Get list of available compliance standards."""
        return list(self.standards.keys())
    
    def get_standard_info(self, standard_name: str) -> Optional[Dict]:
        """
        Get information about a specific standard.
        
        Args:
            standard_name: Name of the standard (e.g., "ISO-27001")
        
        Returns:
            Dictionary with standard information
        """
        return self.standards.get(standard_name)
    
    def get_all_requirements(self, standard_name: str) -> List[Dict]:
        """
        Get all requirements for a standard.
        
        Args:
            standard_name: Name of the standard
        
        Returns:
            List of all requirements
        """
        standard = self.standards.get(standard_name)
        if not standard:
            return []
        
        all_requirements = []
        for category_name, category_data in standard.get("categories", {}).items():
            for req in category_data.get("requirements", []):
                all_requirements.append({
                    **req,
                    "category": category_name,
                    "category_name": category_data["name"],
                    "standard": standard_name
                })
        
        return all_requirements
    
    def create_compliance_queries(self, standard_name: str) -> List[Dict[str, str]]:
        """
        Create search queries for each compliance requirement.
        
        Args:
            standard_name: Name of the standard
        
        Returns:
            List of queries with requirement info
        """
        requirements = self.get_all_requirements(standard_name)
        queries = []
        
        for req in requirements:
            # Create a query combining title, description, and keywords
            query = f"{req['title']}. {req['description']}. Keywords: {', '.join(req['keywords'])}"
            
            queries.append({
                "query": query,
                "requirement_id": req["id"],
                "requirement_title": req["title"],
                "category": req["category"],
                "keywords": req["keywords"]
            })
        
        return queries
    
    def check_requirement_coverage(
        self,
        requirement: Dict,
        search_results: List[Dict]
    ) -> Dict[str, any]:
        """
        Check if a requirement is covered based on search results.
        
        Args:
            requirement: Requirement dictionary
            search_results: List of relevant document chunks
        
        Returns:
            Coverage analysis
        """
        if not search_results:
            return {
                "requirement_id": requirement.get("id"),
                "requirement_title": requirement.get("title"),
                "status": "not_found",
                "confidence": 0.0,
                "evidence": []
            }
        
        # Get best match based on similarity score
        best_match = max(search_results, key=lambda x: x.get("similarity_score", 0))
        best_score = best_match.get("similarity_score", 0)
        
        # Determine status based on confidence
        if best_score > 0.8:
            status = "fully_compliant"
        elif best_score > 0.6:
            status = "partially_compliant"
        else:
            status = "needs_review"
        
        return {
            "requirement_id": requirement.get("id"),
            "requirement_title": requirement.get("title"),
            "requirement_description": requirement.get("description"),
            "category": requirement.get("category"),
            "status": status,
            "confidence": best_score,
            "evidence": [
                {
                    "text": result["text"][:500] + "..." if len(result["text"]) > 500 else result["text"],
                    "similarity_score": result["similarity_score"],
                    "metadata": result.get("metadata", {})
                }
                for result in search_results[:3]  # Top 3 evidence pieces
            ]
        }
    
    def generate_compliance_summary(
        self,
        standard_name: str,
        results: List[Dict]
    ) -> Dict[str, any]:
        """
        Generate a summary of compliance check results.
        
        Args:
            standard_name: Name of the standard
            results: List of requirement check results
        
        Returns:
            Summary dictionary
        """
        total = len(results)
        fully_compliant = sum(1 for r in results if r["status"] == "fully_compliant")
        partially_compliant = sum(1 for r in results if r["status"] == "partially_compliant")
        needs_review = sum(1 for r in results if r["status"] == "needs_review")
        not_found = sum(1 for r in results if r["status"] == "not_found")
        
        compliance_score = (
            (fully_compliant * 1.0 + partially_compliant * 0.5) / total * 100
        ) if total > 0 else 0
        
        # Group by category
        by_category = {}
        for result in results:
            category = result.get("category", "unknown")
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(result)
        
        return {
            "standard": standard_name,
            "total_requirements": total,
            "compliance_score": round(compliance_score, 2),
            "breakdown": {
                "fully_compliant": fully_compliant,
                "partially_compliant": partially_compliant,
                "needs_review": needs_review,
                "not_found": not_found
            },
            "by_category": {
                cat: {
                    "total": len(reqs),
                    "compliant": sum(1 for r in reqs if r["status"] == "fully_compliant"),
                    "partial": sum(1 for r in reqs if r["status"] == "partially_compliant")
                }
                for cat, reqs in by_category.items()
            },
            "gaps": [
                {
                    "requirement_id": r["requirement_id"],
                    "requirement_title": r["requirement_title"],
                    "status": r["status"]
                }
                for r in results
                if r["status"] in ["needs_review", "not_found"]
            ]
        }
