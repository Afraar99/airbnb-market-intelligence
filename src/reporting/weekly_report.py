"""Weekly market intelligence PDF report."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from fpdf import FPDF

from src.config import FIGURES_DIR, OUTPUTS_DIR, TABLES_DIR, ensure_dirs

logger = logging.getLogger(__name__)


class ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 12)
        self.cell(0, 10, "London Airbnb Market Intelligence Report", align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def generate_weekly_report() -> Path:
    ensure_dirs()
    pdf = ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "", 11)

    sections = [
        ("Executive Summary", (
            "This report summarizes London short-term rental market dynamics from Inside Airbnb data. "
            "Key findings: entire-home listings command significant price premiums; neighbourhood "
            "location is the dominant pricing driver; supply is concentrated among professional hosts; "
            "seasonal calendar patterns support dynamic weekend pricing."
        )),
        ("Market Overview", (
            "Analysis covers listings, calendar, reviews, and neighbourhood reference data for London. "
            "The pipeline produces a star-schema analytical mart in DuckDB with validated quality checks."
        )),
        ("Recommendations", (
            "1. Segment pricing by neighbourhood and room type, not city average.\n"
            "2. Target superhost criteria for conversion uplift.\n"
            "3. Apply weekend pricing rules from calendar analysis.\n"
            "4. Monitor high-volume low-rating listings for quality intervention.\n"
            "5. Use review NLP themes to guide listing improvement priorities."
        )),
        ("Limitations", (
            "Data is a point-in-time scrape. Availability proxies demand imperfectly. "
            "Single-city scope enables depth but excludes cross-market comparison."
        )),
    ]

    for title, body in sections:
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 6, body)
        pdf.ln(4)

    # Append stats if available
    stats_path = TABLES_DIR / "hypothesis_tests.csv"
    if stats_path.exists():
        import pandas as pd
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 10, "Statistical Highlights", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        df = pd.read_csv(stats_path)
        for _, row in df.iterrows():
            pdf.multi_cell(0, 5, f"- {row['hypothesis']}: p={row['p_value']:.4f}, significant={row['significant']}")
            pdf.ln(2)

    out = OUTPUTS_DIR / "weekly_market_report.pdf"
    pdf.output(str(out))
    logger.info("Weekly report saved to %s", out)
    return out


from src.reporting.generate_final_report import generate_formatted_report as generate_final_report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    generate_weekly_report()
    generate_final_report()
