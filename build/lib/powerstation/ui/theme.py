from PyQt6.QtGui import QColor, QPalette


def colors(theme):
    if theme == "light":
        return dict(bg="#EBF1F6", panel="#FFFFFF", edge="#C8D4E0", fg="#142538",
                    muted="#485E74", accent="#00699D", plot="#F5F8FB",
                    hover="#DDEBF6", danger="#A32535", good="#086B54", warn="#855100")
    return dict(bg="#101722", panel="#192332", edge="#304056", fg="#E8EEF5",
                muted="#A5B8CE", accent="#58CAFA", plot="#141E2B",
                hover="#26394E", danger="#F99AA4", good="#63DBB2", warn="#F2C178")


def apply_theme(window, theme):
    c = colors(theme)
    palette = QPalette()
    for role, key in (
        (QPalette.ColorRole.Window, "bg"), (QPalette.ColorRole.WindowText, "fg"),
        (QPalette.ColorRole.Base, "plot"), (QPalette.ColorRole.Text, "fg"),
        (QPalette.ColorRole.Button, "panel"), (QPalette.ColorRole.ButtonText, "fg"),
        (QPalette.ColorRole.Highlight, "accent"), (QPalette.ColorRole.HighlightedText, "bg"),
    ):
        palette.setColor(role, QColor(c[key]))
    window.setPalette(palette)
    window.setStyleSheet(f"""
        QWidget {{ color: {c['fg']}; font-family: 'Segoe UI', 'Noto Sans', 'DejaVu Sans', sans-serif; font-size: 13px; }}
        QMainWindow, QWidget#page, QScrollArea {{ background: {c['bg']}; border: 0px; }}
        QFrame[panel="true"] {{ background: {c['panel']}; border: 1px solid {c['edge']}; border-radius: 12px; }}
        QLabel[role="title"] {{ font-size: 25px; font-weight: 700; }}
        QLabel[role="section"] {{ font-size: 15px; font-weight: 700; }}
        QLabel[role="muted"] {{ color: {c['muted']}; }}
        QLabel[role="value"] {{ font-family: 'Consolas', 'DejaVu Sans Mono', monospace; font-size: 24px; font-weight: 700; }}
        QLabel[role="accent"] {{ color: {c['accent']}; font-weight: 650; }}
        QLabel[role="good"] {{ color: {c['good']}; font-weight: 700; }}
        QLabel[role="danger"] {{ color: {c['danger']}; }}
        QLabel[role="warn"] {{ color: {c['warn']}; }}
        QLabel#logoPlate {{ background: #F4F6F8; border-radius: 8px; color: #172536; padding: 4px; }}
        QPushButton, QComboBox, QSpinBox, QDoubleSpinBox {{
            background: {c['plot']}; border: 1px solid {c['edge']}; border-radius: 6px; min-height: 26px;
        }}
        QPushButton {{ padding: 1px 10px; font-weight: 600; }}
        QComboBox, QSpinBox, QDoubleSpinBox {{ padding: 0 6px; }}
        QPushButton:hover, QComboBox:hover {{ background: {c['hover']}; }}
        QPushButton:focus, QComboBox:focus, QAbstractSpinBox:focus, QListWidget:focus, QSlider:focus,
        QTabBar::tab:focus, QCheckBox:focus, QPlainTextEdit:focus {{ border: 1px solid {c['accent']}; }}
        QPushButton:disabled, QComboBox:disabled, QAbstractSpinBox:disabled {{ color: {c['muted']}; background: {c['panel']}; }}
        QPushButton#connect {{ color: {c['accent']}; border-color: {c['accent']}; }}
        QPushButton#connect:disabled {{ color: {c['muted']}; border-color: {c['edge']}; }}
        QPushButton#stop {{ color: white; background: #A52435; border: 1px solid #E75D70; }}
        QPushButton#stop:hover, QPushButton#stop:focus {{ background: #BC2A3D; border-color: white; }}
        QPushButton#stop:disabled {{ color: {c['muted']}; background: {c['panel']}; border-color: {c['edge']}; }}
        QTabWidget::pane {{ border: 0px; }}
        QTabBar::tab {{ padding: 5px 12px; color: {c['muted']}; border-bottom: 2px solid transparent; }}
        QTabBar::tab:selected {{ color: {c['accent']}; border-bottom-color: {c['accent']}; }}
        QPlainTextEdit {{ background: transparent; border: 0px; color: {c['muted']}; }}
        QPlainTextEdit[role="danger"] {{ color: {c['danger']}; }}
        QListWidget {{ background: {c['plot']}; border: 1px solid {c['edge']}; border-radius: 6px; padding: 2px; }}
        QSlider::groove:horizontal {{ height: 5px; background: {c['edge']}; border-radius: 2px; }}
        QSlider::sub-page:horizontal {{ background: {c['accent']}; border-radius: 2px; }}
        QSlider::handle:horizontal {{ background: {c['accent']}; width: 12px; margin: -4px 0; border-radius: 6px; }}
        QSlider::handle:disabled {{ background: {c['muted']}; }}
    """)



