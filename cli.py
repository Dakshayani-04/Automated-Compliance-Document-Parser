"""Example script for CLI usage of the Compliance Document Parser."""
import sys
import argparse
import logging
from pathlib import Path

from config import get_settings, ensure_directories
from src.analyzer import ComplianceAnalyzer
from src.report_generator import ComplianceReportGenerator

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="Automated Compliance Document Parser - CLI"
    )
    
    parser.add_argument(
        "pdf_path",
        help="Path to the PDF document to analyze"
    )
    
    parser.add_argument(
        "--standard",
        "-s",
        default="ISO-27001",
        choices=["ISO-27001", "SOC2", "GDPR"],
        help="Compliance standard to check against (default: ISO-27001)"
    )
    
    parser.add_argument(
        "--output",
        "-o",
        help="Output directory for reports (default: ./reports)"
    )
    
    parser.add_argument(
        "--format",
        "-f",
        choices=["pdf", "json", "both"],
        default="both",
        help="Output format for the report (default: both)"
    )
    
    parser.add_argument(
        "--list-standards",
        action="store_true",
        help="List available compliance standards and exit"
    )
    
    args = parser.parse_args()
    
    # Ensure directories exist
    ensure_directories()
    settings = get_settings()
    
    # Initialize analyzer
    try:
        analyzer = ComplianceAnalyzer(
            api_key=settings.openai_api_key,
            vector_db_path=settings.vector_db_path
        )
    except Exception as e:
        logger.error(f"Failed to initialize analyzer: {e}")
        logger.error("Make sure you have set OPENAI_API_KEY in your .env file")
        return 1
    
    # List standards if requested
    if args.list_standards:
        standards = analyzer.get_available_standards()
        print("\nAvailable Compliance Standards:")
        for std in standards:
            print(f"  - {std}")
        return 0
    
    # Validate PDF path
    pdf_path = Path(args.pdf_path)
    if not pdf_path.exists():
        logger.error(f"PDF file not found: {args.pdf_path}")
        return 1
    
    # Run analysis
    logger.info(f"Analyzing {pdf_path.name} against {args.standard}...")
    
    try:
        results = analyzer.analyze_document(
            pdf_path=str(pdf_path),
            standard=args.standard,
            document_name=pdf_path.stem
        )
        
        if results.get("status") != "success":
            logger.error(f"Analysis failed: {results.get('error', 'Unknown error')}")
            return 1
        
        # Print summary to console
        summary = results["summary"]
        print("\n" + "="*60)
        print("COMPLIANCE ANALYSIS SUMMARY")
        print("="*60)
        print(f"Document: {results['document_name']}")
        print(f"Standard: {results['standard']}")
        print(f"Compliance Score: {summary['overall_compliance_score']:.1f}%")
        print(f"\nBreakdown:")
        print(f"  Fully Compliant: {summary['breakdown']['fully_compliant']}")
        print(f"  Partially Compliant: {summary['breakdown']['partially_compliant']}")
        print(f"  Non-Compliant: {summary['breakdown']['non_compliant']}")
        print(f"\nTotal Requirements Checked: {summary['total_requirements']}")
        
        if summary['compliance_gaps']:
            print(f"\nCompliance Gaps Found: {len(summary['compliance_gaps'])}")
            print("\nTop Gaps:")
            for gap in summary['compliance_gaps'][:5]:
                print(f"  - {gap['requirement_id']}: {gap['requirement_title']}")
        
        print("\n" + "="*60)
        
        # Generate reports
        output_dir = args.output or settings.reports_dir
        report_gen = ComplianceReportGenerator(output_dir=output_dir)
        
        if args.format in ["pdf", "both"]:
            pdf_report = report_gen.generate_report(results)
            print(f"\nPDF Report generated: {pdf_report}")
        
        if args.format in ["json", "both"]:
            json_report = report_gen.generate_json_report(results)
            print(f"JSON Report generated: {json_report}")
        
        logger.info("Analysis complete!")
        return 0
        
    except Exception as e:
        logger.error(f"Analysis failed with error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
