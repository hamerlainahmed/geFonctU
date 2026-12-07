# -*- coding: utf-8 -*-
"""
Settings Page — Clean Card UI with institution information and code.
"""

import sys
import os
import subprocess

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QMessageBox, QLabel,
    QGridLayout, QFrame, QGraphicsDropShadowEffect, QApplication,
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QColor

from ui.widgets import (
    ArabicLineEdit, ArabicComboBox, ActionButton, ArabicFormLayout,
    ScrollablePageWidget, Card
)
from ui.icons import get_icon, ICON_COLORS
import database as db
import archive_manager
import lan_sync


class SettingsPage(ScrollablePageWidget):
    """Application settings page built on top of ScrollablePageWidget."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self._load_settings()

    def _build_ui(self):
        # We use self.layout from ScrollablePageWidget
        self.layout.setSpacing(24)
        self.layout.setContentsMargins(40, 40, 40, 40)
        
        # Page Title with icon
        title_row = QHBoxLayout()
        title_icon = QLabel()
        title_icon.setPixmap(get_icon("settings", color="#3b82f6").pixmap(28, 28))
        title_icon.setFixedSize(32, 32)
        title_icon.setStyleSheet("background: transparent;")
        title_row.addWidget(title_icon)
        
        title = QLabel("إعدادات النظام")
        title.setStyleSheet("font-size: 28px; font-weight: bold; color: #0f172a; margin-bottom: 8px;")
        title_row.addWidget(title)
        title_row.addStretch()
        self.layout.addLayout(title_row)

        # ── School Info Card ──
        school_card = Card()
        school_layout = QVBoxLayout(school_card)
        school_layout.setSpacing(16)
        
        school_header = QHBoxLayout()
        school_icon = QLabel()
        school_icon.setPixmap(get_icon("institution", color="#3b82f6").pixmap(22, 22))
        school_icon.setFixedSize(24, 24)
        school_icon.setStyleSheet("background: transparent;")
        school_header.addWidget(school_icon)
        
        school_title = QLabel("معلومات المؤسسة")
        school_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1e293b;")
        school_header.addWidget(school_title)
        school_header.addStretch()
        school_layout.addLayout(school_header)
        
        school_form = ArabicFormLayout()
        
        self.school_name_input = ArabicLineEdit("اسم المؤسسة التعليمية")
        school_form.addRow("اسم المؤسسة:", self.school_name_input)

        self.school_stage_combo = ArabicComboBox()
        self.school_stage_combo.addItems(["متوسط", "إبتدائي", "ثانوي"])
        school_form.addRow("الطور:", self.school_stage_combo)
        
        self.school_code_input = ArabicLineEdit("رمز المؤسسة (مثل: 123456)")
        school_form.addRow("رمز المؤسسة أو المأمن:", self.school_code_input)

        self.school_address_input = ArabicLineEdit("عنوان المؤسسة")
        school_form.addRow("البلدية:", self.school_address_input)

        self.wilaya_input = ArabicLineEdit("الولاية")
        school_form.addRow("الولاية:", self.wilaya_input)



        self.director_input = ArabicLineEdit("اسم المدير(ة)")
        school_form.addRow("المدير(ة):", self.director_input)

        # Removed school_year_input completely from here

        school_layout.addLayout(school_form)
        self.layout.addWidget(school_card)

        # ── Start New Year / Archive Card ──
        new_year_card = Card()
        ny_layout = QVBoxLayout(new_year_card)
        ny_layout.setSpacing(12)
        
        lbl = QLabel("إغلاق السنة الحالية وأرشفة البيانات")
        lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #1e293b;")
        lbl.setLayoutDirection(Qt.RightToLeft)
        ny_layout.addWidget(lbl)
        
        desc = QLabel(
            "هذه العملية ستحتفظ ببيانات الموظفين، الإعدادات، وأرصدة العطل، بينما تُفرغ جداول غيابات السنة المنصرمة. "
            "نسخة كاملة من القاعدة ستحفظ في صفحة (الأرشيف) لتتمكن من طباعة شهادات سنوات سابقة."
        )
        desc.setStyleSheet("color: #64748b; font-size: 14px;")
        desc.setLayoutDirection(Qt.RightToLeft)
        desc.setWordWrap(True)
        ny_layout.addWidget(desc)
        
        ny_controls = QHBoxLayout()
        ny_controls.setSpacing(16)
        
        import datetime
        self.new_year_input = ArabicComboBox()
        self.new_year_input.setMinimumWidth(220)
        
        current_active_year = archive_manager.get_current_school_year()
        old_years = archive_manager.get_available_archive_years()
        
        cal_year = datetime.datetime.now().year
        ny_1 = f"{cal_year}/{cal_year+1}"
        ny_2 = f"{cal_year+1}/{cal_year+2}"
        
        years_set = set(old_years)
        years_set.add(current_active_year)
        years_set.add(ny_1)
        years_set.add(ny_2)
        
        sorted_years = sorted(list(years_set))
        self.new_year_input.addItems(sorted_years)
        self.new_year_input.setCurrentText(current_active_year)
        
        ny_btn = ActionButton("تطبيق السنة المحددة", "inventory_2", "primary")
        ny_btn.setMinimumWidth(180)
        ny_btn.clicked.connect(self._manage_school_year)
        
        ny_controls.addWidget(ny_btn)
        ny_controls.addWidget(self.new_year_input)
        ny_controls.addStretch()
        
        ny_layout.addLayout(ny_controls)
        self.layout.addWidget(new_year_card)

        # ── LAN Database Sharing & Network Discovery Card ──
        lan_card = Card()
        lan_layout = QVBoxLayout(lan_card)
        lan_layout.setSpacing(12)

        lan_title = QLabel("🌐 مشاركة قاعدة البيانات في الشبكة المحلية (LAN)")
        lan_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1e293b;")
        lan_title.setLayoutDirection(Qt.RightToLeft)
        lan_layout.addWidget(lan_title)

        lan_desc = QLabel(
            "يمكنك مشاركة قاعدة البيانات من الجهاز الرئيسي ليتمكن باقي الموظفين في نفس الشبكة المحلية "
            "من البحث عنها والاتصال بها تلقائياً دون إعدادات معقدة."
        )
        lan_desc.setStyleSheet("color: #64748b; font-size: 14px;")
        lan_desc.setLayoutDirection(Qt.RightToLeft)
        lan_desc.setWordWrap(True)
        lan_layout.addWidget(lan_desc)

        self.lan_status_label = QLabel("")
        self.lan_status_label.setLayoutDirection(Qt.RightToLeft)
        self.lan_status_label.setWordWrap(True)
        self.lan_status_label.setStyleSheet(
            "font-size: 13px; font-weight: bold; padding: 10px 12px; "
            "border-radius: 8px; background: #f8fafc; border: 1px solid #cbd5e1; color: #334155;"
        )
        lan_layout.addWidget(self.lan_status_label)

        lan_btns = QHBoxLayout()
        lan_btns.setSpacing(10)

        self.share_toggle_btn = ActionButton("مشاركة قاعدتي على الشبكة", "wifi_tethering", "success")
        self.share_toggle_btn.clicked.connect(self._toggle_lan_share)
        lan_btns.addWidget(self.share_toggle_btn)

        self.discover_btn = ActionButton("البحث والربط بقاعدة في الشبكة", "search", "primary")
        self.discover_btn.clicked.connect(self._open_lan_discovery)
        lan_btns.addWidget(self.discover_btn)

        self.copy_unc_btn = ActionButton("نسخ مسار الشبكة", "content_copy", "outline")
        self.copy_unc_btn.clicked.connect(self._copy_unc_path)
        lan_btns.addWidget(self.copy_unc_btn)

        self.switch_local_btn = ActionButton("العودة للقاعدة المحلية", "home", "outline")
        self.switch_local_btn.clicked.connect(self._switch_to_local_db)
        lan_btns.addWidget(self.switch_local_btn)

        lan_btns.addStretch()
        lan_layout.addLayout(lan_btns)
        self.layout.addWidget(lan_card)

        self._refresh_lan_status()

        # ── Control Buttons ──
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(16)
        
        save_btn = ActionButton("حفظ الإعدادات", "save", "primary")
        save_btn.clicked.connect(self._save_settings)
        btn_layout.addWidget(save_btn)

        reset_btn = ActionButton("إعادة تحميل", "refresh", "outline")
        reset_btn.clicked.connect(self._load_settings)
        btn_layout.addWidget(reset_btn)

        btn_layout.addStretch()
        self.layout.addLayout(btn_layout)
        self.layout.addStretch()

    def _load_settings(self):
        settings = db.get_all_settings()
        self.school_name_input.setText(settings.get("school_name", ""))
        self.school_stage_combo.setCurrentText(settings.get("school_stage", "متوسط"))
        self.school_code_input.setText(settings.get("school_code", ""))
        self.school_address_input.setText(settings.get("school_address", ""))
        self.wilaya_input.setText(settings.get("wilaya", ""))

        self.director_input.setText(settings.get("director_name", ""))


    def _save_settings(self):
        db.set_setting("school_name", self.school_name_input.text().strip())
        db.set_setting("school_stage", self.school_stage_combo.currentText().strip())
        db.set_setting("school_code", self.school_code_input.text().strip())
        db.set_setting("school_address", self.school_address_input.text().strip())
        db.set_setting("wilaya", self.wilaya_input.text().strip())

        db.set_setting("director_name", self.director_input.text().strip())
        # db.set_setting("school_year", ...) removed because it's managed via archive_manager

        QMessageBox.information(self, "نجاح", "✅ تم حفظ الإعدادات بنجاح")

    def refresh(self):
        self._load_settings()

    def _manage_school_year(self):
        selected_year = self.new_year_input.currentText().strip()
        current_year = archive_manager.get_current_school_year()
        
        if selected_year == current_year:
            QMessageBox.information(self, "تنبيه", f"السنة '{selected_year}' هي السنة النشطة حالياً.")
            return
            
        old_years = archive_manager.get_available_archive_years()
        
        try:
            selected_start = int(selected_year.split("/")[0])
            current_start = int(current_year.split("/")[0])
        except ValueError:
            QMessageBox.warning(self, "خطأ", "نسق السنة المحددة غير صالح.")
            return

        if selected_start > current_start:
            # ── Show preview of what will happen ──
            try:
                import year_transition
                preview = year_transition.preview_transition()
                preview_text = (
                    f"• عدد الموظفين: {preview['total_employees']}\n"
                    f"• الموظفون الذين لديهم نقطة حالية: {preview['employees_with_rating']}\n"
                    f"• سجلات الغيابات التي ستُحذف: {preview['absences_count']}\n"
                    f"• سجلات الاستفسارات التي ستُحذف: {preview['inquiries_count']}\n"
                )
            except Exception:
                preview_text = ""

            reply = QMessageBox.question(
                self, "فتح سنة جديدة", 
                f"هل أنت متأكد أنك تريد إغلاق السنة الحالية '{current_year}' وبدء سنة '{selected_year}'؟\n\n"
                f"{preview_text}\n"
                "• سيتم حفظ نسخة كاملة في الأرشيف\n"
                "• سيتم تفريغ سجلات الغيابات والاستفسارات\n"
                "• نقاط التقييم للسنة الحالية ستُحفظ وتظهر كنقاط السنة السابقة\n"
                "• نقاط السنة الجديدة ستكون فارغة\n\n"
                "⚠️ العملية ذرية: إما تنجح كاملة أو لا يتغير شيء.\n\n"
                "سيتم إعادة تشغيل البرنامج تلقائياً.",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                try:
                    archive_manager.start_new_school_year(selected_year)
                    QMessageBox.information(
                        self, "نجاح",
                        f"✅ تم إنشاء السنة الدراسية '{selected_year}' بنجاح!\n\n"
                        f"• نقاط التقييم للسنة '{current_year}' محفوظة\n"
                        "• نقاط السنة الجديدة فارغة وجاهزة للإدخال\n\n"
                        "سيتم إعادة تشغيل البرنامج الآن..."
                    )
                    self._restart_application()
                except Exception as e:
                    QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء أرشفة القاعدة:\n{e}")
        else:
            reply = QMessageBox.question(
                self, "استرجاع أرشيف قديم", 
                f"هل تريد إعادة فتح السنة الدراسية المعزولة '{selected_year}'؟\n\nتنبيه: سيتم أرشفة السنة الحالية تلقائياً وإحلال السنة القديمة محلها كواجهة نشطة.\n\nسيتم إعادة تشغيل البرنامج تلقائياً.",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                try:
                    archive_manager.restore_school_year(selected_year)
                    QMessageBox.information(
                        self, "نجاح",
                        "تم استرجاع السنة القديمة بنجاح.\n\n"
                        "سيتم إعادة تشغيل البرنامج الآن..."
                    )
                    self._restart_application()
                except Exception as e:
                    QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء الاسترجاع: {e}")

    def _restart_application(self):
        """إعادة تشغيل البرنامج تلقائياً لتطبيق إعدادات السنة الجديدة."""
        try:
            # Determine the executable path
            if getattr(sys, 'frozen', False):
                # Running as compiled exe (PyInstaller)
                exe_path = sys.executable
                subprocess.Popen([exe_path])
            else:
                # Running as Python script
                python = sys.executable
                script = os.path.abspath(sys.argv[0])
                subprocess.Popen([python, script])
            
            # Close the current application
            from PyQt5.QtWidgets import QApplication
            QApplication.instance().quit()
        except Exception as e:
            QMessageBox.warning(
                self, "تنبيه",
                f"تعذّر إعادة التشغيل التلقائي:\n{e}\n\n"
                "يرجى إغلاق البرنامج وإعادة تشغيله يدوياً."
            )

    # ── LAN Database Sharing & Discovery ──
    def _refresh_lan_status(self):
        cfg = db.load_db_config()
        mode = cfg.get("mode", "local")
        pc_name = lan_sync.get_pc_name()
        local_ip = lan_sync.get_local_ip()
        http_url = f"http://{local_ip}:{lan_sync.HTTP_PORT}"

        if mode == "http":
            net_url = cfg.get("network_url", "")
            self.lan_status_label.setText(
                f"🔗 متصل بقاعدة بيانات عبر الشبكة المحلية:\n{net_url}"
            )
            self.lan_status_label.setStyleSheet(
                "font-size: 13px; font-weight: bold; padding: 10px 12px; "
                "border-radius: 8px; background: #eff6ff; border: 1px solid #93c5fd; color: #1e40af;"
            )
            self.share_toggle_btn.setVisible(False)
            self.copy_unc_btn.setVisible(False)
            self.switch_local_btn.setVisible(True)
        elif mode == "network":
            net_path = cfg.get("network_path", "")
            self.lan_status_label.setText(
                f"🔗 متصل بقاعدة بيانات عبر ملف الشبكة:\n{net_path}"
            )
            self.lan_status_label.setStyleSheet(
                "font-size: 13px; font-weight: bold; padding: 10px 12px; "
                "border-radius: 8px; background: #eff6ff; border: 1px solid #93c5fd; color: #1e40af;"
            )
            self.share_toggle_btn.setVisible(False)
            self.copy_unc_btn.setVisible(False)
            self.switch_local_btn.setVisible(True)
        elif cfg.get("share_enabled"):
            self.lan_status_label.setText(
                f"🟢 المشاركة مفعّلة على الشبكة المحلية — الجهاز: {pc_name} | عنوان IP: {local_ip}\n"
                f"رابط الربط المباشر: {http_url}"
            )
            self.lan_status_label.setStyleSheet(
                "font-size: 13px; font-weight: bold; padding: 10px 12px; "
                "border-radius: 8px; background: #f0fdf4; border: 1px solid #86efac; color: #166534;"
            )
            self.share_toggle_btn.setText("🛑  إيقاف المشاركة")
            self.share_toggle_btn.setVisible(True)
            self.copy_unc_btn.setText("📋  نسخ عنوان IP")
            self.copy_unc_btn.setVisible(True)
            self.switch_local_btn.setVisible(False)
        else:
            self.lan_status_label.setText(
                f"💻 الوضع المحلي: قاعدة البيانات تعمل على هذا الجهاز فقط ({db.DB_PATH})"
            )
            self.lan_status_label.setStyleSheet(
                "font-size: 13px; font-weight: bold; padding: 10px 12px; "
                "border-radius: 8px; background: #f8fafc; border: 1px solid #cbd5e1; color: #334155;"
            )
            self.share_toggle_btn.setText("📡  مشاركة قاعدتي على الشبكة")
            self.share_toggle_btn.setVisible(True)
            self.copy_unc_btn.setVisible(False)
            self.switch_local_btn.setVisible(False)

    def _toggle_lan_share(self):
        cfg = db.load_db_config()
        share_name = cfg.get("share_name") or lan_sync.DEFAULT_SHARE_NAME

        if cfg.get("share_enabled"):
            lan_sync.stop_beacon()
            cfg["share_enabled"] = False
            db.save_db_config(cfg)
            self._refresh_lan_status()
            QMessageBox.information(self, "تم إيقاف المشاركة", "تم إيقاف مشاركة قاعدة البيانات على الشبكة المحلية.")
            return

        cfg["mode"] = "local"
        cfg["share_enabled"] = True
        cfg["share_name"] = share_name
        db.save_db_config(cfg)
        lan_sync.start_beacon(share_name)
        self._refresh_lan_status()

        http_url = f"http://{lan_sync.get_local_ip()}:{lan_sync.HTTP_PORT}"
        QMessageBox.information(
            self,
            "تمت المشاركة",
            f"✅ تم تفعيل خادم الشبكة المحلية بنجاح!\n\n"
            f"عنوان IP للجهاز الرئيسي: {lan_sync.get_local_ip()}\n"
            f"رابط الربط المباشر: {http_url}",
        )

    def _open_lan_discovery(self):
        from ui.lan_dialog import LanDiscoveryDialog
        dlg = LanDiscoveryDialog(parent=self, allow_local_switch=True)
        if dlg.exec_() == dlg.Accepted:
            self._refresh_lan_status()
            reply = QMessageBox.question(
                self,
                "تم ربط قاعدة البيانات",
                f"✅ تم الاتصال بنجاح بقاعدة البيانات:\n{dlg.selected_path}\n\n"
                "يُنصح بإعادة تشغيل البرنامج لتحديث جميع الصفحات. هل تريد إعادة التشغيل الآن؟",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            )
            if reply == QMessageBox.Yes:
                self._restart_application()
            else:
                self._load_settings()

    def _copy_unc_path(self):
        ip = lan_sync.get_local_ip()
        QApplication.clipboard().setText(ip)
        QMessageBox.information(self, "تم النسخ", f"📋 تم نسخ عنوان IP للجهاز الرئيسي:\n{ip}")

    def _switch_to_local_db(self):
        reply = QMessageBox.question(
            self,
            "العودة إلى القاعدة المحلية",
            "هل تريد فصل الاتصال بقاعدة الشبكة والعودة إلى قاعدة البيانات المحلية؟",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if reply != QMessageBox.Yes:
            return
        cfg = db.load_db_config()
        cfg["mode"] = "local"
        db.save_db_config(cfg)
        db.reload_db_path()
        db.init_db()
        lan_sync.start_beacon_if_enabled()
        self._refresh_lan_status()
        QMessageBox.information(self, "تم التبديل", "✅ تم العودة إلى قاعدة البيانات المحلية. سيتم إعادة تشغيل البرنامج.")
        self._restart_application()
