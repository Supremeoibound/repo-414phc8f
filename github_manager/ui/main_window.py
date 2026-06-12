"""Main window for GitHub Account Manager."""

import asyncio
import threading
from datetime import datetime
from typing import Optional

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QPushButton, QTextEdit,
    QLabel, QFileDialog, QMessageBox, QDialog, QLineEdit,
    QFormLayout, QDialogButtonBox, QComboBox, QGroupBox,
    QHeaderView, QSplitter, QTabWidget, QProgressBar,
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from github_manager.core.account import Account, AccountManager
from github_manager.core.two_factor import TwoFactorAuth
from github_manager.core.github_automation import GitHubAutomation


class WorkerThread(QThread):
    """Worker thread for async operations."""

    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(str, bool, str)  # email, success, message

    def __init__(self, task_type: str, account: Account, two_factor: TwoFactorAuth,
                 new_password: str = "", headless: bool = True):
        super().__init__()
        self.task_type = task_type
        self.account = account
        self.two_factor = two_factor
        self.new_password = new_password
        self.headless = headless

    def run(self):
        """Execute the task."""
        automation = GitHubAutomation(two_factor=self.two_factor, headless=self.headless)
        automation.set_log_callback(lambda msg: self.log_signal.emit(msg))

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            if self.task_type == "login":
                success, message = loop.run_until_complete(automation.login(self.account))
            elif self.task_type == "change_password":
                success, message = loop.run_until_complete(
                    automation.change_password(self.account, self.new_password)
                )
            else:
                success, message = False, "未知任务类型"

            self.finished_signal.emit(self.account.email, success, message)
        except Exception as e:
            self.finished_signal.emit(self.account.email, False, str(e))
        finally:
            loop.close()


class ImportDialog(QDialog):
    """Dialog for importing accounts."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("批量导入账号")
        self.setMinimumSize(500, 400)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Format hint
        hint_label = QLabel("格式: 账号----密码----16位2FA密钥（每行一个账号）")
        hint_label.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(hint_label)

        # Text input
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText(
            "示例:\nexample@gmail.com----MyPassword123----ABCDEFGHIJKLMNOP\n"
            "another@gmail.com----Pass456----QRSTUVWXYZ234567"
        )
        layout.addWidget(self.text_edit)

        # Buttons
        btn_layout = QHBoxLayout()

        file_btn = QPushButton("从文件导入")
        file_btn.clicked.connect(self._import_from_file)
        btn_layout.addWidget(file_btn)

        btn_layout.addStretch()

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        import_btn = QPushButton("导入")
        import_btn.setStyleSheet("background-color: #28a745; color: white; padding: 5px 20px;")
        import_btn.clicked.connect(self.accept)
        btn_layout.addWidget(import_btn)

        layout.addLayout(btn_layout)

    def _import_from_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择账号文件", "", "文本文件 (*.txt);;所有文件 (*)"
        )
        if file_path:
            with open(file_path, "r", encoding="utf-8") as f:
                self.text_edit.setPlainText(f.read())

    def get_text(self) -> str:
        return self.text_edit.toPlainText()


class ChangePasswordDialog(QDialog):
    """Dialog for changing password."""

    def __init__(self, email: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"修改密码 - {email}")
        self.setMinimumWidth(400)
        self._setup_ui()

    def _setup_ui(self):
        layout = QFormLayout(self)

        self.new_password_input = QLineEdit()
        self.new_password_input.setEchoMode(QLineEdit.Password)
        self.new_password_input.setPlaceholderText("输入新密码")
        layout.addRow("新密码:", self.new_password_input)

        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setEchoMode(QLineEdit.Password)
        self.confirm_password_input.setPlaceholderText("确认新密码")
        layout.addRow("确认密码:", self.confirm_password_input)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _validate_and_accept(self):
        if self.new_password_input.text() != self.confirm_password_input.text():
            QMessageBox.warning(self, "错误", "两次输入的密码不一致")
            return
        if len(self.new_password_input.text()) < 8:
            QMessageBox.warning(self, "错误", "密码长度不能少于8位")
            return
        self.accept()

    def get_new_password(self) -> str:
        return self.new_password_input.text()


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("GitHub 账号管理器 v1.0")
        self.setMinimumSize(1000, 700)

        self.account_manager = AccountManager()
        self.two_factor = TwoFactorAuth(method="builtin")
        self.workers: list = []

        self._setup_ui()
        self._refresh_table()

    def _setup_ui(self):
        """Setup the main UI."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Title
        title_label = QLabel("GitHub 账号管理器")
        title_label.setFont(QFont("Arial", 18, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #333; margin: 10px;")
        main_layout.addWidget(title_label)

        # Splitter for table and log
        splitter = QSplitter(Qt.Vertical)

        # Top section: toolbar + table
        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)

        # Toolbar
        toolbar = QHBoxLayout()

        import_btn = QPushButton("批量导入")
        import_btn.setStyleSheet("background-color: #0366d6; color: white; padding: 8px 16px;")
        import_btn.clicked.connect(self._import_accounts)
        toolbar.addWidget(import_btn)

        login_btn = QPushButton("登录选中")
        login_btn.setStyleSheet("background-color: #28a745; color: white; padding: 8px 16px;")
        login_btn.clicked.connect(self._login_selected)
        toolbar.addWidget(login_btn)

        login_all_btn = QPushButton("全部登录")
        login_all_btn.setStyleSheet("background-color: #17a2b8; color: white; padding: 8px 16px;")
        login_all_btn.clicked.connect(self._login_all)
        toolbar.addWidget(login_all_btn)

        change_pw_btn = QPushButton("修改密码")
        change_pw_btn.setStyleSheet("background-color: #ffc107; color: #333; padding: 8px 16px;")
        change_pw_btn.clicked.connect(self._change_password_selected)
        toolbar.addWidget(change_pw_btn)

        get_2fa_btn = QPushButton("获取验证码")
        get_2fa_btn.setStyleSheet("background-color: #6f42c1; color: white; padding: 8px 16px;")
        get_2fa_btn.clicked.connect(self._get_2fa_code)
        toolbar.addWidget(get_2fa_btn)

        delete_btn = QPushButton("删除选中")
        delete_btn.setStyleSheet("background-color: #dc3545; color: white; padding: 8px 16px;")
        delete_btn.clicked.connect(self._delete_selected)
        toolbar.addWidget(delete_btn)

        toolbar.addStretch()

        # 2FA method selector
        method_label = QLabel("2FA方式:")
        toolbar.addWidget(method_label)
        self.method_combo = QComboBox()
        self.method_combo.addItems(["内置API", "本地TOTP"])
        self.method_combo.currentIndexChanged.connect(self._change_2fa_method)
        toolbar.addWidget(self.method_combo)

        top_layout.addLayout(toolbar)

        # Account table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["邮箱", "密码", "2FA密钥", "状态", "最后登录", "备注"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        top_layout.addWidget(self.table)

        splitter.addWidget(top_widget)

        # Bottom section: log area
        log_widget = QWidget()
        log_layout = QVBoxLayout(log_widget)
        log_layout.setContentsMargins(0, 0, 0, 0)

        log_header = QHBoxLayout()
        log_label = QLabel("操作日志")
        log_label.setFont(QFont("Arial", 12, QFont.Bold))
        log_header.addWidget(log_label)
        log_header.addStretch()

        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(lambda: self.log_area.clear())
        log_header.addWidget(clear_log_btn)
        log_layout.addLayout(log_header)

        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setMaximumHeight(200)
        self.log_area.setStyleSheet("background-color: #1e1e1e; color: #d4d4d4; font-family: Consolas;")
        log_layout.addWidget(self.log_area)

        splitter.addWidget(log_widget)
        splitter.setSizes([500, 200])

        main_layout.addWidget(splitter)

        # Status bar
        self.statusBar().showMessage("就绪")

    def _refresh_table(self):
        """Refresh the account table."""
        accounts = self.account_manager.get_all_accounts()
        self.table.setRowCount(len(accounts))

        for row, acc in enumerate(accounts):
            self.table.setItem(row, 0, QTableWidgetItem(acc.email))
            # Mask password
            masked_pw = acc.password[:2] + "****" + acc.password[-2:] if len(acc.password) > 4 else "****"
            self.table.setItem(row, 1, QTableWidgetItem(masked_pw))
            self.table.setItem(row, 2, QTableWidgetItem(acc.secret_2fa))
            self.table.setItem(row, 3, QTableWidgetItem(acc.status))
            self.table.setItem(row, 4, QTableWidgetItem(acc.last_login))
            self.table.setItem(row, 5, QTableWidgetItem(acc.notes))

        self.statusBar().showMessage(f"共 {len(accounts)} 个账号")

    def _log(self, message: str):
        """Add message to log area."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_area.append(f"[{timestamp}] {message}")

    def _import_accounts(self):
        """Open import dialog."""
        dialog = ImportDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            text = dialog.get_text()
            if text.strip():
                success, fail = self.account_manager.import_from_text(text)
                self._refresh_table()
                self._log(f"导入完成: 成功 {success} 个, 失败/重复 {fail} 个")
                QMessageBox.information(
                    self, "导入结果",
                    f"成功导入: {success} 个账号\n失败/重复: {fail} 个"
                )

    def _get_selected_accounts(self) -> list:
        """Get selected accounts from table."""
        selected_rows = set()
        for item in self.table.selectedItems():
            selected_rows.add(item.row())

        accounts = []
        all_accounts = self.account_manager.get_all_accounts()
        for row in sorted(selected_rows):
            if row < len(all_accounts):
                accounts.append(all_accounts[row])
        return accounts

    def _login_selected(self):
        """Login selected accounts."""
        accounts = self._get_selected_accounts()
        if not accounts:
            QMessageBox.warning(self, "提示", "请先选择要登录的账号")
            return
        self._start_login(accounts)

    def _login_all(self):
        """Login all accounts."""
        accounts = self.account_manager.get_all_accounts()
        if not accounts:
            QMessageBox.warning(self, "提示", "没有账号可以登录")
            return
        self._start_login(accounts)

    def _start_login(self, accounts: list):
        """Start login workers for accounts."""
        for account in accounts:
            self._log(f"开始登录: {account.email}")
            self.account_manager.update_account(account.email, status="登录中...")
            self._refresh_table()

            worker = WorkerThread("login", account, self.two_factor)
            worker.log_signal.connect(self._log)
            worker.finished_signal.connect(self._on_task_finished)
            self.workers.append(worker)
            worker.start()

    def _change_password_selected(self):
        """Change password for selected account."""
        accounts = self._get_selected_accounts()
        if not accounts:
            QMessageBox.warning(self, "提示", "请先选择要修改密码的账号")
            return
        if len(accounts) > 1:
            QMessageBox.warning(self, "提示", "请一次只选择一个账号修改密码")
            return

        account = accounts[0]
        dialog = ChangePasswordDialog(account.email, self)
        if dialog.exec_() == QDialog.Accepted:
            new_password = dialog.get_new_password()
            self._log(f"开始修改密码: {account.email}")
            self.account_manager.update_account(account.email, status="修改密码中...")
            self._refresh_table()

            worker = WorkerThread("change_password", account, self.two_factor,
                                  new_password=new_password)
            worker.log_signal.connect(self._log)
            worker.finished_signal.connect(self._on_password_changed)
            self.workers.append(worker)
            worker.start()

    def _get_2fa_code(self):
        """Get 2FA code for selected account."""
        accounts = self._get_selected_accounts()
        if not accounts:
            QMessageBox.warning(self, "提示", "请先选择账号")
            return

        for account in accounts:
            code = self.two_factor.get_code(account.secret_2fa)
            if code:
                self._log(f"[{account.email}] 验证码: {code}")
            else:
                self._log(f"[{account.email}] 获取验证码失败")

    def _delete_selected(self):
        """Delete selected accounts."""
        accounts = self._get_selected_accounts()
        if not accounts:
            QMessageBox.warning(self, "提示", "请先选择要删除的账号")
            return

        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除 {len(accounts)} 个账号吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            for account in accounts:
                self.account_manager.remove_account(account.email)
            self._refresh_table()
            self._log(f"已删除 {len(accounts)} 个账号")

    def _change_2fa_method(self, index: int):
        """Change 2FA method."""
        method = "builtin" if index == 0 else "local"
        self.two_factor = TwoFactorAuth(method=method)
        self._log(f"2FA方式切换为: {'内置API' if method == 'builtin' else '本地TOTP'}")

    def _on_task_finished(self, email: str, success: bool, message: str):
        """Handle login task completion."""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        status = "已登录" if success else "登录失败"
        self.account_manager.update_account(
            email,
            status=status,
            last_login=now if success else "",
            notes=message,
        )
        self._refresh_table()
        self._log(f"[{email}] {message}")

    def _on_password_changed(self, email: str, success: bool, message: str):
        """Handle password change completion."""
        if success:
            self.account_manager.update_account(email, status="密码已修改", notes=message)
        else:
            self.account_manager.update_account(email, status="修改失败", notes=message)
        self._refresh_table()
        self._log(f"[{email}] {message}")
