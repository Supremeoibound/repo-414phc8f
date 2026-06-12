"""GitHub Account Manager - Desktop Application Entry Point."""

import sys

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

from github_manager.ui.main_window import MainWindow


def main():
    """Launch the GitHub Account Manager application."""
    # Enable High DPI scaling
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("GitHub Account Manager")
    app.setOrganizationName("GitHubManager")

    # Apply stylesheet
    app.setStyleSheet("""
        QMainWindow {
            background-color: #f6f8fa;
        }
        QTableWidget {
            background-color: white;
            border: 1px solid #e1e4e8;
            border-radius: 4px;
            gridline-color: #e1e4e8;
        }
        QTableWidget::item {
            padding: 8px;
        }
        QTableWidget::item:selected {
            background-color: #0366d6;
            color: white;
        }
        QHeaderView::section {
            background-color: #f6f8fa;
            border: 1px solid #e1e4e8;
            padding: 8px;
            font-weight: bold;
        }
        QPushButton {
            border: none;
            border-radius: 4px;
            padding: 6px 12px;
            font-size: 13px;
        }
        QPushButton:hover {
            opacity: 0.8;
        }
        QComboBox {
            padding: 5px;
            border: 1px solid #e1e4e8;
            border-radius: 4px;
        }
    """)

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
