"""
Simple example demonstrating the Compliance Document Parser.

This script shows how to use the analyzer programmatically.
"""
from pathlib import Path
from config import get_settings, ensure_directories
from src.analyzer import ComplianceAnalyzer
from src.report_generator import ComplianceReportGenerator

def example_usage():
    """Example usage of the compliance analyzer."""
    
    print("="*60)
    print("Compliance Document Parser - Example Usage")
    print("="*60)
    
    # Ensure directories exist
    ensure_directories()
    settings = get_settings()
    
    # Initialize analyzer
    print("\n1. Initializing analyzer...")
    analyzer = ComplianceAnalyzer(
        api_key=settings.openai_api_key,
        vector_db_path=settings.vector_db_path
    )
    
    # List available standards
    print("\n2. Available compliance standards:")
    standards = analyzer.get_available_standards()
    for std in standards:
        print(f"   - {std}")
    
    # For demonstration, we'll show the structure
    print("\n3. Example usage structure:")
    print("""
    # Analyze a document
    results = analyzer.analyze_document(
        pdf_path="path/to/your/policy.pdf",
        standard="ISO-27001",
        document_name="Company Security Policy"
    )
    
    # Check compliance score
    score = results['summary']['overall_compliance_score']
    print(f"Compliance Score: {score:.1f}%")
    
    # View gaps
    gaps = results['summary']['compliance_gaps']
    print(f"Compliance Gaps: {len(gaps)}")
    
    # Generate reports
    report_gen = ComplianceReportGenerator(output_dir="./reports")
    
    # Generate PDF report
    pdf_path = report_gen.generate_report(results)
    print(f"PDF Report: {pdf_path}")
    
    # Generate JSON report
    json_path = report_gen.generate_json_report(results)
    print(f"JSON Report: {json_path}")
    """)
    
    print("\n" + "="*60)
    print("To analyze a real document, run:")
    print("  python cli.py path/to/policy.pdf --standard ISO-27001")
    print("\nOr start the API server:")
    print("  python main.py")
    print("="*60)


if __name__ == "__main__":
    example_usage()
