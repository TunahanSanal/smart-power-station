from importlib.resources import files

from PyQt6.QtGui import QColor, QPalette


def colors(theme):
    if theme == "light":
        return dict(
            bg="#EEF4FA", panel="#FFFFFF", edge="#D2E0EC", fg="#0A1B2B",
            muted="#5C7288", accent="#0B7189", plot="#EAF2F9", hover="#D6EDF3",
            danger="#B0203A", good="#0A7454", warn="#8A5A00",
            raised="#F6FAFE", pressed="#EAF2F9", control_edge="#8FA9C0",
            disabled="#EAF2F9", disabled_text="#6E8499", focus="#0B7189",
            primary="#D6EDF3", primary_hover="#C3E4ED",
            scrollbar="#8FA9C0", scrollbar_hover="#5C7288",
            header="#E4EDF7", header_edge="#C3D4E3", metric="#F7FAFD",
            metric_edge="#C3D4E3", metric_rail="#C3D4E3", metric_unit="#0B7189",
            action="#0B7189", action_hover="#095E73", action_pressed="#074C5D",
            action_text="#FFFFFF", readout="#FFFFFF", readout_edge="#C3D4E3",
            tab_text="#0A1B2B",
            canvas="#EEF4FA", surface="#FFFFFF", surface_raised="#F6FAFE",
            inset="#EAF2F9", border="#C3D4E3", border_hover="#8FA9C0",
            text="#0A1B2B", secondary="#3E556B",
            accent_hover="#095E73", accent_pressed="#074C5D", accent_soft="#D6EDF3",
            success="#0A7454", warning="#8A5A00", stop_bg="#B5223C",
            stop_hover="#CE304B", stop_pressed="#951A30", grid="#D2E0EC",
            voltage="#0B7189", current="#0A7454", power="#6B4FBF",
            check_bg="#8FD8E4", check_hover="#A8E7F0",
        )
    return dict(
        bg="#080F1C", panel="#101C2D", edge="#203247", fg="#EDF5FF",
        muted="#839AB3", accent="#54D6E8", plot="#0A1422", hover="#153747",
        danger="#FF667D", good="#46D9A5", warn="#F6C66A",
        raised="#15253A", pressed="#0A1422", control_edge="#41617A",
        disabled="#0A1422", disabled_text="#73869B", focus="#85E7F2",
        primary="#153747", primary_hover="#153747",
        scrollbar="#41617A", scrollbar_hover="#85E7F2",
        header="#0B1423", header_edge="#24384E", metric="#15253A",
        metric_edge="#24384E", metric_rail="#24384E", metric_unit="#54D6E8",
        action="#54D6E8", action_hover="#85E7F2", action_pressed="#32A9C0",
        action_text="#080F1C", readout="#0A1422", readout_edge="#24384E",
        tab_text="#EDF5FF",
        canvas="#080F1C", surface="#101C2D", surface_raised="#15253A",
        inset="#0A1422", border="#24384E", border_hover="#41617A",
        text="#EDF5FF", secondary="#A7BBD0",
        accent_hover="#85E7F2", accent_pressed="#32A9C0", accent_soft="#153747",
        success="#46D9A5", warning="#F6C66A", stop_bg="#B5223C",
        stop_hover="#CE304B", stop_pressed="#951A30", grid="#203247",
        voltage="#54D6E8", current="#46D9A5", power="#B8A0FF",
        check_bg="#54D6E8", check_hover="#85E7F2",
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
        (QPalette.ColorRole.ToolTipBase, "raised"), (QPalette.ColorRole.ToolTipText, "fg"),
        (QPalette.ColorRole.Link, "accent"),
    ):
        palette.setColor(role, QColor(c[key]))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText,
                 QPalette.ColorRole.WindowText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(c["disabled_text"]))
    for role in (QPalette.ColorRole.Base, QPalette.ColorRole.Button):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(c["disabled"]))
    window.setPalette(palette)
    window.setStyleSheet(f"""
        QMainWindow {{ background: {c['canvas']}; }}
        QMainWindow > .QWidget > .QWidget {{
            background: {c['header']}; border-bottom: 1px solid {c['header_edge']};
        }}
        QLabel, QPushButton, QComboBox, QAbstractSpinBox, QCheckBox, QTabBar,
        QListWidget, QPlainTextEdit, QComboBox QAbstractItemView, QToolTip {{
            font-family: 'Segoe UI Variable Text', 'Segoe UI Variable', 'Segoe UI',
                         'Noto Sans', 'DejaVu Sans', sans-serif;
            font-size: 13px;
        }}
        QWidget#page, QMainWindow QScrollArea {{ background: {c['canvas']}; border: 0; }}
        QFrame[panel="true"] {{
            background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 12px;
        }}
        MetricCard[panel="true"] {{
            background: {c['metric']}; border: 1px solid {c['metric_edge']}; border-radius: 12px;
        }}
        MetricCard QLabel[role="accent"] {{
            color: {c['metric_unit']}; font-size: 14px; font-weight: 600;
        }}
        MetricCard QLabel[role="value"] {{
            color: {c['text']}; background: transparent; border: 0; border-radius: 0;
            min-width: 89px; padding: 0;
            font-family: 'Segoe UI Variable Display', 'Segoe UI', sans-serif;
            font-size: 30px; font-weight: 600;
        }}
        QLabel {{ color: {c['text']}; }}
        QLabel[role="title"] {{ font-size: 26px; font-weight: 700; }}
        QLabel[role="section"] {{ font-size: 15px; font-weight: 600; }}
        QLabel[role="muted"] {{ color: {c['muted']}; font-size: 12px; }}
        QLabel[role="value"] {{
            font-family: 'Segoe UI Variable Display', 'Segoe UI', sans-serif;
            font-size: 30px; font-weight: 600; color: {c['text']};
        }}
        QLabel[role="accent"] {{ color: {c['accent']}; font-size: 14px; font-weight: 600; }}
        QLabel[role="good"] {{ color: {c['success']}; font-weight: 600; }}
        QLabel[role="danger"] {{ color: {c['danger']}; font-weight: 600; }}
        QLabel[role="warn"] {{ color: {c['warning']}; font-weight: 600; }}
        QLabel#logoPlate {{
            background: #F4F6F8; color: #172536; border: 1px solid #D8E0E7;
            border-radius: 10px; padding: 3px;
        }}

        QPushButton, QComboBox, QSpinBox, QDoubleSpinBox {{
            min-height: 26px; color: {c['text']}; background: {c['surface_raised']};
            border: 1px solid {c['border']}; border-radius: 8px;
        }}
        QPushButton {{ padding: 1px 12px; font-weight: 600; }}
        QComboBox {{ padding: 0 22px 0 8px; background: {c['inset']}; }}
        QSpinBox, QDoubleSpinBox {{ padding: 0 0 0 8px; background: {c['inset']}; }}
        QSpinBox QLineEdit, QDoubleSpinBox QLineEdit {{
            background: transparent; border: 0; color: {c['text']};
            selection-background-color: {c['accent']}; selection-color: {c['canvas']};
        }}
        QPushButton:hover:enabled, QComboBox:hover:enabled, QAbstractSpinBox:hover:enabled {{
            background: {c['accent_soft']}; border-color: {c['border_hover']};
        }}
        QPushButton:pressed, QComboBox:on {{
            background: {c['inset']}; border-color: {c['accent_pressed']};
        }}
        QPushButton:disabled, QComboBox:disabled, QAbstractSpinBox:disabled {{
            color: {c['disabled_text']}; background: {c['disabled']};
            border-color: {c['border']};
        }}
        QPushButton#Connect:enabled {{
            color: {c['action_text']}; background: {c['action']}; border-color: {c['action']};
        }}
        QPushButton#Connect:hover:enabled {{
            background: {c['action_hover']}; border-color: {c['action_hover']};
        }}
        QPushButton#Connect:pressed:enabled {{
            background: {c['action_pressed']}; border-color: {c['action_pressed']};
        }}
        QPushButton#stop {{ font-weight: 700; }}
        QPushButton#stop:enabled {{
            color: #FFFFFF; background: {c['stop_bg']}; border-color: {c['stop_bg']};
        }}
        QPushButton#stop:hover:enabled {{
            background: {c['stop_hover']}; border-color: {c['stop_hover']};
        }}
        QPushButton#stop:pressed:enabled {{
            background: {c['stop_pressed']}; border-color: {c['stop_pressed']};
        }}
        DutyInput QPushButton {{
            color: {c['accent']}; background: transparent; border-color: {c['border']};
        }}
        DutyInput QPushButton:hover:enabled {{
            color: {c['accent_hover']}; background: {c['accent_soft']};
            border-color: {c['border_hover']};
        }}
        DutyInput QPushButton:pressed:enabled {{
            color: {c['accent_pressed']}; background: {c['inset']};
            border-color: {c['accent_pressed']};
        }}
        DutyInput QPushButton:disabled {{
            color: {c['disabled_text']}; background: transparent;
            border-color: {c['border']};
        }}

        QComboBox::drop-down {{
            subcontrol-origin: border; subcontrol-position: top right;
            width: 22px; border-left: 1px solid {c['border']};
            border-top-right-radius: 8px; border-bottom-right-radius: 8px;
        }}
        QComboBox::down-arrow {{ image: url("{down}"); width: 11px; height: 11px; }}
        QComboBox::down-arrow:on {{ image: url("{up}"); }}
        QComboBox QAbstractItemView {{
            color: {c['text']}; background: {c['surface_raised']};
            selection-color: {c['text']}; selection-background-color: {c['accent_soft']};
            border: 1px solid {c['border_hover']}; padding: 4px;
        }}
        QSpinBox::up-button, QDoubleSpinBox::up-button,
        QSpinBox::down-button, QDoubleSpinBox::down-button {{
            subcontrol-origin: border; width: 16px; height: 13px;
            border-left: 1px solid {c['border']}; margin-right: 1px;
            background: transparent;
        }}
        QSpinBox::up-button, QDoubleSpinBox::up-button {{
            subcontrol-position: top right; margin-top: 1px; border-top-right-radius: 7px;
        }}
        QSpinBox::down-button, QDoubleSpinBox::down-button {{
            subcontrol-position: bottom right; margin-bottom: 1px;
            border-bottom-right-radius: 7px; border-top: 1px solid {c['border']};
        }}
        QComboBox::drop-down:hover:enabled, QSpinBox::up-button:hover:enabled,
        QDoubleSpinBox::up-button:hover:enabled, QSpinBox::down-button:hover:enabled,
        QDoubleSpinBox::down-button:hover:enabled {{ background: {c['accent_soft']}; }}
        QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url("{up}"); width: 10px; height: 10px; }}
        QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url("{down}"); width: 10px; height: 10px; }}

        QCheckBox {{
            spacing: 8px; border: 1px solid transparent; border-radius: 6px;
            padding: 1px 4px; color: {c['text']};
        }}
        QCheckBox:disabled {{ color: {c['disabled_text']}; }}
        QCheckBox::indicator {{
            width: 16px; height: 16px; background: {c['inset']};
            border: 1px solid {c['border_hover']}; border-radius: 4px;
        }}
        QCheckBox::indicator:hover:enabled {{
            border-color: {c['accent']}; background: {c['accent_soft']};
        }}
        QCheckBox::indicator:checked {{
            image: url("{checkmark}"); background: {c['check_bg']};
            border-color: {c['check_bg']};
        }}
        QCheckBox::indicator:checked:hover:enabled {{
            background: {c['check_hover']}; border-color: {c['check_hover']};
        }}
        QCheckBox::indicator:pressed:enabled {{ border-color: {c['accent_pressed']}; }}
        QCheckBox::indicator:focus {{ border: 2px solid {c['accent']}; }}
        QCheckBox::indicator:checked:focus {{ border: 2px solid {c['text']}; }}
        QCheckBox::indicator:disabled {{
            background: {c['disabled']}; border-color: {c['border']};
        }}
        QCheckBox::indicator:checked:disabled {{
            background: {c['disabled_text']}; border-color: {c['disabled_text']};
        }}

        QSlider {{ border: 1px solid transparent; border-radius: 6px; }}
        QSlider::groove:horizontal {{
            height: 6px; background: {c['border']}; border-radius: 3px;
        }}
        QSlider::sub-page:horizontal {{ background: {c['accent']}; border-radius: 3px; }}
        QSlider::handle:horizontal {{
            background: {c['accent']}; border: 2px solid {c['header']};
            width: 12px; margin: -5px 0; border-radius: 8px;
        }}
        QSlider::handle:horizontal:hover:enabled {{ background: {c['accent_hover']}; }}
        QSlider::handle:horizontal:pressed:enabled {{ background: {c['accent_pressed']}; }}
        QSlider::groove:horizontal:disabled, QSlider::sub-page:horizontal:disabled {{
            background: {c['border']};
        }}
        QSlider::handle:horizontal:disabled {{
            background: {c['disabled_text']}; border-color: {c['disabled']};
        }}

        Plot {{ background: {c['surface']}; border: 0; }}
        QTabWidget::pane {{ background: {c['surface']}; border: 0; }}
        QTabBar::tab {{
            padding: 5px 12px; margin-right: 4px; color: {c['muted']};
            border: 1px solid transparent; border-bottom-width: 2px; border-radius: 7px;
        }}
        QTabBar::tab:hover {{ color: {c['text']}; background: {c['surface_raised']}; }}
        QTabBar::tab:selected {{
            color: {c['tab_text']}; background: {c['primary']};
            border-color: {c['border']}; border-bottom-color: {c['accent']}; font-weight: 600;
        }}
        QPlainTextEdit {{
            background: {c['inset']}; border: 1px solid {c['border']}; border-radius: 8px;
            color: {c['secondary']}; padding: 2px 6px;
            font-family: 'Cascadia Mono', 'Consolas', 'DejaVu Sans Mono', monospace;
            font-size: 12px;
        }}
        QPlainTextEdit[role="danger"] {{ color: {c['danger']}; }}
        QListWidget {{
            background: {c['inset']}; border: 1px solid {c['border']}; border-radius: 8px;
            color: {c['secondary']}; padding: 4px; font-size: 12px;
        }}
        QListWidget::item {{ padding: 3px 6px; border-radius: 4px; }}
        QListWidget::item:selected {{ color: {c['text']}; background: {c['accent_soft']}; }}

        QScrollBar:vertical {{
            width: 12px; margin: 12px 0; background: transparent;
        }}
        QScrollBar::handle:vertical {{
            background: {c['scrollbar']}; border: 2px solid {c['canvas']};
            border-radius: 6px; min-height: 28px;
        }}
        QScrollBar::handle:vertical:hover, QScrollBar::handle:vertical:pressed {{
            background: {c['scrollbar_hover']};
        }}
        QScrollBar::sub-line:vertical, QScrollBar::add-line:vertical {{
            height: 12px; subcontrol-origin: margin; background: transparent;
            border-radius: 4px;
        }}
        QScrollBar::sub-line:vertical {{ subcontrol-position: top; }}
        QScrollBar::add-line:vertical {{ subcontrol-position: bottom; }}
        QScrollBar::sub-line:vertical:hover, QScrollBar::add-line:vertical:hover {{
            background: {c['accent_soft']};
        }}
        QScrollBar::up-arrow:vertical {{ image: url("{up}"); width: 9px; height: 9px; }}
        QScrollBar::down-arrow:vertical {{ image: url("{down}"); width: 9px; height: 9px; }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}

        QPushButton:focus:enabled, QComboBox:focus:enabled,
        QAbstractSpinBox:focus:enabled, QListWidget:focus, QSlider:focus:enabled,
        QTabBar::tab:focus, QPlainTextEdit:focus {{
            border-color: {c['focus']};
        }}
        QPushButton#Connect:focus:enabled, QPushButton#stop:focus:enabled {{
            border-color: {c['text']};
        }}
        QToolTip {{
            background: {c['surface_raised']}; color: {c['text']};
            border: 1px solid {c['border_hover']}; padding: 4px 8px; font-size: 12px;
        }}
    """)
