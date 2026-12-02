# -*- coding: utf-8 -*-
"""
Employee Comprehensive Report — One-click print of all inquiries and deductions
for a specific employee.
"""

from datetime import datetime
from html import escape
from PyQt5.QtWidgets import QMessageBox

import database as db
import archive_manager
from ui.print_header import _get_school_initials


def _resolve_deduction_year(row_dict, month_name, ref_date_str=None):
    """Return stored deduction_year or infer it automatically."""
    stored = row_dict.get("deduction_year", 0) or 0
    if stored > 0:
        return int(stored)
    return db.infer_deduction_year(
        month_name,
        ref_date_str or row_dict.get("created_at") or None,
    )


def build_employee_inquiries_deductions_html(emp_id):
    """Build printable RTL HTML containing all inquiries and deductions for an employee.

    Returns:
        tuple(str|None, bool): (html_content, has_records)
    """
    emp = db.get_employee(emp_id)
    if not emp:
        return None, False

    emp_d = dict(emp)
    full_name = db.get_employee_full_name(emp)
    grade = emp_d.get("grade") or "—"
    account_number = emp_d.get("account_number") or "—"
    emp_status = emp_d.get("employee_status") or "مرسم"

    settings = db.get_all_settings()
    school = db.get_formatted_school_name()
    school_code = settings.get("school_code", "")
    school_address = settings.get("school_address", "........................")
    wilaya = settings.get("wilaya", "")
    director = settings.get("director_name", "")
    school_year = archive_manager.get_current_school_year()
    school_initials = _get_school_initials(school)
    current_year = datetime.now().year
    today_str = datetime.now().strftime("%d-%m-%Y")
    code_label = "رمز المأمن" if settings.get("school_stage") == "إبتدائي" else "رمز المؤسسة"

    # ── 1. Inquiries ──
    inquiries = [dict(r) for r in db.get_inquiries_for_employee(emp_id)]

    # ── 2. Deductions (Manual + Inquiry salary/perf + Legacy sick leaves) ──
    deductions = []
    total_salary_days = 0
    perf_deductions_count = 0

    for inq in inquiries:
        dec = inq.get("director_decision") or ""
        if dec == "خصم من الراتب":
            days = inq.get("deduction_days") or 0
            total_salary_days += days
            m_name = inq.get("deduction_month") or ""
            m_year = _resolve_deduction_year(
                inq, m_name, inq.get("inquiry_date") or inq.get("created_at")
            )
            month_disp = f"{m_name} {m_year}".strip() if m_name else "—"
            deductions.append({
                "type": "غير مبرر (استفسار)",
                "days": f"{days} يوم",
                "period": month_disp,
                "date": (inq.get("inquiry_date") or "—").replace("-", "/"),
                "notes": inq.get("decision_notes") or inq.get("inquiry_type") or "—",
            })
        elif dec == "خصم من المردودية":
            perf_deductions_count += 1
            deductions.append({
                "type": "خصم من المردودية",
                "days": "—",
                "period": inq.get("deduction_quarter") or "—",
                "date": (inq.get("inquiry_date") or "—").replace("-", "/"),
                "notes": inq.get("decision_notes") or inq.get("inquiry_type") or "—",
            })

    for md in db.get_manual_deductions_for_employee(emp_id):
        md_d = dict(md)
        days = md_d.get("duration_days") or 0
        total_salary_days += days
        m_name = md_d.get("deduction_month") or ""
        m_year = _resolve_deduction_year(
            md_d, m_name, md_d.get("cert_date") or md_d.get("created_at")
        )
        month_disp = f"{m_name} {m_year}".strip() if m_name else "—"
        deductions.append({
            "type": md_d.get("deduction_type") or "اقتطاع",
            "days": f"{days} يوم",
            "period": month_disp,
            "date": (md_d.get("cert_date") or "—").replace("-", "/"),
            "notes": md_d.get("notes") or "—",
        })

    for sl in db.get_sick_leaves_for_employee(emp_id):
        sl_d = dict(sl)
        if sl_d.get("deduction_month"):
            continue
        days = sl_d.get("duration_days") or 0
        total_salary_days += days
        deductions.append({
            "type": sl_d.get("leave_type") or "عطلة مرضية",
            "days": f"{days} يوم",
            "period": (sl_d.get("start_date") or "—").replace("-", "/"),
            "date": (sl_d.get("medical_cert_date") or sl_d.get("start_date") or "—").replace("-", "/"),
            "notes": sl_d.get("doctor_name") or "—",
        })

    has_records = bool(inquiries or deductions)
    if not has_records:
        return None, False

    # Build Inquiries table HTML
    if inquiries:
        inq_rows_html = ""
        for idx, inq in enumerate(inquiries, 1):
            dec = inq.get("director_decision") or ""
            if not dec:
                dec_disp = inq.get("status") or "معلّق"
            elif dec == "خصم من الراتب":
                dec_disp = f"خصم {inq.get('deduction_days') or 0} يوم ({inq.get('deduction_month') or ''})"
            elif dec == "خصم من المردودية":
                dec_disp = f"خصم من المردودية ({inq.get('deduction_quarter') or ''})"
            else:
                dec_disp = dec

            inq_rows_html += (
                "<tr>"
                f"<td>{idx:02d}</td>"
                f"<td>{escape((inq.get('inquiry_date') or '—').replace('-', '/'))}</td>"
                f"<td>{escape(inq.get('inquiry_type') or '—')}</td>"
                f"<td style='text-align:right;padding:4px 6px;'>{escape(inq.get('details') or '—')}</td>"
                f"<td>{escape(inq.get('status') or '—')}</td>"
                f"<td style='font-weight:bold;'>{escape(dec_disp)}</td>"
                "</tr>"
            )
    else:
        inq_rows_html = (
            "<tr><td colspan='6' style='padding:10px;color:#64748b;'>"
            "لا توجد استفسارات مسجلة لهذا الموظف."
            "</td></tr>"
        )

    # Build Deductions table HTML
    if deductions:
        ded_rows_html = ""
        for idx, ded in enumerate(deductions, 1):
            ded_rows_html += (
                "<tr>"
                f"<td>{idx:02d}</td>"
                f"<td style='font-weight:bold;'>{escape(ded['type'])}</td>"
                f"<td style='font-weight:bold;'>{escape(ded['days'])}</td>"
                f"<td>{escape(ded['period'])}</td>"
                f"<td>{escape(ded['date'])}</td>"
                f"<td style='text-align:right;padding:4px 6px;'>{escape(ded['notes'])}</td>"
                "</tr>"
            )
    else:
        ded_rows_html = (
            "<tr><td colspan='6' style='padding:10px;color:#64748b;'>"
            "لا توجد اقتطاعات مسجلة لهذا الموظف."
            "</td></tr>"
        )

    html = f"""
    <html dir="rtl">
    <head>
        <style>
            body {{
                font-family: 'Amiri', 'Traditional Arabic', serif;
                margin: 0;
                padding: 0;
                color: #111827;
            }}
            table {{ border-collapse: collapse; width: 100%; }}
            .data-table th, .data-table td {{
                border: 1px solid #333;
                padding: 4px 5px;
                text-align: center;
                font-size: 15px;
            }}
            .data-table th {{
                background-color: #f1f5f9;
                font-weight: bold;
            }}
            .section-title {{
                font-size: 18px;
                font-weight: bold;
                margin: 14px 0 6px 0;
                color: #0f172a;
                border-bottom: 2px solid #334155;
                padding-bottom: 3px;
            }}
            .info-box {{
                border: 1px solid #333;
                background-color: #f8fafc;
                padding: 8px 12px;
                margin: 10px 0;
                font-size: 16px;
            }}
            .summary-box {{
                border: 1px solid #333;
                background-color: #f8fafc;
                padding: 6px 12px;
                margin-top: 10px;
                font-size: 15px;
                font-weight: bold;
            }}
        </style>
    </head>
    <body dir="rtl">
        <div style="text-align:center;font-weight:bold;font-size:21px;margin-bottom:12px;">
            <div>الجمهورية الجزائرية الديمقراطية الشعبية</div>
            <div>وزارة التربية الوطنية</div>
        </div>

        <table style="font-weight:bold;font-size:17px;margin-bottom:8px;">
            <tr>
                <td style="text-align:right;">مديرية التربية لولاية {escape(wilaya)}</td>
                <td style="text-align:left;">السنة الدراسية: {escape(school_year)}</td>
            </tr>
            <tr>
                <td style="text-align:right;">{escape(school)} - {escape(school_address)}</td>
                <td style="text-align:left;">{escape(code_label)}: {escape(school_code)}</td>
            </tr>
            <tr>
                <td colspan="2" dir="rtl" style="text-align:right;">
                    <span>الرقم:..........&rlm;/&rlm; {escape(school_initials)}&rlm;/&rlm; {current_year}</span>
                </td>
            </tr>
        </table>

        <div style="text-align:center;margin:10px 0;">
            <div style="font-size:22px;font-weight:bold;">كشف شامل للاستفسارات والاقتطاعات الفردي</div>
        </div>

        <table class="info-box">
            <tr>
                <td style="width:50%;padding:2px 6px;"><b>الاسم واللقب:</b> {escape(full_name)}</td>
                <td style="width:50%;padding:2px 6px;"><b>الرتبة:</b> {escape(grade)}</td>
            </tr>
            <tr>
                <td style="padding:2px 6px;"><b>رقم الحساب:</b> {escape(account_number)}</td>
                <td style="padding:2px 6px;"><b>الوضعية:</b> {escape(emp_status)}</td>
            </tr>
        </table>

        <div class="section-title">أولاً: سجل الاستفسارات ({len(inquiries)})</div>
        <table class="data-table">
            <tr>
                <th style="width:6%;">الرقم</th>
                <th style="width:13%;">التاريخ</th>
                <th style="width:15%;">نوع الاستفسار</th>
                <th style="width:30%;">التفاصيل / السبب</th>
                <th style="width:12%;">الحالة</th>
                <th style="width:24%;">قرار المدير</th>
            </tr>
            {inq_rows_html}
        </table>

        <div class="section-title">ثانياً: سجل الاقتطاعات ({len(deductions)})</div>
        <table class="data-table">
            <tr>
                <th style="width:6%;">الرقم</th>
                <th style="width:20%;">نوع الاقتطاع</th>
                <th style="width:12%;">المدة</th>
                <th style="width:18%;">الشهر / الثلاثي</th>
                <th style="width:14%;">التاريخ</th>
                <th style="width:30%;">ملاحظات / السبب</th>
            </tr>
            {ded_rows_html}
        </table>

        <table class="summary-box">
            <tr>
                <td style="width:34%;">إجمالي الاستفسارات: {len(inquiries)}</td>
                <td style="width:33%;">إجمالي أيام الاقتطاع: {total_salary_days} يوم</td>
                <td style="width:33%;">خصومات المردودية: {perf_deductions_count}</td>
            </tr>
        </table>

        <table style="margin-top:22px;font-size:18px;font-weight:bold;">
            <tr>
                <td style="width:60%;"></td>
                <td style="width:40%;text-align:center;">{escape(school_address)} في {today_str}</td>
            </tr>
            <tr>
                <td></td>
                <td style="text-align:center;padding-top:6px;">المدير</td>
            </tr>
            <tr>
                <td></td>
                <td style="text-align:center;padding-top:18px;">{escape(director)}</td>
            </tr>
        </table>
    </body>
    </html>
    """
    return html, True


def print_employee_inquiries_and_deductions(emp_id, parent=None):
    """Generate and open print preview for all inquiries & deductions of an employee."""
    html, has_records = build_employee_inquiries_deductions_html(emp_id)
    if not has_records:
        QMessageBox.information(
            parent,
            "تنبيه",
            "لا توجد استفسارات أو اقتطاعات مسجلة لهذا الموظف.",
        )
        return

    from pdf_generator_v2 import AdvancedPdfPreviewDialog
    dialog = AdvancedPdfPreviewDialog(html_content=html, parent=parent)
    dialog.exec_()
