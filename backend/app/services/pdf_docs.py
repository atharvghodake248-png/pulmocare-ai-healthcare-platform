"""Generates clean, printable & downloadable HTML documents for X-ray reports, prescriptions, and receipts."""

import html
from datetime import datetime
from typing import Dict, List, Optional


def _esc(val: object) -> str:
    return html.escape(str(val or ""))


def render_xray_report_html(
    *,
    analysis_id: int,
    patient_name: str,
    model_name: str,
    model_version: str,
    analyzed_at: datetime,
    scores: Dict[str, float],
    top_finding: Optional[str],
    limitations_notice: str,
) -> bytes:
    rows = "\n".join(
        f"<tr><td>{_esc(label)}</td><td>{prob:.4f}</td><td>{prob * 100:.1f}%</td></tr>"
        for label, prob in sorted(scores.items(), key=lambda x: x[1], reverse=True)
    )
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Preliminary Chest X-Ray AI Report #{analysis_id}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 32px; color: #0f172a; }}
  .banner {{ background: #fef3c7; border: 1px solid #f59e0b; padding: 14px; border-radius: 6px; margin-bottom: 20px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 16px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 8px 12px; text-align: left; }}
  th {{ background: #f1f5f9; }}
</style>
</head>
<body>
  <h1>PulmoCare AI — Chest X-Ray Analysis Report</h1>
  <div class="banner"><strong>Note:</strong> {_esc(limitations_notice)}</div>
  <p><strong>Report ID:</strong> #{analysis_id}<br/>
     <strong>Patient:</strong> {_esc(patient_name)}<br/>
     <strong>Model:</strong> {_esc(model_name)} ({_esc(model_version)})<br/>
     <strong>Analyzed At (UTC):</strong> {_esc(analyzed_at.isoformat())}<br/>
     <strong>Highest Probability Label:</strong> {_esc(top_finding)}</p>
  <table>
    <thead><tr><th>Finding Label</th><th>Score (0–1)</th><th>Percentage</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
</body>
</html>"""
    return doc.encode("utf-8")


def render_prescription_html(
    *,
    prescription_id: int,
    doctor_name: str,
    doctor_qualifications: str,
    doctor_specialization: str,
    patient_name: str,
    issued_at: datetime,
    diagnosis_summary: str,
    medications: List[dict],
    instructions: Optional[str],
) -> bytes:
    med_rows = "\n".join(
        f"<tr><td>{_esc(m.get('name'))}</td><td>{_esc(m.get('dosage'))}</td>"
        f"<td>{_esc(m.get('frequency'))}</td><td>{_esc(m.get('duration'))}</td>"
        f"<td>{_esc(m.get('notes', ''))}</td></tr>"
        for m in medications
    )
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Prescription #{prescription_id}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 32px; color: #0f172a; }}
  .header {{ border-bottom: 2px solid #0f766e; padding-bottom: 12px; margin-bottom: 20px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 8px 12px; text-align: left; }}
  th {{ background: #f0fdfa; }}
  @media print {{ .no-print {{ display: none; }} }}
</style>
</head>
<body>
  <div class="header">
    <h1>Medical Prescription #{prescription_id}</h1>
    <p><strong>Prescribing Doctor:</strong> {_esc(doctor_name)} ({_esc(doctor_qualifications)} — {_esc(doctor_specialization)})<br/>
       <strong>Patient:</strong> {_esc(patient_name)}<br/>
       <strong>Issued At (UTC):</strong> {_esc(issued_at.isoformat())}</p>
  </div>
  <p><strong>Diagnosis / Assessment Summary:</strong><br/>{_esc(diagnosis_summary)}</p>
  <table>
    <thead><tr><th>Medication</th><th>Dosage</th><th>Frequency</th><th>Duration</th><th>Notes</th></tr></thead>
    <tbody>{med_rows}</tbody>
  </table>
  <p><strong>Instructions:</strong><br/>{_esc(instructions or 'Follow up as advised.')}</p>
</body>
</html>"""
    return doc.encode("utf-8")


def render_receipt_html(
    *,
    receipt_number: str,
    patient_name: str,
    doctor_name: str,
    appointment_id: int,
    amount: str,
    currency: str,
    payment_method: str,
    gateway_reference: Optional[str],
    paid_at: datetime,
) -> bytes:
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Payment Receipt {_esc(receipt_number)}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 32px; color: #0f172a; }}
  .box {{ border: 1px solid #cbd5e1; border-radius: 8px; padding: 24px; max-width: 640px; }}
  .paid {{ color: #047857; font-weight: bold; }}
</style>
</head>
<body>
  <div class="box">
    <h1>PulmoCare AI — Official Payment Receipt</h1>
    <p class="paid">STATUS: CONFIRMED</p>
    <p><strong>Receipt Number:</strong> {_esc(receipt_number)}<br/>
       <strong>Appointment ID:</strong> #{appointment_id}<br/>
       <strong>Patient:</strong> {_esc(patient_name)}<br/>
       <strong>Doctor:</strong> {_esc(doctor_name)}<br/>
       <strong>Amount Paid:</strong> {_esc(currency)} {_esc(amount)}<br/>
       <strong>Method:</strong> {_esc(payment_method)}<br/>
       <strong>Gateway Reference:</strong> {_esc(gateway_reference or 'N/A')}<br/>
       <strong>Paid At (UTC):</strong> {_esc(paid_at.isoformat())}</p>
  </div>
</body>
</html>"""
    return doc.encode("utf-8")
