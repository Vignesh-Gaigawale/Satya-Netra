import csv
import tempfile

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def build_csv_report(campaigns, alerts):
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=".csv", mode="w", newline="", encoding="utf-8")
    writer = csv.writer(handle)
    writer.writerow(["section", "id", "title", "risk_or_severity", "details"])
    for campaign in campaigns:
        writer.writerow(["campaign", campaign.id, campaign.name, campaign.risk_score, campaign.summary])
    for alert in alerts:
        writer.writerow(["alert", alert.id, alert.title, alert.severity, alert.message])
    handle.close()
    return handle.name


def build_pdf_report(campaigns, alerts):
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    handle.close()
    pdf = canvas.Canvas(handle.name, pagesize=A4)
    width, height = A4
    y = height - 50
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, y, "SatyaNetra Intelligence Report")
    y -= 34
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, y, f"Campaigns: {len(campaigns)} | Alerts: {len(alerts)}")
    y -= 30
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, "Campaigns")
    y -= 18
    pdf.setFont("Helvetica", 9)
    for campaign in campaigns[:25]:
        if y < 70:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 9)
        pdf.drawString(50, y, f"{campaign.name} | risk={campaign.risk_score} | {campaign.summary[:90]}")
        y -= 14
    y -= 12
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, "Alerts")
    y -= 18
    pdf.setFont("Helvetica", 9)
    for alert in alerts[:25]:
        if y < 70:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 9)
        pdf.drawString(50, y, f"{alert.severity.upper()} | {alert.title} | {alert.message[:90]}")
        y -= 14
    pdf.save()
    return handle.name
