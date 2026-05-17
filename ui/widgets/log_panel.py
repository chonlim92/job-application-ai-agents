"""
Collapsible log panel with a Qt logging handler that streams messages to a QPlainTextEdit.
"""
import logging
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPlainTextEdit,
    QPushButton, QLabel, QComboBox,
)
from PyQt6.QtCore import Qt, QObject, pyqtSignal
from PyQt6.QtGui import QTextCharFormat, QColor, QFont


class _LogSignalBridge(QObject):
    """Bridge to emit log records from any thread to the GUI thread."""
    log_received = pyqtSignal(str, int)  # message, level


class QtLogHandler(logging.Handler):
    """Logging handler that emits records via a Qt signal."""

    def __init__(self, bridge: _LogSignalBridge):
        super().__init__()
        self._bridge = bridge

    def emit(self, record: logging.LogRecord):
        try:
            msg = self.format(record)
            self._bridge.log_received.emit(msg, record.levelno)
        except Exception:
            self.handleError(record)


# Level colors
_LEVEL_COLORS = {
    logging.DEBUG:    "#64748b",  # slate
    logging.INFO:     "#e2e8f0",  # light gray
    logging.WARNING:  "#facc15",  # yellow
    logging.ERROR:    "#f87171",  # red
    logging.CRITICAL: "#ef4444",  # bright red
}


class LogPanel(QWidget):
    """Collapsible log viewer panel for the main window."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._collapsed = True
        self._build_ui()
        self._setup_handler()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── Header bar ──
        header = QHBoxLayout()
        header.setContentsMargins(8, 4, 8, 4)

        self.toggle_btn = QPushButton("▲ Logs")
        self.toggle_btn.setObjectName("secondaryButton")
        self.toggle_btn.setFixedWidth(100)
        self.toggle_btn.clicked.connect(self._toggle)
        header.addWidget(self.toggle_btn)

        self.count_label = QLabel("")
        self.count_label.setObjectName("subtitleLabel")
        header.addWidget(self.count_label)

        header.addStretch()

        self.level_combo = QComboBox()
        self.level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.level_combo.setCurrentIndex(1)  # INFO
        self.level_combo.currentTextChanged.connect(self._on_level_changed)
        self.level_combo.setFixedWidth(110)
        header.addWidget(QLabel("Level:"))
        header.addWidget(self.level_combo)

        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("secondaryButton")
        clear_btn.setFixedWidth(70)
        clear_btn.clicked.connect(self._clear)
        header.addWidget(clear_btn)

        layout.addLayout(header)

        # ── Log text area ──
        self.text_area = QPlainTextEdit()
        self.text_area.setReadOnly(True)
        self.text_area.setMaximumBlockCount(5000)
        self.text_area.setFont(QFont("Consolas", 10))
        self.text_area.setStyleSheet(
            "QPlainTextEdit {"
            "  background-color: #0f172a;"
            "  color: #e2e8f0;"
            "  border: 1px solid #1e293b;"
            "  border-radius: 6px;"
            "  padding: 8px;"
            "  selection-background-color: #334155;"
            "}"
        )
        self.text_area.setVisible(False)
        self.text_area.setMinimumHeight(150)
        self.text_area.setMaximumHeight(300)
        layout.addWidget(self.text_area)

        self._warning_count = 0
        self._error_count = 0
        self._display_level = logging.INFO

    def _setup_handler(self):
        self._bridge = _LogSignalBridge()
        self._bridge.log_received.connect(self._append_log)

        self._handler = QtLogHandler(self._bridge)
        self._handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)-7s] %(name)s: %(message)s",
                              datefmt="%H:%M:%S")
        )
        logging.getLogger().addHandler(self._handler)

    def _append_log(self, message: str, level: int):
        if level >= logging.WARNING:
            self._warning_count += 1
        if level >= logging.ERROR:
            self._error_count += 1
        self._update_counts()

        if level < self._display_level:
            return

        color = _LEVEL_COLORS.get(level, "#e2e8f0")

        # Use HTML for colored output
        escaped = (message.replace("&", "&amp;")
                          .replace("<", "&lt;")
                          .replace(">", "&gt;"))
        self.text_area.appendHtml(
            f'<span style="color:{color};">{escaped}</span>'
        )

    def _update_counts(self):
        parts = []
        if self._error_count:
            parts.append(f'<span style="color:#f87171;">{self._error_count} errors</span>')
        if self._warning_count:
            parts.append(f'<span style="color:#facc15;">{self._warning_count} warnings</span>')
        if parts:
            self.count_label.setText("  ".join(parts))
        else:
            self.count_label.setText("")

    def _toggle(self):
        self._collapsed = not self._collapsed
        self.text_area.setVisible(not self._collapsed)
        self.toggle_btn.setText("▼ Logs" if self._collapsed else "▲ Logs")

    def _on_level_changed(self, level_name: str):
        self._display_level = getattr(logging, level_name, logging.INFO)

    def _clear(self):
        self.text_area.clear()
        self._warning_count = 0
        self._error_count = 0
        self._update_counts()

    def remove_handler(self):
        """Call on shutdown to cleanly remove the handler."""
        logging.getLogger().removeHandler(self._handler)
