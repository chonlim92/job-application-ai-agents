"""
QSS stylesheet for the application — modern dark-accented professional theme.
"""

MAIN_STYLESHEET = """
/* ── Global ─────────────────────────────────────────── */
* {
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
}

QMainWindow {
    background-color: #f0f2f5;
}

QToolTip {
    background-color: #1e293b;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 4px;
    padding: 6px 10px;
    font-size: 9pt;
}

/* ── Menu Bar ───────────────────────────────────────── */
QMenuBar {
    background-color: #1e293b;
    color: #e2e8f0;
    padding: 2px 0;
    font-size: 10pt;
}

QMenuBar::item {
    padding: 6px 14px;
    border-radius: 4px;
}

QMenuBar::item:selected {
    background-color: #334155;
}

QMenu {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 4px 0;
}

QMenu::item {
    padding: 8px 32px 8px 16px;
    font-size: 10pt;
}

QMenu::item:selected {
    background-color: #eff6ff;
    color: #1d4ed8;
}

QMenu::separator {
    height: 1px;
    background: #e2e8f0;
    margin: 4px 12px;
}

/* ── Tab Widget ─────────────────────────────────────── */
QTabWidget::pane {
    border: none;
    background: #ffffff;
    border-radius: 8px;
    margin-top: -1px;
}

QTabBar {
    qproperty-drawBase: 0;
}

QTabBar::tab {
    background: transparent;
    color: #64748b;
    padding: 10px 24px;
    margin-right: 4px;
    border: none;
    border-bottom: 3px solid transparent;
    font-size: 10pt;
    font-weight: 500;
}

QTabBar::tab:selected {
    color: #1d4ed8;
    border-bottom: 3px solid #1d4ed8;
    font-weight: 600;
}

QTabBar::tab:hover:!selected {
    color: #334155;
    border-bottom: 3px solid #cbd5e1;
}

/* ── Tables ─────────────────────────────────────────── */
QTableView {
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    gridline-color: #f1f5f9;
    selection-background-color: #dbeafe;
    selection-color: #1e293b;
    font-size: 9pt;
    alternate-background-color: #f8fafc;
    background-color: #ffffff;
    outline: none;
}

QTableView::item {
    padding: 6px 10px;
    border-bottom: 1px solid #f1f5f9;
}

QTableView::item:hover {
    background-color: #eff6ff;
}

QHeaderView::section {
    background: #f8fafc;
    padding: 8px 10px;
    border: none;
    border-bottom: 2px solid #e2e8f0;
    font-weight: 600;
    font-size: 9pt;
    color: #475569;
}

QHeaderView::section:hover {
    background: #f1f5f9;
    color: #1e293b;
}

/* ── Primary Buttons ────────────────────────────────── */
QPushButton {
    background-color: #1d4ed8;
    color: white;
    border: none;
    padding: 8px 20px;
    border-radius: 6px;
    font-size: 10pt;
    font-weight: 500;
    min-height: 20px;
}

QPushButton:hover {
    background-color: #1e40af;
}

QPushButton:pressed {
    background-color: #1e3a8a;
}

QPushButton:disabled {
    background-color: #cbd5e1;
    color: #94a3b8;
}

QPushButton[flat="true"] {
    background-color: transparent;
    color: #1d4ed8;
    font-weight: 500;
}

QPushButton[flat="true"]:hover {
    background-color: #eff6ff;
}

QPushButton#dangerButton {
    background-color: #dc2626;
}

QPushButton#dangerButton:hover {
    background-color: #b91c1c;
}

QPushButton#dangerButton:pressed {
    background-color: #991b1b;
}

QPushButton#secondaryButton {
    background-color: #ffffff;
    color: #334155;
    border: 1px solid #d1d5db;
}

QPushButton#secondaryButton:hover {
    background-color: #f8fafc;
    border-color: #94a3b8;
}

QPushButton#successButton {
    background-color: #059669;
}

QPushButton#successButton:hover {
    background-color: #047857;
}

/* ── Input Fields ───────────────────────────────────── */
QLineEdit, QTextEdit, QPlainTextEdit {
    border: 1px solid #d1d5db;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 10pt;
    background: #ffffff;
    color: #1e293b;
    selection-background-color: #bfdbfe;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 2px solid #1d4ed8;
    padding: 7px 11px;
}

QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover {
    border-color: #94a3b8;
}

QComboBox {
    border: 1px solid #d1d5db;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 10pt;
    background: #ffffff;
    color: #1e293b;
    min-height: 20px;
}

QComboBox:hover {
    border-color: #94a3b8;
}

QComboBox:focus {
    border: 2px solid #1d4ed8;
    padding: 7px 11px;
}

QComboBox::drop-down {
    border: none;
    width: 28px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #64748b;
    margin-right: 8px;
}

QComboBox QAbstractItemView {
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    background: #ffffff;
    selection-background-color: #eff6ff;
    selection-color: #1d4ed8;
    padding: 4px;
    outline: none;
}

QSpinBox, QDoubleSpinBox {
    border: 1px solid #d1d5db;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 10pt;
    background: #ffffff;
    color: #1e293b;
}

QSpinBox:focus, QDoubleSpinBox:focus {
    border: 2px solid #1d4ed8;
    padding: 7px 11px;
}

/* ── Group Boxes ────────────────────────────────────── */
QGroupBox {
    font-weight: 600;
    font-size: 10pt;
    color: #334155;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    margin-top: 16px;
    padding: 20px 12px 12px 12px;
    background: #ffffff;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 8px;
    color: #1e293b;
}

/* ── Progress Bar ───────────────────────────────────── */
QProgressBar {
    border: none;
    border-radius: 6px;
    text-align: center;
    font-size: 8pt;
    font-weight: 500;
    background-color: #e2e8f0;
    color: #475569;
    min-height: 14px;
    max-height: 14px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #1d4ed8, stop:1 #3b82f6);
    border-radius: 6px;
}

/* ── Splitter ───────────────────────────────────────── */
QSplitter::handle {
    background: #e2e8f0;
    margin: 1px;
}

QSplitter::handle:horizontal {
    width: 3px;
}

QSplitter::handle:vertical {
    height: 3px;
}

QSplitter::handle:hover {
    background: #94a3b8;
}

/* ── Scroll Bars ────────────────────────────────────── */
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 0;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background: #cbd5e1;
    border-radius: 5px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background: #94a3b8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 0;
    border-radius: 5px;
}

QScrollBar::handle:horizontal {
    background: #cbd5e1;
    border-radius: 5px;
    min-width: 30px;
}

QScrollBar::handle:horizontal:hover {
    background: #94a3b8;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}

/* ── Status Bar ─────────────────────────────────────── */
QStatusBar {
    background: #1e293b;
    color: #cbd5e1;
    border: none;
    font-size: 9pt;
    padding: 4px 8px;
}

QStatusBar::item {
    border: none;
}

/* ── Checkboxes & Radio Buttons ─────────────────────── */
QCheckBox {
    spacing: 8px;
    font-size: 10pt;
    color: #334155;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border: 2px solid #cbd5e1;
    border-radius: 4px;
    background: #ffffff;
}

QCheckBox::indicator:checked {
    background: #1d4ed8;
    border-color: #1d4ed8;
}

QCheckBox::indicator:hover {
    border-color: #94a3b8;
}

QRadioButton {
    spacing: 8px;
    font-size: 10pt;
    color: #334155;
}

QRadioButton::indicator {
    width: 18px;
    height: 18px;
    border: 2px solid #cbd5e1;
    border-radius: 10px;
    background: #ffffff;
}

QRadioButton::indicator:checked {
    background: #1d4ed8;
    border-color: #1d4ed8;
}

/* ── Labels ─────────────────────────────────────────── */
QLabel {
    color: #334155;
    font-size: 10pt;
}

QLabel#sectionTitle {
    font-size: 14pt;
    font-weight: 700;
    color: #0f172a;
    padding: 6px 0;
    letter-spacing: -0.3px;
}

QLabel#subtitleLabel {
    font-size: 10pt;
    font-weight: 500;
    color: #475569;
}

QLabel#cardTitle {
    font-size: 11pt;
    font-weight: 600;
    color: #1e293b;
}

QLabel#visaGreen {
    color: #059669;
    font-weight: 600;
    font-size: 10pt;
}

QLabel#visaYellow {
    color: #d97706;
    font-weight: 600;
    font-size: 10pt;
}

QLabel#visaRed {
    color: #dc2626;
    font-weight: 600;
    font-size: 10pt;
}

/* ── Dialogs ────────────────────────────────────────── */
QDialog {
    background-color: #f0f2f5;
}

QDialogButtonBox QPushButton {
    min-width: 90px;
}

/* ── List Widget ────────────────────────────────────── */
QListWidget {
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    background: #ffffff;
    outline: none;
    font-size: 13px;
}

QListWidget::item {
    padding: 8px 12px;
    border-bottom: 1px solid #f1f5f9;
}

QListWidget::item:selected {
    background-color: #dbeafe;
    color: #1e293b;
}

QListWidget::item:hover:!selected {
    background-color: #f8fafc;
}

/* ── Frame Cards ────────────────────────────────────── */
QFrame#card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 16px;
}

QFrame#card:hover {
    border-color: #cbd5e1;
}

/* ── Separators ─────────────────────────────────────── */
QFrame[frameShape="4"],
QFrame[frameShape="5"] {
    color: #e2e8f0;
    max-height: 1px;
}
"""
