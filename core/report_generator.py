"""
PDF Report Generator for Plagiarism Detection Results

This module generates professional PDF reports with:
- Summary statistics
- Top plagiarism pairs table
- Similarity distribution chart
- Detection metadata
"""

import os
from datetime import datetime
from typing import Dict, Optional
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfgen import canvas


def create_similarity_chart(results_df: pd.DataFrame, output_path: str = "similarity_dist.png") -> str:
    """
    Create similarity distribution histogram.
    
    Args:
        results_df: Results DataFrame with similarity_score column
        output_path: Path to save the chart image
    
    Returns:
        Path to the saved chart image
    """
    plt.figure(figsize=(8, 5))
    
    # Create histogram
    scores = results_df['similarity_score'].values
    plt.hist(scores, bins=30, color='steelblue', edgecolor='black', alpha=0.7)
    
    plt.xlabel('Similarity Score', fontsize=12)
    plt.ylabel('Number of Pairs', fontsize=12)
    plt.title('Similarity Score Distribution', fontsize=14, fontweight='bold')
    plt.grid(axis='y', alpha=0.3)
    
    # Add threshold lines
    plt.axvline(x=0.7, color='orange', linestyle='--', linewidth=2, label='High (0.7)')
    plt.axvline(x=0.5, color='yellow', linestyle='--', linewidth=2, label='Moderate (0.5)')
    plt.legend()
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    return output_path


def generate_pdf_report(
    results_df: pd.DataFrame,
    output_path: str = "plagiarism_report.pdf",
    project_name: str = "Plagiarism Detection",
    threshold: float = 0.3,
    k: int = 5,
    w: int = 10,
    total_submissions: int = 0,
    total_comparisons: int = 0
) -> str:
    """
    Generate a comprehensive PDF report of plagiarism detection results.
    
    Args:
        results_df: DataFrame with detection results
        output_path: Path to save PDF
        project_name: Name of the project/assignment
        threshold: Similarity threshold used
        k: K-gram size used
        w: Window size used
        total_submissions: Total number of submissions analyzed
        total_comparisons: Total number of pairwise comparisons
    
    Returns:
        Path to the generated PDF
    """
    # Create document
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    story = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1f77b4'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#2ca02c'),
        spaceAfter=12,
        fontName='Helvetica-Bold'
    )
    
    # Title
    story.append(Paragraph(f"📄 {project_name}", title_style))
    story.append(Paragraph("Plagiarism Detection Report", styles['Heading2']))
    story.append(Spacer(1, 0.3 * inch))
    
    # Metadata
    metadata_text = f"""
    <b>Report Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>
    <b>Detection Algorithm:</b> Winnowing (k={k}, w={w})<br/>
    <b>Similarity Threshold:</b> {threshold}<br/>
    <b>Score Adjustment:</b> Perfect matches (1.0) kept, others reduced 22.56%
    """
    story.append(Paragraph(metadata_text, styles['Normal']))
    story.append(Spacer(1, 0.4 * inch))
    
    # Summary Statistics
    story.append(Paragraph("📊 Summary Statistics", heading_style))
    
    flagged_pairs = len(results_df[results_df['similarity_score'] >= threshold])
    perfect_matches = len(results_df[results_df['similarity_score'] >= 0.9999])
    high_risk = len(results_df[results_df['similarity_score'] >= 0.8])
    
    summary_data = [
        ['Metric', 'Value'],
        ['Total Submissions', str(total_submissions)],
        ['Total Comparisons', str(total_comparisons)],
        ['Flagged Pairs (≥ threshold)', str(flagged_pairs)],
        ['Perfect Matches (1.0)', str(perfect_matches)],
        ['High Risk Pairs (≥ 0.8)', str(high_risk)],
        ['Average Similarity', f"{results_df['similarity_score'].mean():.4f}"],
        ['Max Similarity', f"{results_df['similarity_score'].max():.4f}"],
    ]
    
    summary_table = Table(summary_data, colWidths=[3 * inch, 2 * inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f77b4')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
    ]))
    
    story.append(summary_table)
    story.append(Spacer(1, 0.4 * inch))
    
    # Top Plagiarism Pairs
    story.append(Paragraph("🔴 Top 15 Suspicious Pairs", heading_style))
    
    top_pairs = results_df.nlargest(15, 'similarity_score')
    
    if len(top_pairs) > 0:
        pairs_data = [['Rank', 'Student 1', 'Student 2', 'Raw Score', 'Adjusted Score', 'Risk']]
        
        for idx, row in enumerate(top_pairs.itertuples(), 1):
            raw_score = getattr(row, 'raw_similarity', row.similarity_score)
            adj_score = row.similarity_score
            
            if adj_score >= 0.8:
                risk = "🔴 HIGH"
            elif adj_score >= 0.5:
                risk = "🟡 MODERATE"
            else:
                risk = "🟢 LOW"
            
            pairs_data.append([
                str(idx),
                str(row.student1),
                str(row.student2),
                f"{raw_score:.4f}",
                f"{adj_score:.4f}",
                risk
            ])
        
        pairs_table = Table(pairs_data, colWidths=[0.5*inch, 1.5*inch, 1.5*inch, 1*inch, 1*inch, 1*inch])
        pairs_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d62728')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))
        
        story.append(pairs_table)
    else:
        story.append(Paragraph("No suspicious pairs found.", styles['Normal']))
    
    story.append(Spacer(1, 0.4 * inch))
    
    # Similarity Distribution Chart
    story.append(Paragraph("📈 Similarity Distribution", heading_style))
    
    # Create chart
    chart_path = "temp_similarity_dist.png"
    create_similarity_chart(results_df, chart_path)
    
    # Add chart to PDF
    if os.path.exists(chart_path):
        img = Image(chart_path, width=6*inch, height=3.75*inch)
        story.append(img)
        story.append(Spacer(1, 0.3 * inch))
    
    # Footer note
    story.append(Paragraph("<i>Note: This report was auto-generated by the Plagiarism Detection System using the Winnowing algorithm with score adjustment.</i>", styles['Italic']))
    
    # Build PDF
    doc.build(story)
    
    # Clean up temp chart
    if os.path.exists(chart_path):
        os.remove(chart_path)
    
    return output_path


if __name__ == "__main__":
    # Test with sample data
    sample_data = {
        'student1': [f'student_{i}' for i in range(20)],
        'student2': [f'student_{i+1}' for i in range(20)],
        'raw_similarity': [0.95, 0.87, 0.76, 0.68, 0.54, 0.45, 0.38, 0.32, 0.28, 0.24,
                          0.92, 0.88, 0.71, 0.65, 0.52, 0.48, 0.41, 0.35, 0.29, 0.21],
        'similarity_score': [0.736, 0.674, 0.588, 0.526, 0.418, 0.348, 0.294, 0.248, 0.217, 0.186,
                            0.712, 0.681, 0.550, 0.503, 0.403, 0.372, 0.317, 0.271, 0.225, 0.163]
    }
    
    df = pd.DataFrame(sample_data)
    
    generate_pdf_report(
        df,
        output_path="test_report.pdf",
        project_name="Test Assignment",
        threshold=0.3,
        k=5,
        w=10,
        total_submissions=50,
        total_comparisons=1225
    )
    
    print("✅ Test PDF report generated: test_report.pdf")
