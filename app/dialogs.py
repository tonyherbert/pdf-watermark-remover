"""Qt dialogs."""
from PyQt5.QtWidgets import QDialog, QHBoxLayout, QVBoxLayout, QLabel, QScrollArea
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap


class PreviewDialog(QDialog):
    """Side-by-side before/after watermark preview."""

    def __init__(self, before_png: bytes, after_png: bytes, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Aperçu avant / après")
        self.resize(720, 520)

        layout = QHBoxLayout()
        layout.setSpacing(12)

        for title, png_bytes in [("Avant", before_png), ("Après", after_png)]:
            col = QVBoxLayout()

            lbl_title = QLabel(title)
            lbl_title.setAlignment(Qt.AlignCenter)
            font = lbl_title.font()
            font.setBold(True)
            lbl_title.setFont(font)
            col.addWidget(lbl_title)

            pixmap = QPixmap()
            pixmap.loadFromData(png_bytes)
            lbl_img = QLabel()
            lbl_img.setPixmap(pixmap)
            lbl_img.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

            scroll = QScrollArea()
            scroll.setWidget(lbl_img)
            scroll.setWidgetResizable(False)
            col.addWidget(scroll)

            layout.addLayout(col)

        self.setLayout(layout)
