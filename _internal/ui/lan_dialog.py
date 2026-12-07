# -*- coding: utf-8 -*-
"""
LAN Database Discovery & Connection Dialog.
Allows users to auto-discover shared geFonct HTTP LAN hosts,
connect directly by IP address, browse a .db file manually, or switch to local.
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMessageBox, QFileDialog, QLineEdit,
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal

from ui.widgets import ActionButton
import database as db
import lan_sync


class _LanScanThread(QThread):
    finished_scan = pyqtSignal(list)

    def run(self):
        hosts = lan_sync.discover_lan_databases(timeout=1.8)
        self.finished_scan.emit(hosts)


class LanDiscoveryDialog(QDialog):
    """Dialog for discovering and connecting to a shared geFonct host on the LAN."""

    def __init__(self, parent=None, allow_local_switch=True):
        super().__init__(parent)
        self.allow_local_switch = allow_local_switch
        self.selected_mode = None
        self.selected_path = ""
        self._scan_thread = None
        self._hosts = []

        self.setWindowTitle("البحث والربط بقاعدة البيانات عبر الشبكة المحلية")
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumSize(580, 440)
        self._build_ui()
        self._start_scan()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel("🌐 البحث عن قاعدة بيانات geFonct في الشبكة المحلية")
        title.setStyleSheet("font-size: 17px; font-weight: bold; color: #0f172a;")
        layout.addWidget(title)

        hint = QLabel(
            "تأكد من تفعيل «مشاركة قاعدتي على الشبكة» في إعدادات الجهاز الرئيسي. "
            "يمكنك اختيار الجهاز المكتشف تلقائياً أو إدخال عنوان IP الخاص به مباشرة."
        )
        hint.setStyleSheet("font-size: 13px; color: #475569;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        # Direct IP connection row
        ip_row = QHBoxLayout()
        self.ip_input = QLineEdit()
        self.ip_input.setPlaceholderText("أدخل عنوان IP للجهاز الرئيسي مباشرة (مثال: 192.168.1.10)")
        self.ip_input.setStyleSheet(
            "padding: 7px 10px; border: 1.5px solid #cbd5e1; border-radius: 6px; font-size: 13px;"
        )
        ip_row.addWidget(self.ip_input, 1)
        ip_btn = ActionButton("اتصال بـ IP", "link", "success")
        ip_btn.clicked.connect(self._connect_by_ip)
        ip_row.addWidget(ip_btn)
        layout.addLayout(ip_row)

        top_row = QHBoxLayout()
        self.scan_btn = ActionButton("إعادة البحث في الشبكة", "search", "primary")
        self.scan_btn.clicked.connect(self._start_scan)
        top_row.addWidget(self.scan_btn)

        self.status_label = QLabel("⏳ جاري البحث في الشبكة المحلية...")
        self.status_label.setStyleSheet("font-size: 13px; color: #1d4ed8; font-weight: bold;")
        top_row.addWidget(self.status_label)
        top_row.addStretch()
        layout.addLayout(top_row)

        self.hosts_list = QListWidget()
        self.hosts_list.setLayoutDirection(Qt.RightToLeft)
        self.hosts_list.setStyleSheet("""
            QListWidget {
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                background: #f8fafc;
                padding: 6px;
                font-size: 14px;
            }
            QListWidget::item {
                padding: 10px 12px;
                border-radius: 6px;
                margin-bottom: 4px;
                background: #ffffff;
                border: 1px solid #e2e8f0;
            }
            QListWidget::item:selected {
                background: #eff6ff;
                border: 1px solid #3b82f6;
                color: #1e3a8a;
            }
        """)
        self.hosts_list.itemDoubleClicked.connect(lambda _: self._connect_selected())
        layout.addWidget(self.hosts_list, 1)

        btn_row = QHBoxLayout()
        self.connect_btn = ActionButton("ربط بالقاعدة المختارة", "link", "success")
        self.connect_btn.setEnabled(False)
        self.connect_btn.clicked.connect(self._connect_selected)
        btn_row.addWidget(self.connect_btn)

        browse_btn = ActionButton("استعراض ملف .db...", "folder_open", "outline")
        browse_btn.clicked.connect(self._browse_manual)
        btn_row.addWidget(browse_btn)

        if self.allow_local_switch:
            local_btn = ActionButton("القاعدة المحلية", "home", "outline")
            local_btn.clicked.connect(self._use_local)
            btn_row.addWidget(local_btn)

        cancel_btn = ActionButton("إلغاء", "close", "outline")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.hosts_list.currentRowChanged.connect(
            lambda row: self.connect_btn.setEnabled(0 <= row < len(self._hosts))
        )

    def _start_scan(self):
        if self._scan_thread and self._scan_thread.isRunning():
            return
        self.hosts_list.clear()
        self._hosts = []
        self.connect_btn.setEnabled(False)
        self.scan_btn.setEnabled(False)
        self.status_label.setText("⏳ جاري البحث في الشبكة المحلية...")
        self.status_label.setStyleSheet("font-size: 13px; color: #1d4ed8; font-weight: bold;")

        self._scan_thread = _LanScanThread(self)
        self._scan_thread.finished_scan.connect(self._on_scan_finished)
        self._scan_thread.start()

    def _on_scan_finished(self, hosts):
        self.scan_btn.setEnabled(True)
        self._hosts = hosts or []
        self.hosts_list.clear()

        if not self._hosts:
            self.status_label.setText("لم يتم العثور على أجهزة مشارِكة تلقائياً (أدخل IP أعلاه).")
            self.status_label.setStyleSheet("font-size: 13px; color: #b45309; font-weight: bold;")
            return

        self.status_label.setText(f"✅ تم العثور على {len(self._hosts)} جهاز(أجهزة) على الشبكة.")
        self.status_label.setStyleSheet("font-size: 13px; color: #15803d; font-weight: bold;")

        for h in self._hosts:
            school = h.get("school_name") or "مؤسسة تعليمية"
            pc = h.get("pc_name") or ""
            ip = h.get("ip") or ""
            sy = h.get("school_year") or ""
            url = h.get("http_url") or h.get("reachable_path") or ""
            text = f"🏫 {school}  |  الجهاز: {pc} ({ip})"
            if sy:
                text += f"  |  السنة: {sy}"
            text += f"\n🔗 {url}"
            self.hosts_list.addItem(QListWidgetItem(text))

        if self._hosts:
            self.hosts_list.setCurrentRow(0)

    def _connect_http_url(self, url):
        ok, msg, base_url = lan_sync.probe_http_host(url)
        if not ok:
            QMessageBox.warning(self, "تعذر الاتصال", msg)
            return

        cfg = db.load_db_config()
        cfg["mode"] = "http"
        cfg["network_url"] = base_url
        db.save_db_config(cfg)
        db.reload_db_path()
        lan_sync.stop_beacon()
        db.init_db()

        self.selected_mode = "http"
        self.selected_path = base_url
        self.accept()

    def _connect_by_ip(self):
        self._connect_http_url(self.ip_input.text().strip())

    def _apply_file_path(self, path):
        ok, msg = lan_sync.test_db_connection(path)
        if not ok:
            QMessageBox.warning(self, "تعذر الاتصال", msg)
            return

        cfg = db.load_db_config()
        cfg["mode"] = "network"
        cfg["network_path"] = path
        db.save_db_config(cfg)
        db.reload_db_path()
        db.init_db()
        lan_sync.stop_beacon()

        self.selected_mode = "network"
        self.selected_path = path
        self.accept()

    def _connect_selected(self):
        row = self.hosts_list.currentRow()
        if not (0 <= row < len(self._hosts)):
            return
        host = self._hosts[row]
        url = host.get("http_url") or host.get("reachable_path") or ""
        if url.startswith("http"):
            self._connect_http_url(url)
        else:
            self._apply_file_path(url)

    def _browse_manual(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "اختر ملف قاعدة البيانات (geFonct.db) من الشبكة أو الجهاز",
            "",
            "SQLite Database (*.db);;All Files (*)",
        )
        if path:
            self._apply_file_path(path)

    def _use_local(self):
        cfg = db.load_db_config()
        cfg["mode"] = "local"
        db.save_db_config(cfg)
        db.reload_db_path()
        db.init_db()
        lan_sync.start_beacon_if_enabled()

        self.selected_mode = "local"
        self.selected_path = db.DB_PATH
        self.accept()
