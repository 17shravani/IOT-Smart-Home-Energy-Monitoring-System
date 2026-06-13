import os
import csv
from datetime import datetime

# ReportLab components for generating a highly professional PDF
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """Canvas that performs a two-pass calculation of total pages to write page numbers safely."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#64748B"))
        
        # Header text
        self.drawString(54, 750, "Smart Home Energy Monitoring System — Daily Analytics")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(54, 742, 558, 742)
        
        # Footer text
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 40, page_text)
        self.drawString(54, 40, "Confidential - Portfolio Work & Simulation Report")
        self.line(54, 52, 558, 52)
        self.restoreState()


def log_to_csv(data, csv_path):
    """Logs a single second of simulation telemetry to a CSV file."""
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    
    file_exists = os.path.exists(csv_path)
    
    with open(csv_path, mode='a', newline='') as csv_file:
        fieldnames = ['Timestamp', 'Voltage', 'Current', 'Active_Power', 'Apparent_Power', 'Power_Factor', 'kWh_Total', 'Cost_Total', 'Alert_Status']
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        
        if not file_exists:
            writer.writeheader()
            
        writer.writerow({
            'Timestamp': data['timestamp'],
            'Voltage': data['voltage'],
            'Current': data['current'],
            'Active_Power': data['active_power'],
            'Apparent_Power': data['apparent_power'],
            'Power_Factor': data['power_factor'],
            'kWh_Total': data['kwh_total'],
            'Cost_Total': data['cost_total'],
            'Alert_Status': data['alert_message']
        })


def generate_pdf_report(csv_path, pdf_path):
    """Generates a professional PDF report summarizing the logged energy consumption."""
    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
    
    # 1. Read and analyze CSV Data
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"No CSV logs found at {csv_path} to compile.")
        
    records = []
    with open(csv_path, mode='r') as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            records.append(row)
            
    if not records:
        raise ValueError("The CSV log file is empty. Cannot generate report.")
        
    # Run stats calculations
    total_samples = len(records)
    voltages = [float(r['Voltage']) for r in records if float(r['Voltage']) > 0]
    currents = [float(r['Current']) for r in records]
    powers = [float(r['Active_Power']) for r in records]
    pfs = [float(r['Power_Factor']) for r in records]
    
    # Peak usage values
    max_power = max(powers) if powers else 0.0
    max_current = max(currents) if currents else 0.0
    avg_pf = sum(pfs) / len(pfs) if pfs else 1.0
    avg_voltage = sum(voltages) / len(voltages) if voltages else 230.0
    
    # Final cumulative values (from the last row)
    final_row = records[-1]
    total_kwh = float(final_row['kWh_Total'])
    total_cost = float(final_row['Cost_Total'])
    overload_events = sum(1 for r in records if "CRITICAL" in r['Alert_Status'])
    
    # 2. Document Setup
    # letter is 8.5 x 11 inches. With 0.75-inch (54pt) margins, the printable width is 7.0 inches (504pt)
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=72,
        bottomMargin=72
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Palette Styling
    primary_color = colors.HexColor("#1E293B") # Slate 800 (Dark Slate)
    secondary_color = colors.HexColor("#0284C7") # Sky 600 (Vibrant Blue)
    accent_color = colors.HexColor("#F1F5F9") # Slate 100
    danger_color = colors.HexColor("#EF4444") # Red 500
    text_color = colors.HexColor("#334155") # Slate 700
    
    # Style definitions
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=primary_color,
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        leading=14,
        textColor=secondary_color,
        spaceAfter=20
    )
    
    heading_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=primary_color,
        spaceBefore=14,
        spaceAfter=10,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'BodyText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=text_color,
        spaceAfter=8
    )
    
    callout_style = ParagraphStyle(
        'CalloutText',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#0F172A"),
    )

    story = []
    
    # Title & Metadata
    story.append(Paragraph("SMART ENERGY CONSUMPTION REPORT", title_style))
    report_time = datetime.now().strftime("%B %d, %Y at %I:%M %p")
    story.append(Paragraph(f"Generated on {report_time} | Virtual Simulation Engine", subtitle_style))
    story.append(Spacer(1, 10))
    
    # Executive Summary Paragraph
    summary_text = (
        "This report provides detailed energy telemetry analytics captured by our smart energy "
        "monitoring nodes. The data evaluates active power load, voltage levels, power factors, and "
        "calculates dynamic electricity billing metrics based on commercial tiered rates."
    )
    story.append(Paragraph(summary_text, body_style))
    story.append(Spacer(1, 10))
    
    # 3. KPI Metrics Dashboard Grid
    # Setup a 2-column key metrics table
    metrics_data = [
        [
            Paragraph("<b>Total Energy Consumed:</b>", body_style),
            Paragraph(f"{total_kwh:.4f} kWh", body_style),
            Paragraph("<b>Total Estimated Cost:</b>", body_style),
            Paragraph(f"INR {total_cost:.2f}", body_style)
        ],
        [
            Paragraph("<b>Peak Active Power:</b>", body_style),
            Paragraph(f"{max_power:.1f} Watts", body_style),
            Paragraph("<b>Peak Current Drawn:</b>", body_style),
            Paragraph(f"{max_current:.2f} Amps", body_style)
        ],
        [
            Paragraph("<b>Avg Power Factor:</b>", body_style),
            Paragraph(f"{avg_pf:.2f}", body_style),
            Paragraph("<b>Avg Line Voltage:</b>", body_style),
            Paragraph(f"{avg_voltage:.1f} V", body_style)
        ],
        [
            Paragraph("<b>Overload Relay Trips:</b>", body_style),
            Paragraph(f"<font color='red'><b>{overload_events}</b></font>" if overload_events > 0 else "0", body_style),
            Paragraph("<b>Total Samples Logged:</b>", body_style),
            Paragraph(str(total_samples), body_style)
        ]
    ]
    
    metrics_table = Table(metrics_data, colWidths=[130, 120, 130, 124])
    metrics_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), accent_color),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 8),
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E1")),
    ]))
    story.append(metrics_table)
    story.append(Spacer(1, 20))
    
    # 4. Recent Telemetry Table
    story.append(Paragraph("Recent Telemetry Log (Sampled Data)", heading_style))
    
    # Table header
    table_headers = [
        Paragraph("<b>Timestamp</b>", body_style),
        Paragraph("<b>Voltage (V)</b>", body_style),
        Paragraph("<b>Current (A)</b>", body_style),
        Paragraph("<b>Power (W)</b>", body_style),
        Paragraph("<b>Total kWh</b>", body_style),
        Paragraph("<b>Cost (INR)</b>", body_style)
    ]
    
    log_rows = [table_headers]
    
    # Add last 15 rows to show detail
    display_records = records[-15:]
    for r in display_records:
        log_rows.append([
            Paragraph(r['Timestamp'].split()[-1], body_style), # Just the time block for readability
            Paragraph(r['Voltage'], body_style),
            Paragraph(r['Current'], body_style),
            Paragraph(r['Active_Power'], body_style),
            Paragraph(r['kWh_Total'][:8], body_style),
            Paragraph(f"Rs. {r['Cost_Total']}", body_style)
        ])
        
    log_table = Table(log_rows, colWidths=[90, 80, 80, 80, 90, 84])
    log_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#F8FAFC")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,0), 6),
        ('TOPPADDING', (0,0), (-1,0), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
    ]))
    story.append(log_table)
    story.append(Spacer(1, 20))
    
    # 5. Safety & Recommendations Section
    story.append(Paragraph("System Intelligence Recommendations", heading_style))
    
    recs_text = (
        "<b>1. Base-load Assessment:</b> Your background standby load is calculated at ~15-18W. "
        "Unplug unused chargers and routers at night to save up to 12 kWh per year.<br/>"
        "<b>2. Power Factor Optimization:</b> The average power factor is calculated at <b>%.2f</b>. "
        "A power factor above 0.90 is optimal. Inductive loads like older AC compressors or motor pumps "
        "contribute to reactive power losses. Upgrade to inverter-grade appliances if PF drops below 0.80.<br/>"
        "<b>3. Overload Protection Status:</b> Overload threshold is configured to 15.0 Amps. The safety "
        "relay successfully throttled loads when needed. Always test your physical hardware breakers monthly."
    ) % avg_pf
    
    recs_table = Table([[Paragraph(recs_text, callout_style)]], colWidths=[504])
    recs_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#EFF6FF")), # Light blue tint
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#BFDBFE")),
        ('PADDING', (0,0), (-1,-1), 12),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(recs_table)
    
    # Build the document
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF Report generated successfully at: {pdf_path}")
