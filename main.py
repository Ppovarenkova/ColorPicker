# ============================================
# Color Picker – interaktivní výběr barev
# Autor: Polina Povarenkova
# Akademický rok: 2025/2026
# Jazyk: Python 3.14
# Knihovny: PyQt6
# ============================================

import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QSlider, QDoubleSpinBox,
    QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QIcon

# Import modulu s převody barevných prostorů
import color_models as cm


def clamp(x: float) -> float:
    """
    Omezí hodnotu do intervalu <0, 1>.
    Používá se pro zajištění platných RGB hodnot po výpočtech.
    """
    return max(0.0, min(1.0, x))


class ColorPicker(QWidget):
    """
    Hlavní třída GUI aplikace pro výběr barvy.
    Zajišťuje uživatelské rozhraní, synchronizaci barevných prostorů
    a komunikaci s modulem color_models.py.
    """

    def __init__(self):
        super().__init__()

        # --- nastavení hlavního okna ---
        self.setWindowTitle("Color Picker")
        self.setFixedWidth(820)

        # Nastavení ikony aplikace 
        self.setWindowIcon(QIcon(self._resource_path("my_icon.ico")))

        # --- vnitřní stav aplikace ---
        # Barva je vždy uložena v RGB prostoru jako hodnoty <0, 1>
        self.rgb = (0.0, 0.0, 0.0)

        # Příznak pro zabránění rekurzivním aktualizacím
        self.updating = False

        # Odkazy na RGB slidery a popisky
        self.rgb_sliders = {}
        self.rgb_labels = {}

        # Odkazy na vstupní pole jednotlivých barevných prostorů
        self.fields = {}

        # --- časovač pro zpožděné zpracování vstupů ---
        # Slouží k lepšímu chování při ručním psaní hodnot
        self.input_timer = QTimer(self)
        self.input_timer.setSingleShot(True)
        self.input_timer.timeout.connect(self._apply_delayed_input)
        self.pending_space = None

        # Inicializace uživatelského rozhraní
        self._create_ui()
        self._apply_style()
        self._update_all_from_rgb()

    # =================================================
    # PRÁCE SE ZDROJI (pro PyInstaller)
    # =================================================

    def _resource_path(self, relative_path: str) -> str:
        """
        Vrátí absolutní cestu ke zdroji.
        """
        try:
            base_path = sys._MEIPASS  # dočasná složka PyInstalleru
        except Exception:
            base_path = "."
        return f"{base_path}/{relative_path}"

    # =================================================
    # UŽIVATELSKÉ ROZHRANÍ
    # =================================================

    def _create_ui(self):
        """
        Vytvoří celé grafické rozhraní aplikace.
        """
        main = QVBoxLayout()
        main.setSpacing(10)

        # ---------- NÁHLED BARVY ----------
        self.preview = QLabel()
        self.preview.setFixedHeight(90)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setObjectName("preview")
        main.addWidget(self.preview)

        # ---------- RGB PROSTOR ----------
        rgb_group = QGroupBox("RGB")
        rgb_layout = QGridLayout()

        for i, c in enumerate("RGB"):
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, 255)
            slider.valueChanged.connect(self._on_rgb_slider)

            label = QLabel("0")
            label.setFixedWidth(40)

            self.rgb_sliders[c] = slider
            self.rgb_labels[c] = label

            rgb_layout.addWidget(QLabel(c), i, 0)
            rgb_layout.addWidget(slider, i, 1)
            rgb_layout.addWidget(label, i, 2)

        # Tlačítko pro kopírování RGB hodnot
        copy_rgb = QPushButton("Copy")
        copy_rgb.clicked.connect(self._copy_rgb)
        rgb_layout.addWidget(copy_rgb, 0, 3, 3, 1)

        rgb_group.setLayout(rgb_layout)
        main.addWidget(rgb_group)

        # ---------- OSTATNÍ BAREVNÉ PROSTORY ----------
        grid = QGridLayout()

        spaces = [
            ("CMY",   [("C", 0, 100), ("M", 0, 100), ("Y", 0, 100)]),
            ("HSV",   [("H", 0, 360), ("S", 0, 100), ("V", 0, 100)]),
            ("HSL",   [("H", 0, 360), ("S", 0, 100), ("L", 0, 100)]),
            ("YUV",   [("Y", 0, 100), ("U", -0.5, 0.5), ("V", -0.5, 0.5)]),
            ("YIQ",   [("Y", 0, 100), ("I", -0.6, 0.6), ("Q", -0.6, 0.6)]),
            ("YCbCr", [("Y", 0, 100), ("Cb", -0.5, 0.5), ("Cr", -0.5, 0.5)]),
        ]

        for i, (name, comps) in enumerate(spaces):
            grid.addWidget(self._create_space(name, comps), i // 2, i % 2)

        main.addLayout(grid)

        # ---------- HTML KÓD ----------
        html = QGroupBox("HTML")
        hl = QHBoxLayout()

        self.html_label = QLabel("#000000")

        copy_html = QPushButton("Copy")
        copy_html.clicked.connect(
            lambda: QApplication.clipboard().setText(self.html_label.text())
        )

        hl.addWidget(self.html_label)
        hl.addWidget(copy_html)
        html.setLayout(hl)

        main.addWidget(html)
        self.setLayout(main)

    def _create_space(self, name, components):
        """
        Vytvoří blok jednoho barevného prostoru
        (popisky, vstupní pole a tlačítko Copy).
        """
        box = QGroupBox(name)
        layout = QGridLayout()
        self.fields[name] = []

        for i, (label, mn, mx) in enumerate(components):
            spin = QDoubleSpinBox()
            spin.setRange(mn, mx)
            spin.setDecimals(2)
            spin.setFixedWidth(80)

            # Procentuální hodnoty
            if mn >= 0 and mx <= 100:
                spin.setSuffix('%')

            spin.valueChanged.connect(
                lambda _, n=name: self._on_space_edited(n)
            )

            self.fields[name].append(spin)
            layout.addWidget(QLabel(label), 0, i)
            layout.addWidget(spin, 1, i)

        copy_btn = QPushButton("Copy")
        copy_btn.clicked.connect(lambda _, n=name: self._copy_space(n))
        layout.addWidget(copy_btn, 1, len(components))

        box.setLayout(layout)
        return box

    # =================================================
    # STYL
    # =================================================

    def _apply_style(self):
        """
        Nastavení vzhledu aplikace pomocí Qt stylesheetu.
        """
        self.setStyleSheet("""
        * {
            background-color: #f9f9f9;
            color: #222;
        }
        QGroupBox {
            border: 1px solid #ccc;
            border-radius: 12px;
            margin-top: 10px;
            padding-top: 14px;
        }
        QGroupBox::title {
            left: 12px;
            top: -2px;
            padding: 0 6px;
            font-weight: 600;
        }
        QDoubleSpinBox {
            background: white;
            border: 1px solid #ccc;
            border-radius: 6px;
            padding: 4px;
        }
        QDoubleSpinBox::up-button,
        QDoubleSpinBox::down-button {
            width: 0;
            height: 0;
        }
        QPushButton {
            background: #f0f0f0;
            border: 1px solid #bbb;
            border-radius: 8px;
            padding: 4px 10px;
        }
        QPushButton:pressed {
            background: #dcdcdc;
        }
        QLabel#preview {
            font-size: 18px;
            font-weight: bold;
            border-radius: 8px;
        }
        """)

    # =================================================
    # LOGIKA A SYNCHRONIZACE BAREV
    # =================================================

    def _on_rgb_slider(self):
        """
        Reakce na změnu RGB slideru.
        Aktualizuje centrální RGB hodnotu a všechny ostatní prostory.
        """
        if self.updating:
            return

        self.updating = True
        r = self.rgb_sliders["R"].value() / 255
        g = self.rgb_sliders["G"].value() / 255
        b = self.rgb_sliders["B"].value() / 255
        self.rgb = (r, g, b)
        self._update_all_from_rgb()
        self.updating = False

    def _on_space_edited(self, space):
        """
        Spustí zpožděné zpracování vstupu při editaci jiného
        barevného prostoru než RGB.
        """
        if self.updating:
            return
        self.pending_space = space
        self.input_timer.start(600)

    def _apply_delayed_input(self):
        """
        Přepočítá RGB po dokončení uživatelského vstupu.
        """
        space = self.pending_space
        if not space:
            return

        self.updating = True
        vals = [f.value() for f in self.fields[space]]

        if space == "CMY":
            r, g, b = cm.cmy_to_rgb(*(v / 100 for v in vals))
        elif space == "HSV":
            h, s, v = vals
            r, g, b = cm.hsv_to_rgb(h, s / 100, v / 100)
        elif space == "HSL":
            h, s, l = vals
            r, g, b = cm.hsl_to_rgb(h, s / 100, l / 100)
        elif space == "YUV":
            y, u, v = vals
            r, g, b = cm.yuv_to_rgb(y / 100, u, v)
        elif space == "YIQ":
            y, i, q = vals
            r, g, b = cm.yiq_to_rgb(y / 100, i, q)
        elif space == "YCbCr":
            y, cb, cr = vals
            r, g, b = cm.ycbcr_to_rgb(y / 100, cb, cr)

        self.rgb = tuple(map(clamp, (r, g, b)))
        self._update_all_from_rgb()
        self.updating = False

    def _update_all_from_rgb(self):
        """
        Přepočítá všechny barevné prostory z RGB
        a aktualizuje uživatelské rozhraní.
        """
        r, g, b = self.rgb

        for c, v in zip("RGB", self.rgb):
            self.rgb_sliders[c].setValue(int(v * 255))
            self.rgb_labels[c].setText(str(int(v * 255)))

        self._set("CMY", [v * 100 for v in cm.rgb_to_cmy(r, g, b)])
        h, s, v = cm.rgb_to_hsv(r, g, b)
        self._set("HSV", (h, s * 100, v * 100))
        h, s, l = cm.rgb_to_hsl(r, g, b)
        self._set("HSL", (h, s * 100, l * 100))
        y, u, v = cm.rgb_to_yuv(r, g, b)
        self._set("YUV", (y * 100, u, v))
        y, i, q = cm.rgb_to_yiq(r, g, b)
        self._set("YIQ", (y * 100, i, q))
        y, cb, cr = cm.rgb_to_ycbcr(r, g, b)
        self._set("YCbCr", (y * 100, cb, cr))

        color = QColor(int(r * 255), int(g * 255), int(b * 255))
        brightness = r * 0.299 + g * 0.587 + b * 0.114
        text_color = "#000000" if brightness > 0.5 else "#ffffff"

        self.preview.setStyleSheet(
            f"background:{color.name()}; color:{text_color};"
        )
        self.preview.setText(color.name().upper())
        self.html_label.setText(color.name().upper())

    def _set(self, space, values):
        """
        Nastaví hodnoty do vstupních polí daného prostoru.
        """
        for f, v in zip(self.fields[space], values):
            f.setValue(v)

    def _copy_space(self, space):
        """
        Zkopíruje hodnoty daného barevného prostoru do schránky.
        """
        values = []
        for f in self.fields[space]:
            t = f"{f.value():.2f}"
            if f.suffix():
                t += "%"
            values.append(t)
        QApplication.clipboard().setText(f"{space}({', '.join(values)})")

    def _copy_rgb(self):
        """
        Zkopíruje RGB hodnoty ve formátu RGB(r, g, b).
        """
        r = self.rgb_sliders["R"].value()
        g = self.rgb_sliders["G"].value()
        b = self.rgb_sliders["B"].value()
        QApplication.clipboard().setText(f"RGB({r}, {g}, {b})")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = ColorPicker()
    w.show()
    sys.exit(app.exec())
