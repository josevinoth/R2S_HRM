import csv
from io import BytesIO
from django.http import HttpResponse
from django.utils import timezone
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.analytics.filters import AnalyticsAccessScope, AnalyticsFilters
from apps.analytics.services_overview import get_overview_data, get_workforce_data
from apps.analytics.services_payroll_talent import (
    get_payroll_data,
    get_performance_data,
    get_recruitment_data,
)
from apps.analytics.services_time_leave import get_attendance_data, get_leave_data


def _collect_section_tables(tenant, user, flt: AnalyticsFilters, scope: AnalyticsAccessScope, section: str):
    """Build normalized tabular datasets (title, headers, rows) for CSV/XLSX/PDF export."""
    tables = []
    if section == "overview":
        data = get_overview_data(tenant, user, flt, scope)
        tables.append(
            (
                "Executive Overview KPIs",
                ["Metric", "Current Value", "Previous Period", "Change %", "Formula / Notes"],
                [
                    [
                        k["title"],
                        k["formatted_value"],
                        str(k["previous_value"]) if k["previous_value"] is not None else "N/A",
                        f"{k['change_percent']}%" if k["change_percent"] is not None else "N/A",
                        k["tooltip"],
                    ]
                    for k in data["kpis"]
                ],
            )
        )
        tables.append(
            (
                "Headcount by Department",
                ["Department", "Active Employees"],
                [[r["department"], r["count"]] for r in data["headcount_by_department"]],
            )
        )
    elif section == "workforce":
        data = get_workforce_data(tenant, user, flt, scope)
        tables.append(("Headcount by Department", ["Department", "Count"], [[r["department"], r["count"]] for r in data["headcount_by_department"]]))
        tables.append(("Gender Distribution", ["Gender", "Count"], [[r["gender"], r["count"]] for r in data["gender_distribution"]]))
        tables.append(("Employment Type Distribution", ["Employment Type", "Count"], [[r["employment_type"], r["count"]] for r in data["employment_type_distribution"]]))
        tables.append(("Experience Distribution", ["Bracket", "Count"], [[r["bracket"], r["count"]] for r in data["experience_distribution"]]))
        tables.append(("Branch Distribution", ["Branch", "Count"], [[r["branch"], r["count"]] for r in data["branch_distribution"]]))
        tables.append(("Age Distribution", ["Age Bracket", "Count"], [[r["bracket"], r["count"]] for r in data["age_distribution"]]))
    elif section == "attendance":
        data = get_attendance_data(tenant, user, flt, scope, page=1, page_size=500)
        if not data.get("available"):
            return [("Attendance Analytics", ["Status", "Message"], [["Unavailable", data.get("reason", "Module disabled")]])]
        ov = data["today_overview"]
        tables.append(
            (
                "Reporting Date Attendance Overview",
                ["Date", "Scheduled Eligible", "Present", "Absent", "On Leave", "Attendance %"],
                [[ov["reporting_date"], ov["scheduled"], ov["present"], ov["absent"], ov["on_leave"], f"{ov['attendance_percentage']}%" if ov["attendance_percentage"] is not None else "N/A"]],
            )
        )
        tables.append(
            (
                "Department Attendance",
                ["Department", "Present Days", "Scheduled Days", "Attendance %"],
                [[r["department"], r["present_days"], r["scheduled_days"], f"{r['attendance_percentage']}%" if r["attendance_percentage"] is not None else "N/A"] for r in data["department_attendance"]],
            )
        )
        tables.append(
            (
                "Attendance Exceptions",
                ["Employee ID", "Employee Name", "Department", "Date", "Exception Type", "Status"],
                [[r["employee_id"], r["employee_name"], r["department"], r["date"], r["exception_type"], r["status"]] for r in data["exceptions"]["results"]],
            )
        )
    elif section == "leave":
        data = get_leave_data(tenant, user, flt, scope, page=1, page_size=500)
        if not data.get("available"):
            return [("Leave Analytics", ["Status", "Message"], [["Unavailable", data.get("reason", "Module disabled")]])]
        tables.append(("Department Leave Usage (Approved Days)", ["Department", "Approved Days"], [[r["department"], r["days"]] for r in data["department_leave_usage"]]))
        tables.append(("Leave Type Distribution", ["Leave Type", "Code", "Approved Days"], [[r["leave_type"], r["code"], r["days"]] for r in data["leave_type_distribution"]]))
        tables.append(
            (
                "Leave Balance Summary",
                ["Employee ID", "Employee Name", "Department", "Leave Type", "Entitled", "Used", "Available"],
                [[r["employee_id"], r["employee_name"], r["department"], r["leave_type"], r["entitled"], r["used"], r["available"]] for r in data["balance_summary"]["results"]],
            )
        )
    elif section == "payroll":
        data = get_payroll_data(tenant, user, flt, scope)
        if not data.get("available"):
            return [("Payroll Analytics", ["Status", "Message"], [["Unavailable", data.get("reason", "Module disabled")]])]
        tables.append(
            (
                "Monthly Gross vs Net Payroll",
                ["Period", "Gross Earnings (₹)", "Net Pay (₹)"],
                [[r["period"], f"₹{r['gross']:,.2f}", f"₹{r['net']:,.2f}"] for r in data["monthly_gross_vs_net"]],
            )
        )
        tables.append(
            (
                "Department Payroll Cost",
                ["Department", "Gross (₹)", "Net Pay (₹)", "Total Employer Cost (₹)"],
                [[r["department"], f"₹{r['gross']:,.2f}", f"₹{r['net']:,.2f}", f"₹{r['employer_cost']:,.2f}"] for r in data["department_payroll_cost"]],
            )
        )
        tables.append(
            (
                "Payroll Deductions Breakdown",
                ["Period", "PF (₹)", "ESI (₹)", "PT (₹)", "TDS (₹)", "Other Deductions (₹)"],
                [[r["period"], f"₹{r['pf']:,.2f}", f"₹{r['esi']:,.2f}", f"₹{r['professional_tax']:,.2f}", f"₹{r['tds']:,.2f}", f"₹{r['other_deductions']:,.2f}"] for r in data["deductions_breakdown"]],
            )
        )
    elif section == "recruitment":
        data = get_recruitment_data(tenant, user, flt, scope)
        if not data.get("available"):
            return [("Recruitment Analytics", ["Status", "Message"], [["Unavailable", data.get("reason", "Module disabled")]])]
        tables.append(("Recruitment Pipeline Funnel (Current Snapshot)", ["Stage", "Candidates"], [[r["stage"], r["count"]] for r in data["recruitment_funnel"]]))
        tables.append(("Department Hiring", ["Department", "Hires"], [[r["department"], r["hires"]] for r in data["department_hiring"]]))
        tth = data["average_time_to_hire"]
        tables.append(("Average Time to Hire", ["Metric", "Value", "Sample Size", "Unit"], [["Average Time to Hire", tth["days"] if tth["days"] is not None else "N/A", tth["sample_size"], tth["unit"]]]))
    elif section == "performance":
        data = get_performance_data(tenant, user, flt, scope)
        if not data.get("available"):
            return [("Performance & Training Analytics", ["Status", "Message"], [["Unavailable", data.get("reason", "Module disabled")]])]
        if data["performance"].get("available"):
            tables.append(("Employee Performance Distribution", ["Rating Bracket", "Count"], [[r["bracket"], r["count"]] for r in data["performance"]["rating_distribution"]]))
            tables.append(("Department Performance Comparison", ["Department", "Average Rating", "Reviews"], [[r["department"], r["avg_rating"], r["review_count"]] for r in data["performance"]["department_performance"]]))
            tables.append(("Appraisal Completion Status", ["Status", "Count"], [[r["status"], r["count"]] for r in data["performance"]["appraisal_completion"]]))
        if data["training"].get("available"):
            tables.append(("Training Completion Analysis", ["Status", "Count"], [[r["status"], r["count"]] for r in data["training"]["training_completion"]]))
    return tables


def export_analytics_response(tenant, user, flt: AnalyticsFilters, scope: AnalyticsAccessScope, section: str, fmt: str) -> HttpResponse:
    tables = _collect_section_tables(tenant, user, flt, scope, section)
    period_str = f"{flt.start_date.isoformat()} to {flt.end_date.isoformat()}"
    generated_str = timezone.now().strftime("%Y-%m-%d %H:%M UTC")
    filter_summary = (
        f"Company: {tenant.company_name} | Section: {section.title()} | Period: {period_str} | "
        f"Department ID: {flt.department_id or 'All'} | Branch ID: {flt.branch_id or 'All'} | "
        f"Employment Type: {flt.employment_type or 'All'} | Generated: {generated_str}"
    )

    base_filename = f"r2s_{section}_analytics_{flt.start_date.isoformat()}_{flt.end_date.isoformat()}"

    if fmt == "xlsx":
        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        header_fill = PatternFill("solid", fgColor="122D42")
        header_font = Font(bold=True, color="FFFFFF")
        for idx, (title, headers, rows) in enumerate(tables or [("Report", ["Info"], [["No data"]])], start=1):
            sheet_name = title[:28].replace("/", "-").replace("*", "").replace("?", "").strip() or f"Sheet{idx}"
            ws = wb.create_sheet(title=sheet_name)
            ws.append([f"{tenant.company_name} — {title}"])
            ws["A1"].font = Font(bold=True, size=13, color="122D42")
            ws.append([filter_summary])
            ws["A2"].font = Font(italic=True, size=9, color="475569")
            ws.append([])
            ws.append(headers)
            for col_i in range(1, len(headers) + 1):
                cell = ws.cell(row=4, column=col_i)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="left", vertical="center")
            for row in rows:
                ws.append(row)
            for col in ws.columns:
                max_len = max((len(str(c.value or "")) for c in col), default=12)
                ws.column_dimensions[col[0].column_letter].width = min(46, max(14, max_len + 3))
        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        resp = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        resp["Content-Disposition"] = f'attachment; filename="{base_filename}.xlsx"'
        return resp

    if fmt == "pdf":
        buf = BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f"<b>{tenant.company_name} — HR Analytics ({section.title()})</b>", styles["Title"]),
            Paragraph(filter_summary, styles["Normal"]),
            Spacer(1, 14),
        ]
        for title, headers, rows in tables:
            elements.append(Paragraph(f"<b>{title}</b>", styles["Heading3"]))
            t_data = [headers] + (rows if rows else [["No data available for selected filters"] + [""] * (len(headers) - 1)])
            tbl = Table(t_data, repeatRows=1)
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#122D42")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            elements.append(tbl)
            elements.append(Spacer(1, 12))
        doc.build(elements)
        resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{base_filename}.pdf"'
        return resp

    # Default: CSV
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{base_filename}.csv"'
    resp.write("\ufeff")
    writer = csv.writer(resp)
    writer.writerow([f"{tenant.company_name} — HR Analytics ({section.title()})"])
    writer.writerow([filter_summary])
    writer.writerow([])
    for title, headers, rows in tables:
        writer.writerow([title])
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)
        writer.writerow([])
    return resp
