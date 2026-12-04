import os
import sys
import sqlite3
import subprocess
import platform
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QAction
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QListWidget,
    QListWidgetItem, QTextEdit, QLineEdit, QFileDialog, QMessageBox,
    QSplitter, QTreeWidget, QTreeWidgetItem, QPlainTextEdit, QScrollArea
)

APP_NAME = "NOVA"
APP_DIR = Path.home() / "Library" / "Application Support" / "NOVA"
DB_PATH = APP_DIR / "nova.sqlite3"


def ensure_storage():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                body TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        if count == 0:
            conn.execute(
                "INSERT INTO notes(title, body, updated_at) VALUES (?, ?, ?)",
                ("Welcome to NOVA", "This is your first NOVA note.\\n\\nYour notes are stored locally on this Mac.", datetime.now().isoformat(timespec="seconds"))
            )


STYLESHEET = """
QWidget {
    background: #080d17;
    color: #e6f1ff;
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif;
    font-size: 13px;
}
QMainWindow { background: #080d17; }
QFrame#TopBar, QFrame#Sidebar, QFrame#Panel {
    background: #0d1524;
    border: 1px solid #1b2a42;
    border-radius: 14px;
}
QLabel#Brand { color: #64e8ff; font-size: 23px; font-weight: 800; letter-spacing: 3px; }
QLabel#Eyebrow { color: #6e8cae; font-size: 10px; font-weight: 700; letter-spacing: 2px; }
QLabel#Hero { color: #f0f7ff; font-size: 29px; font-weight: 700; }
QLabel#Subtle { color: #8ba2c0; }
QLabel#Metric { color: #63e8ff; font-size: 22px; font-weight: 700; }
QPushButton {
    background: #14233a; color: #dcecff; border: 1px solid #263d5c;
    border-radius: 9px; padding: 10px 13px; text-align: left;
}
QPushButton:hover { background: #1b3554; border-color: #47cde9; }
QPushButton:pressed { background: #10243a; }
QPushButton#NavButton { background: transparent; border: 1px solid transparent; padding: 12px; }
QPushButton#NavButton:hover { background: #12243a; border-color: #1b3b58; }
QPushButton#NavButton:checked { background: #102b40; color: #64e8ff; border: 1px solid #24566c; }
QPushButton#Primary { background: #123d55; color: #8cf0ff; border: 1px solid #247e99; font-weight: 700; }
QPushButton#Primary:hover { background: #18516b; }
QLineEdit, QTextEdit, QPlainTextEdit, QTreeWidget, QListWidget {
    background: #090f1b; color: #dcecff; border: 1px solid #23344e;
    border-radius: 9px; padding: 9px; selection-background-color: #17506a;
}
QTreeWidget::item, QListWidget::item { padding: 7px; }
QTreeWidget::item:selected, QListWidget::item:selected { background: #123b52; color: #80efff; }
QSplitter::handle { background: #1a2a40; width: 2px; }
QScrollArea { border: none; }
"""


class NovaWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        ensure_storage()
        self.setWindowTitle("NOVA Desktop")
        self.resize(1180, 760)
        self.setMinimumSize(900, 620)
        self.current_note_id = None
        self.current_folder = Path.home()
        self.nav_buttons = {}

        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(16, 14, 16, 16)
        root_layout.setSpacing(12)

        top = QFrame()
        top.setObjectName("TopBar")
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(18, 10, 18, 10)
        brand = QLabel("NOVA")
        brand.setObjectName("Brand")
        top_layout.addWidget(brand)
        tag = QLabel("PERSONAL DESKTOP ENVIRONMENT")
        tag.setObjectName("Eyebrow")
        top_layout.addWidget(tag)
        top_layout.addStretch()
        self.clock_label = QLabel()
        self.clock_label.setObjectName("Subtle")
        self.clock_label.setText(datetime.now().strftime("%a, %d %b %Y  ·  %H:%M"))
        top_layout.addWidget(self.clock_label)
        root_layout.addWidget(top)

        body = QHBoxLayout()
        body.setSpacing(12)
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(205)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(12, 18, 12, 12)
        side_layout.setSpacing(8)
        label = QLabel("WORKSPACE")
        label.setObjectName("Eyebrow")
        side_layout.addWidget(label)
        for name, symbol, page in [
            ("Overview", "◈", 0),
            ("File Explorer", "▤", 1),
            ("Notes", "✎", 2),
            ("Terminal", ">_", 3),
            ("System", "⌘", 4),
        ]:
            btn = QPushButton(f"{symbol}   {name}")
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked=False, p=page: self.show_page(p))
            self.nav_buttons[page] = btn
            side_layout.addWidget(btn)
        side_layout.addStretch()
        side_hint = QLabel("NOVA CORE  /  v0.1.0\nLOCAL MODE • MACOS")
        side_hint.setObjectName("Eyebrow")
        side_hint.setWordWrap(True)
        side_layout.addWidget(side_hint)
        body.addWidget(sidebar)

        self.pages = QStackedWidget()
        self.pages.addWidget(self.build_home())
        self.pages.addWidget(self.build_files())
        self.pages.addWidget(self.build_notes())
        self.pages.addWidget(self.build_terminal())
        self.pages.addWidget(self.build_system())
        body.addWidget(self.pages, 1)
        root_layout.addLayout(body, 1)

        footer = QHBoxLayout()
        footer_label = QLabel("●  ALL SYSTEMS READY")
        footer_label.setStyleSheet("color:#67e8b5; font-size:11px; font-weight:700;")
        footer.addWidget(footer_label)
        footer.addStretch()
        footer_note = QLabel("Built with Python + Qt  ·  Your files stay on this Mac")
        footer_note.setObjectName("Subtle")
        footer.addWidget(footer_note)
        root_layout.addLayout(footer)
        self.setCentralWidget(root)
        self.setStyleSheet(STYLESHEET)
        self.show_page(0)

    def panel(self, title=None, subtitle=None):
        frame = QFrame()
        frame.setObjectName("Panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(18, 17, 18, 18)
        layout.setSpacing(10)
        if title:
            t = QLabel(title)
            t.setStyleSheet("font-size:16px;font-weight:700;color:#eaf6ff;")
            layout.addWidget(t)
        if subtitle:
            s = QLabel(subtitle)
            s.setObjectName("Subtle")
            s.setWordWrap(True)
            layout.addWidget(s)
        return frame, layout

    def build_home(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(14)

        eyebrow = QLabel("NOVA / HOME")
        eyebrow.setObjectName("Eyebrow")
        layout.addWidget(eyebrow)
        hero = QLabel("Your space. Your system.")
        hero.setObjectName("Hero")
        layout.addWidget(hero)
        subtitle = QLabel("A new desktop experience, running safely on top of macOS.")
        subtitle.setObjectName("Subtle")
        layout.addWidget(subtitle)

        metrics = QGridLayout()
        metrics.setSpacing(12)
        for col, (title, value, detail) in enumerate([
            ("PLATFORM", platform.system(), platform.machine()),
            ("PYTHON", platform.python_version(), "Runtime detected"),
            ("WORKSPACE", "LOCAL", "No cloud account required"),
        ]):
            card, c = self.panel()
            e = QLabel(title)
            e.setObjectName("Eyebrow")
            v = QLabel(value)
            v.setObjectName("Metric")
            d = QLabel(detail)
            d.setObjectName("Subtle")
            c.addWidget(e); c.addWidget(v); c.addWidget(d)
            metrics.addWidget(card, 0, col)
        layout.addLayout(metrics)

        quick, ql = self.panel("Quick launch", "Open a built-in NOVA tool.")
        row = QHBoxLayout()
        for label, page_num in [
            ("▤  Browse files", 1),
            ("✎  Open notes", 2),
            (">_  Terminal tools", 3),
        ]:
            b = QPushButton(label)
            b.setObjectName("Primary")
            b.clicked.connect(lambda checked=False, p=page_num: self.show_page(p))
            row.addWidget(b)
        ql.addLayout(row)
        layout.addWidget(quick)

        info, il = self.panel("First-run checklist", "NOVA v0.1 is a foundation we can expand.")
        for text in [
            "✓  Futuristic desktop shell and navigation",
            "✓  Browse folders and open files with macOS",
            "✓  Local notes saved in a small SQLite database",
            "✓  Safe built-in terminal commands and system details",
        ]:
            line = QLabel(text)
            line.setStyleSheet("color:#b7cbe2;padding:3px;")
            il.addWidget(line)
        layout.addWidget(info)
        layout.addStretch()
        return page

    def build_files(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 4, 8, 4)
        heading = QLabel("File Explorer")
        heading.setObjectName("Hero")
        layout.addWidget(heading)
        desc = QLabel("Browse real folders. NOVA does not move or delete your files.")
        desc.setObjectName("Subtle")
        layout.addWidget(desc)
        toolbar = QHBoxLayout()
        self.path_box = QLineEdit(str(self.current_folder))
        self.path_box.returnPressed.connect(self.navigate_to_path)
        toolbar.addWidget(self.path_box, 1)
        choose = QPushButton("Choose folder…")
        choose.clicked.connect(self.choose_folder)
        toolbar.addWidget(choose)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh_files)
        toolbar.addWidget(refresh)
        layout.addLayout(toolbar)
        self.file_tree = QTreeWidget()
        self.file_tree.setHeaderLabels(["Name", "Type", "Size"])
        self.file_tree.setColumnWidth(0, 430)
        self.file_tree.itemDoubleClicked.connect(self.open_file_item)
        layout.addWidget(self.file_tree, 1)
        self.refresh_files()
        return page

    def refresh_files(self):
        if not hasattr(self, "file_tree"):
            return
        raw = self.path_box.text().strip() if hasattr(self, "path_box") else str(self.current_folder)
        folder = Path(raw).expanduser()
        self.file_tree.clear()
        if not folder.exists() or not folder.is_dir():
            self.path_box.setStyleSheet("border:1px solid #b85c6b;")
            return
        self.path_box.setStyleSheet("")
        self.current_folder = folder
        try:
            entries = sorted(folder.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            for entry in entries:
                kind = "Folder" if entry.is_dir() else (entry.suffix or "File")
                try:
                    size = "" if entry.is_dir() else self.format_size(entry.stat().st_size)
                except OSError:
                    size = ""
                item = QTreeWidgetItem([("▰  " if entry.is_dir() else "   ") + entry.name, kind, size])
                item.setData(0, Qt.ItemDataRole.UserRole, str(entry))
                self.file_tree.addTopLevelItem(item)
        except PermissionError:
            QMessageBox.warning(self, "Permission denied", "macOS did not allow NOVA to read this folder.")
        self.path_box.setText(str(folder))

    @staticmethod
    def format_size(size):
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size < 1024 or unit == "TB":
                return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
            size /= 1024

    def navigate_to_path(self):
        self.refresh_files()

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose a folder", str(self.current_folder))
        if folder:
            self.path_box.setText(folder)
            self.refresh_files()

    def open_file_item(self, item, column):
        path = Path(item.data(0, Qt.ItemDataRole.UserRole))
        if path.is_dir():
            self.path_box.setText(str(path))
            self.refresh_files()
            return
        try:
            subprocess.Popen(["open", str(path)])
        except Exception as exc:
            QMessageBox.warning(self, "Could not open file", str(exc))

    def build_notes(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 4, 8, 4)
        heading = QLabel("NOVA Notes")
        heading.setObjectName("Hero")
        layout.addWidget(heading)
        desc = QLabel("Notes are stored locally in ~/Library/Application Support/NOVA.")
        desc.setObjectName("Subtle")
        layout.addWidget(desc)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.notes_list = QListWidget()
        self.notes_list.currentItemChanged.connect(self.load_selected_note)
        splitter.addWidget(self.notes_list)
        editor = QWidget()
        ed = QVBoxLayout(editor)
        self.note_title = QLineEdit()
        self.note_title.setPlaceholderText("Note title")
        self.note_body = QTextEdit()
        self.note_body.setPlaceholderText("Start writing…")
        ed.addWidget(self.note_title)
        ed.addWidget(self.note_body, 1)
        buttons = QHBoxLayout()
        new_btn = QPushButton("New note")
        new_btn.clicked.connect(self.new_note)
        save_btn = QPushButton("Save note")
        save_btn.setObjectName("Primary")
        save_btn.clicked.connect(self.save_note)
        buttons.addWidget(new_btn)
        buttons.addStretch()
        buttons.addWidget(save_btn)
        ed.addLayout(buttons)
        splitter.addWidget(editor)
        splitter.setSizes([220, 600])
        layout.addWidget(splitter, 1)
        self.reload_notes()
        return page

    def reload_notes(self, select_id=None):
        if not hasattr(self, "notes_list"):
            return
        self.notes_list.blockSignals(True)
        self.notes_list.clear()
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute("SELECT id, title, updated_at FROM notes ORDER BY updated_at DESC").fetchall()
        chosen = None
        for note_id, title, updated in rows:
            item = QListWidgetItem(title)
            item.setData(Qt.ItemDataRole.UserRole, note_id)
            item.setToolTip(updated)
            self.notes_list.addItem(item)
            if note_id == select_id:
                chosen = item
        if chosen:
            self.notes_list.setCurrentItem(chosen)
        elif self.notes_list.count():
            self.notes_list.setCurrentRow(0)
        self.notes_list.blockSignals(False)
        current = self.notes_list.currentItem()
        if current:
            self.load_selected_note(current, None)

    def load_selected_note(self, current, previous):
        if not current:
            return
        note_id = current.data(Qt.ItemDataRole.UserRole)
        with sqlite3.connect(DB_PATH) as conn:
            row = conn.execute("SELECT title, body FROM notes WHERE id=?", (note_id,)).fetchone()
        if row:
            self.current_note_id = note_id
            self.note_title.setText(row[0])
            self.note_body.setPlainText(row[1])

    def new_note(self):
        with sqlite3.connect(DB_PATH) as conn:
            cur = conn.execute(
                "INSERT INTO notes(title, body, updated_at) VALUES (?, ?, ?)",
                ("Untitled note", "", datetime.now().isoformat(timespec="seconds"))
            )
            note_id = cur.lastrowid
        self.reload_notes(note_id)
        self.note_title.setFocus()

    def save_note(self):
        if self.current_note_id is None:
            self.new_note()
        title = self.note_title.text().strip() or "Untitled note"
        body = self.note_body.toPlainText()
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "UPDATE notes SET title=?, body=?, updated_at=? WHERE id=?",
                (title, body, datetime.now().isoformat(timespec="seconds"), self.current_note_id)
            )
        self.reload_notes(self.current_note_id)
        QMessageBox.information(self, "Saved", "Your note was saved locally.")

    def build_terminal(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 4, 8, 4)
        heading = QLabel("NOVA Terminal")
        heading.setObjectName("Hero")
        layout.addWidget(heading)
        desc = QLabel("A safe starter command console. It supports built-in read-only commands; it does not execute arbitrary shell text.")
        desc.setObjectName("Subtle")
        desc.setWordWrap(True)
        layout.addWidget(desc)
        self.terminal_output = QPlainTextEdit()
        self.terminal_output.setReadOnly(True)
        self.terminal_output.setPlainText("NOVA CORE v0.1.0\\nType 'help' to see available commands.\\n")
        layout.addWidget(self.terminal_output, 1)
        command_row = QHBoxLayout()
        self.terminal_input = QLineEdit()
        self.terminal_input.setPlaceholderText("Enter a command, e.g. help")
        self.terminal_input.returnPressed.connect(self.run_safe_command)
        command_row.addWidget(QLabel("nova >"))
        command_row.addWidget(self.terminal_input, 1)
        run_btn = QPushButton("Run")
        run_btn.setObjectName("Primary")
        run_btn.clicked.connect(self.run_safe_command)
        command_row.addWidget(run_btn)
        layout.addLayout(command_row)
        return page

    def run_safe_command(self):
        command = self.terminal_input.text().strip()
        self.terminal_input.clear()
        if not command:
            return
        output = ""
        cmd = command.lower()
        if cmd == "help":
            output = "Available commands:\\n  help       Show this help\\n  date       Show local date and time\\n  pwd        Show current directory\\n  ls         List your home folder\\n  whoami     Show current account name\\n  python     Show Python version\\n  system     Show macOS and hardware details\\n  clear      Clear the console"
        elif cmd == "date":
            output = datetime.now().astimezone().strftime("%A, %d %B %Y %H:%M:%S %Z")
        elif cmd == "pwd":
            output = str(Path.home())
        elif cmd == "ls":
            try:
                output = "\\n".join(p.name + ("/" if p.is_dir() else "") for p in sorted(Path.home().iterdir(), key=lambda x: x.name.lower()))
            except Exception as exc:
                output = f"Could not list home folder: {exc}"
        elif cmd == "whoami":
            output = os.environ.get("USER", "unknown")
        elif cmd == "python":
            output = sys.version
        elif cmd == "system":
            output = f"{platform.system()} {platform.release()}\\nMachine: {platform.machine()}\\nProcessor: {platform.processor() or 'Not reported'}\\nPython: {platform.python_version()}"
        elif cmd == "clear":
            self.terminal_output.clear()
            return
        else:
            output = "Unknown command. Type 'help'.\\nFor safety, NOVA v0.1 does not run arbitrary shell commands."
        self.terminal_output.appendPlainText(f"\\nnova > {command}\\n{output}")

    def build_system(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 4, 8, 4)
        heading = QLabel("System")
        heading.setObjectName("Hero")
        layout.addWidget(heading)
        desc = QLabel("Information about the Mac running NOVA.")
        desc.setObjectName("Subtle")
        layout.addWidget(desc)
        details = [
            ("OPERATING SYSTEM", f"{platform.system()} {platform.release()}"),
            ("HARDWARE ARCHITECTURE", platform.machine()),
            ("PYTHON VERSION", platform.python_version()),
            ("USER HOME", str(Path.home())),
            ("NOVA DATA DIRECTORY", str(APP_DIR)),
            ("DATABASE", str(DB_PATH)),
        ]
        for title, value in details:
            card, cl = self.panel()
            e = QLabel(title); e.setObjectName("Eyebrow")
            v = QLabel(value); v.setWordWrap(True)
            v.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            cl.addWidget(e); cl.addWidget(v)
            layout.addWidget(card)
        layout.addStretch()
        return page

    def show_page(self, index):
        self.pages.setCurrentIndex(index)
        for page, button in self.nav_buttons.items():
            button.setChecked(page == index)
        if index == 1:
            self.refresh_files()
        elif index == 2:
            self.reload_notes()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setFont(QFont("Helvetica Neue", 10))
    window = NovaWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
