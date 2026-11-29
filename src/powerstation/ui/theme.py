from importlib.resources import files

from PyQt6.QtGui import QColor, QPalette


def colors(theme):
    if theme == "light":
        return dict(
            bg="#EDF2F7", panel="#FFFFFF", edge="#C5D1DE", fg="#17273A",
            muted="#475D73", accent="#00658A", plot="#F5F8FC", hover="#E1EBF5",
            danger="#A22134", good="#087150", warn="#855600",
            raised="#F2F6FA", pressed="#D2E1EF", control_edge="#75889E",
            disabled="#E9EEF4", disabled_text="#52667D", focus="#00668C",
            primary="#DCEAF7", primary_hover="#CFE3F3",
            scrollbar="#788EA5", scrollbar_hover="#59758F",
            header="#DBE8F3", header_edge="#6786A3", metric="#E7F0F9",
            metric_edge="#94AEC7", metric_rail="#426F99", metric_unit="#005A82",
            action="#087195", action_hover="#005E83", action_pressed="#004C6D",
            action_text="#FFFFFF", readout="#F8FBFE", readout_edge="#A7BBCE",
            tab_text="#004F72",
        )
    return dict(
        bg="#15171A", panel="#24272B", edge="#3A4149", fg="#F0F3F6",
        muted="#B6BFC8", accent="#77C2EB", plot="#191C20", hover="#343C45",
        danger="#FFA6B0", good="#62D5A3", warn="#F4C36A",
        raised="#2B3036", pressed="#1A222B", control_edge="#768493",
        disabled="#23272C", disabled_text="#9AA6B2", focus="#ACE3FF",
        primary="#365573", primary_hover="#3C5D79",
        scrollbar="#738292", scrollbar_hover="#A5B6C5",
        header="#101316", header_edge="#46505A", metric="#2A2E33",
        metric_edge="#4E5761", metric_rail="#778898", metric_unit="#C3D5E1",
        action="#8BC6EB", action_hover="#A9DCFA", action_pressed="#6EA6CC",
        action_text="#132332", readout="#1D2125", readout_edge="#444F5B",
        tab_text="#F3F8FD",
    )


def apply_theme(window, theme):
    c = colors(theme)
    icons = files("powerstation.assets")
    checkmark = icons.joinpath("sps-style-check.png").as_posix()
    down = icons.joinpath("sps-style-down.png").as_posix()
    up = icons.joinpath("sps-style-up.png").as_posix()
    palette = QPalette()
    for role, key in (
        (QPalette.ColorRole.Window, "bg"), (QPalette.ColorRole.WindowText, "fg"),
        (QPalette.ColorRole.Base, "plot"), (QPalette.ColorRole.Text, "fg"),
        (QPalette.ColorRole.Button, "raised"), (QPalette.ColorRole.ButtonText, "fg"),
        (QPalette.ColorRole.Highlight, "accent"), (QPalette.ColorRole.HighlightedText, "bg"),
        (QPalette.ColorRole.PlaceholderText, "muted"),
        (QPalette.ColorRole.AlternateBase, "panel"),
    ):
        palette.setColor(role, QColor(c[key]))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(c["disabled_text"]))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(c["disabled_text"]))
    window.setPalette(palette)
    window.setStyleSheet(f"""
        QMainWindow {{ background: {c['bg']}; }}
        QMainWindow > .QWidget > .QWidget {{
            background: {c['header']}; border-bottom: 2px solid {c['header_edge']};
        }}
        QLabel, QPushButton, QComboBox, QAbstractSpinBox, QCheckBox, QTabBar,
        QListWidget, QPlainTextEdit, QComboBox QAbstractItemView {{
            font-family: 'Segoe UI', 'Noto Sans', 'DejaVu Sans', sans-serif;
            font-size: 13px;
        }}
        QWidget#page, QMainWindow QScrollArea {{ background: {c['bg']}; border: 0; }}
        QFrame[panel="true"] {{
            background: {c['panel']}; border: 1px solid {c['edge']}; border-radius: 10px;
        }}
        MetricCard[panel="true"] {{
            background: {c['metric']}; border: 1px solid {c['metric_edge']};
            border-top: 2px solid {c['metric_rail']}; border-radius: 10px;
        }}
        MetricCard QLabel[role="accent"] {{ color: {c['metric_unit']}; }}
        MetricCard QLabel[role="value"] {{
            color: {c['fg']}; background: {c['readout']}; border: 1px solid {c['readout_edge']};
            border-radius: 4px; min-width: 89px; padding: 0 5px;
        }}
        QLabel {{ color: {c['fg']}; }}
        QLabel[role="title"] {{ font-size: 28px; font-weight: 700; }}
        QLabel[role="section"] {{ font-size: 15px; font-weight: 700; }}
        QLabel[role="muted"] {{ color: {c['muted']}; font-size: 12px; }}
        QLabel[role="value"] {{
            font-family: 'Consolas', 'DejaVu Sans Mono', monospace;
            font-size: 29px; font-weight: 700; color: {c['fg']};
        }}
        QLabel[role="accent"] {{ color: {c['accent']}; font-size: 12px; font-weight: 600; }}
        QLabel[role="good"] {{ color: {c['good']}; font-weight: 700; }}
        QLabel[role="danger"] {{ color: {c['danger']}; }}
        QLabel[role="warn"] {{ color: {c['warn']}; }}
        QLabel#logoPlate {{
            background: #F4F6F8; color: #172536; border: 1px solid #D8E0E7;
            border-radius: 8px; padding: 3px;
        }}

        QPushButton, QComboBox, QSpinBox, QDoubleSpinBox {{
            min-height: 26px; color: {c['fg']}; background: {c['raised']};
            border: 1px solid {c['control_edge']}; border-radius: 5px;
        }}
        QPushButton {{ padding: 1px 10px; font-weight: 600; }}
        QComboBox {{ padding: 0 22px 0 8px; }}
        QSpinBox, QDoubleSpinBox {{ padding: 0 0 0 7px; }}
        QSpinBox QLineEdit, QDoubleSpinBox QLineEdit {{ background: transparent; border: 0; }}
        QPushButton:hover:enabled, QComboBox:hover:enabled, QAbstractSpinBox:hover:enabled {{
            background: {c['hover']}; border-color: {c['accent']};
        }}
        QPushButton:pressed, QComboBox:on {{ background: {c['pressed']}; }}
        QPushButton:disabled, QComboBox:disabled, QAbstractSpinBox:disabled {{
            color: {c['disabled_text']}; background: {c['disabled']};
            border-color: {c['edge']};
        }}
        QPushButton#Connect:enabled {{
            color: {c['action_text']}; background: {c['action']}; border-color: {c['action']};
        }}
        QPushButton#Connect:hover:enabled {{ background: {c['action_hover']}; }}
        QPushButton#Connect:pressed:enabled {{ background: {c['action_pressed']}; }}
        QPushButton#stop:enabled {{ color: #FFFFFF; background: #B42336; border-color: #EF7987; }}
        QPushButton#stop:hover:enabled {{ background: #C93447; }}
        QPushButton#stop:pressed:enabled {{ background: #921A2B; }}
        QPushButton#stop:focus:enabled {{ border-color: #FFFFFF; }}

        QComboBox::drop-down {{
            subcontrol-origin: border; subcontrol-position: top right;
            width: 20px; border-left: 1px solid {c['edge']};
            border-top-right-radius: 6px; border-bottom-right-radius: 6px;
        }}
        QComboBox::down-arrow {{ image: url("{down}"); width: 11px; height: 11px; }}
        QComboBox::down-arrow:on {{ image: url("{up}"); }}
        QComboBox QAbstractItemView {{
            color: {c['fg']}; background: {c['raised']};
            selection-color: {c['fg']}; selection-background-color: {c['primary_hover']};
            border: 1px solid {c['control_edge']}; padding: 2px;
        }}
        QSpinBox::up-button, QDoubleSpinBox::up-button,
        QSpinBox::down-button, QDoubleSpinBox::down-button {{
            subcontrol-origin: border; width: 15px; height: 13px;
            border-left: 1px solid {c['edge']}; margin-right: 1px;
        }}
        QSpinBox::up-button, QDoubleSpinBox::up-button {{
            subcontrol-position: top right; margin-top: 1px; border-top-right-radius: 5px;
        }}
        QSpinBox::down-button, QDoubleSpinBox::down-button {{
            subcontrol-position: bottom right; margin-bottom: 1px;
            border-bottom-right-radius: 5px; border-top: 1px solid {c['edge']};
        }}
        QComboBox::drop-down:hover:enabled, QSpinBox::up-button:hover:enabled,
        QDoubleSpinBox::up-button:hover:enabled, QSpinBox::down-button:hover:enabled,
        QDoubleSpinBox::down-button:hover:enabled {{ background: {c['hover']}; }}
        QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url("{up}"); width: 10px; height: 10px; }}
        QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url("{down}"); width: 10px; height: 10px; }}

        QCheckBox {{
            spacing: 7px; border: 1px solid transparent; border-radius: 4px;
            padding: 1px 3px; color: {c['fg']};
        }}
        QCheckBox:disabled {{ color: {c['disabled_text']}; }}
        QCheckBox::indicator {{
            width: 14px; height: 14px; background: {c['plot']};
            border: 1px solid {c['control_edge']}; border-radius: 3px;
        }}
        QCheckBox::indicator:hover:enabled {{ border-color: {c['accent']}; background: {c['hover']}; }}
        QCheckBox::indicator:checked {{
            image: url("{checkmark}"); background: #83D9F4; border-color: #83D9F4;
        }}
        QCheckBox::indicator:checked:hover:enabled {{ background: #A8E7FA; border-color: #A8E7FA; }}
        QCheckBox::indicator:pressed:enabled {{ border-color: {c['focus']}; }}
        QCheckBox::indicator:disabled {{ background: {c['disabled']}; border-color: {c['edge']}; }}
        QCheckBox::indicator:checked:disabled {{ background: #8A9DAE; }}

        QSlider {{ border: 1px solid transparent; border-radius: 5px; }}
        QSlider::groove:horizontal {{ height: 6px; background: {c['control_edge']}; border-radius: 3px; }}
        QSlider::sub-page:horizontal {{ background: {c['accent']}; border-radius: 3px; }}
        QSlider::handle:horizontal {{
            background: {c['accent']}; border: 1px solid {c['panel']};
            width: 14px; margin: -5px 0; border-radius: 8px;
        }}
        QSlider::handle:horizontal:hover:enabled, QSlider::handle:horizontal:pressed:enabled {{
            background: {c['focus']};
        }}
        QSlider::groove:horizontal:disabled, QSlider::sub-page:horizontal:disabled {{ background: {c['edge']}; }}
        QSlider::handle:horizontal:disabled {{ background: {c['disabled_text']}; }}

        Plot {{ background: {c['panel']}; border: 0; }}
        QTabWidget::pane {{ background: {c['panel']}; border: 0; }}
        QTabBar::tab {{
            padding: 5px 11px; margin-right: 3px; color: {c['muted']};
            border: 1px solid transparent; border-bottom-width: 2px; border-radius: 5px;
        }}
        QTabBar::tab:hover {{ color: {c['fg']}; background: {c['hover']}; }}
        QTabBar::tab:selected {{
            color: {c['tab_text']}; background: {c['primary']};
            border-color: {c['edge']}; border-bottom-color: {c['accent']}; font-weight: 600;
        }}
        QPlainTextEdit {{
            background: {c['plot']}; border: 1px solid {c['edge']}; border-radius: 5px;
            color: {c['muted']};
        }}
        QPlainTextEdit[role="danger"] {{ color: {c['danger']}; }}
        QListWidget {{
            background: {c['plot']}; border: 1px solid {c['edge']}; border-radius: 6px;
            color: {c['fg']}; padding: 2px;
        }}
        QListWidget::item {{ padding: 2px 4px; }}
        QListWidget::item:selected {{ color: {c['fg']}; background: {c['primary_hover']}; }}

        QScrollBar:vertical {{ width: 14px; margin: 14px 0; background: {c['bg']}; }}
        QScrollBar::handle:vertical {{
            background: {c['scrollbar']}; border: 2px solid {c['bg']};
            border-radius: 5px; min-height: 28px;
        }}
        QScrollBar::handle:vertical:hover, QScrollBar::handle:vertical:pressed {{
            background: {c['scrollbar_hover']};
        }}
        QScrollBar::sub-line:vertical, QScrollBar::add-line:vertical {{
            height: 14px; subcontrol-origin: margin; background: {c['bg']}; border-radius: 4px;
        }}
        QScrollBar::sub-line:vertical {{ subcontrol-position: top; }}
        QScrollBar::add-line:vertical {{ subcontrol-position: bottom; }}
        QScrollBar::sub-line:vertical:hover, QScrollBar::add-line:vertical:hover {{
            background: {c['hover']};
        }}
        QScrollBar::up-arrow:vertical {{ image: url("{up}"); width: 10px; height: 10px; }}
        QScrollBar::down-arrow:vertical {{ image: url("{down}"); width: 10px; height: 10px; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}

        QPushButton:focus:enabled, QPushButton#Connect:focus:enabled, QComboBox:focus:enabled,
        QAbstractSpinBox:focus:enabled, QListWidget:focus, QSlider:focus:enabled,
        QTabBar::tab:focus, QCheckBox:focus:enabled, QPlainTextEdit:focus {{
            border-color: {c['focus']};
        }}
    """)







