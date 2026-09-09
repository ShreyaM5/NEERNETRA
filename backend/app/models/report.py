from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text

from backend.app.database import Base


class Report(Base):
    """A generated NEERNETRA report document.

    Two report types are supported:
      - "spill"    : a detailed report for one detected oil spill
      - "area"     : an area-wise analysis summarising many spills

    The structured payload (JSON) is stored alongside a rendered HTML version
    so reports are queryable via the API and human-readable in a browser.
    """

    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    report_type = Column(String, nullable=False)  # "spill" | "area"
    title = Column(String, nullable=True)

    # For spill reports, which spill is covered (nullable for area reports)
    spill_id = Column(Integer, nullable=True, index=True)
    # For area reports, bounding area parameters (JSON text) used to scope the analysis
    area_params = Column(Text, nullable=True)

    status = Column(String, nullable=False, default="GENERATED")  # GENERATED | ERROR
    payload = Column(Text, nullable=True)   # full structured JSON report data
    html = Column(Text, nullable=True)      # rendered HTML document
    error_detail = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
