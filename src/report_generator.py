"""Compliance report generation module."""
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from datetime import datetime
from typing import Dict, List
from pathlib import Path
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ComplianceReportGenerator:
    """Generate PDF compliance reports."""
    
    def __init__(self, output_dir: str = "./reports"):
        """
        Initialize report generator.
        
        Args:
            output_dir: Directory to save reports
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles."""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        
        # Section header style
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=12,
            spaceBefore=12
        ))
        
        # Subsection style
        self.styles.add(ParagraphStyle(
            name='SubSection',
            parent=self.styles['Heading3'],
            fontSize=14,
            textColor=colors.HexColor('#34495e'),
            spaceAfter=8,
            spaceBefore=8
        ))
        
        # Body text
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['BodyText'],
            fontSize=11,
            alignment=TA_JUSTIFY,
            spaceAfter=6
        ))
    
    def generate_report(
        self,
        analysis_results: Dict,
        output_filename: str = None
    ) -> str:
        """
        Generate a compliance report PDF.
        
        Args:
            analysis_results: Results from compliance analysis
            output_filename: Optional custom filename
        
        Returns:
            Path to generated PDF
        """
        # Generate filename
        if not output_filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            document_name = analysis_results.get("document_name", "document")
            standard = analysis_results.get("standard", "compliance")
            output_filename = f"compliance_report_{document_name}_{standard}_{timestamp}.pdf"
        
        output_path = self.output_dir / output_filename
        
        # Create PDF
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        # Build content
        story = []
        
        # Title page
        story.extend(self._create_title_page(analysis_results))
        story.append(PageBreak())
        
        # Executive summary
        story.extend(self._create_executive_summary(analysis_results))
        story.append(PageBreak())
        
        # Compliance summary
        story.extend(self._create_compliance_summary(analysis_results))
        story.append(PageBreak())
        
        # Detailed findings
        story.extend(self._create_detailed_findings(analysis_results))
        
        # Build PDF
        doc.build(story)
        
        logger.info(f"Generated compliance report: {output_path}")
        return str(output_path)
    
    def _create_title_page(self, results: Dict) -> List:
        """Create title page elements."""
        elements = []
        
        # Title
        title = Paragraph(
            "Compliance Analysis Report",
            self.styles['CustomTitle']
        )
        elements.append(title)
        elements.append(Spacer(1, 0.5*inch))
        
        # Document info
        document_name = results.get("document_name", "Unknown Document")
        standard = results.get("standard", "Unknown Standard")
        
        info_data = [
            ["Document:", document_name],
            ["Standard:", standard],
            ["Analysis Date:", datetime.now().strftime("%B %d, %Y")],
            ["Status:", results.get("status", "Unknown")]
        ]
        
        info_table = Table(info_data, colWidths=[2*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ]))
        
        elements.append(info_table)
        elements.append(Spacer(1, 1*inch))
        
        # Compliance score
        summary = results.get("summary", {})
        score = summary.get("overall_compliance_score", 0)
        
        score_text = Paragraph(
            f"<b>Overall Compliance Score:</b> {score:.1f}%",
            self.styles['CustomTitle']
        )
        elements.append(score_text)
        
        return elements
    
    def _create_executive_summary(self, results: Dict) -> List:
        """Create executive summary section."""
        elements = []
        
        # Section header
        header = Paragraph("Executive Summary", self.styles['SectionHeader'])
        elements.append(header)
        elements.append(Spacer(1, 0.2*inch))
        
        # Executive summary text
        exec_summary = results.get("executive_summary", "No executive summary available.")
        
        # Split into paragraphs
        paragraphs = exec_summary.split('\n\n')
        for para in paragraphs:
            if para.strip():
                p = Paragraph(para.strip(), self.styles['CustomBody'])
                elements.append(p)
                elements.append(Spacer(1, 0.1*inch))
        
        return elements
    
    def _create_compliance_summary(self, results: Dict) -> List:
        """Create compliance summary section with statistics."""
        elements = []
        
        # Section header
        header = Paragraph("Compliance Summary", self.styles['SectionHeader'])
        elements.append(header)
        elements.append(Spacer(1, 0.2*inch))
        
        summary = results.get("summary", {})
        breakdown = summary.get("breakdown", {})
        
        # Summary statistics table
        data = [
            ["Metric", "Count", "Percentage"],
            [
                "Fully Compliant",
                str(breakdown.get("fully_compliant", 0)),
                f"{breakdown.get('fully_compliant', 0) / summary.get('total_requirements', 1) * 100:.1f}%"
            ],
            [
                "Partially Compliant",
                str(breakdown.get("partially_compliant", 0)),
                f"{breakdown.get('partially_compliant', 0) / summary.get('total_requirements', 1) * 100:.1f}%"
            ],
            [
                "Non-Compliant",
                str(breakdown.get("non_compliant", 0)),
                f"{breakdown.get('non_compliant', 0) / summary.get('total_requirements', 1) * 100:.1f}%"
            ],
            [
                "Total Requirements",
                str(summary.get("total_requirements", 0)),
                "100%"
            ]
        ]
        
        table = Table(data, colWidths=[3*inch, 1.5*inch, 1.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#ecf0f1')),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Compliance gaps
        gaps = summary.get("compliance_gaps", [])
        if gaps:
            gap_header = Paragraph("Critical Compliance Gaps", self.styles['SubSection'])
            elements.append(gap_header)
            elements.append(Spacer(1, 0.1*inch))
            
            for i, gap in enumerate(gaps[:10], 1):  # Top 10 gaps
                gap_text = f"<b>{i}. {gap.get('requirement_id')}</b>: {gap.get('requirement_title')}<br/>"
                gap_text += f"<i>Status: {gap.get('status', 'Unknown').replace('_', ' ').title()}</i>"
                
                p = Paragraph(gap_text, self.styles['CustomBody'])
                elements.append(p)
                elements.append(Spacer(1, 0.05*inch))
        
        return elements
    
    def _create_detailed_findings(self, results: Dict) -> List:
        """Create detailed findings section."""
        elements = []
        
        # Section header
        header = Paragraph("Detailed Findings", self.styles['SectionHeader'])
        elements.append(header)
        elements.append(Spacer(1, 0.2*inch))
        
        detailed_results = results.get("detailed_results", [])
        
        # Group by compliance status
        non_compliant = [r for r in detailed_results if r.get("is_compliant") == "non_compliant"]
        partial = [r for r in detailed_results if r.get("is_compliant") == "partially_compliant"]
        compliant = [r for r in detailed_results if r.get("is_compliant") == "fully_compliant"]
        
        # Non-compliant items
        if non_compliant:
            sub_header = Paragraph("Non-Compliant Requirements", self.styles['SubSection'])
            elements.append(sub_header)
            elements.extend(self._format_findings(non_compliant))
            elements.append(Spacer(1, 0.2*inch))
        
        # Partially compliant items
        if partial:
            sub_header = Paragraph("Partially Compliant Requirements", self.styles['SubSection'])
            elements.append(sub_header)
            elements.extend(self._format_findings(partial))
            elements.append(Spacer(1, 0.2*inch))
        
        # Compliant items (summary only)
        if compliant:
            sub_header = Paragraph(
                f"Fully Compliant Requirements ({len(compliant)} items)",
                self.styles['SubSection']
            )
            elements.append(sub_header)
            
            compliant_text = Paragraph(
                f"The document fully addresses {len(compliant)} requirements. "
                f"See detailed analysis data for specific evidence.",
                self.styles['CustomBody']
            )
            elements.append(compliant_text)
        
        return elements
    
    def _format_findings(self, findings: List[Dict]) -> List:
        """Format individual findings."""
        elements = []
        
        for finding in findings:
            # Requirement header
            req_text = f"<b>{finding.get('requirement_id')}: {finding.get('requirement_title')}</b>"
            elements.append(Paragraph(req_text, self.styles['CustomBody']))
            elements.append(Spacer(1, 0.05*inch))
            
            # Explanation
            explanation = finding.get('explanation', 'No explanation available.')
            elements.append(Paragraph(f"<i>Analysis:</i> {explanation}", self.styles['CustomBody']))
            elements.append(Spacer(1, 0.05*inch))
            
            # Recommendations
            recommendations = finding.get('recommendations', [])
            if recommendations:
                rec_text = "<i>Recommendations:</i><br/>"
                for rec in recommendations[:3]:  # Top 3 recommendations
                    rec_text += f"• {rec}<br/>"
                elements.append(Paragraph(rec_text, self.styles['CustomBody']))
            
            elements.append(Spacer(1, 0.15*inch))
        
        return elements
    
    def generate_json_report(
        self,
        analysis_results: Dict,
        output_filename: str = None
    ) -> str:
        """
        Generate a JSON report.
        
        Args:
            analysis_results: Results from compliance analysis
            output_filename: Optional custom filename
        
        Returns:
            Path to generated JSON file
        """
        if not output_filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            document_name = analysis_results.get("document_name", "document")
            standard = analysis_results.get("standard", "compliance")
            output_filename = f"compliance_report_{document_name}_{standard}_{timestamp}.json"
        
        output_path = self.output_dir / output_filename
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(analysis_results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Generated JSON report: {output_path}")
        return str(output_path)
