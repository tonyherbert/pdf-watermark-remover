"""Main application window."""
import sys
import subprocess
from pathlib import Path

import pikepdf
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFileDialog, QMessageBox, QInputDialog,
    QListWidget, QListWidgetItem, QLineEdit, QProgressBar,
)
from PyQt5.QtCore import Qt, QSize, QSettings
from PyQt5.QtGui import QPixmap, QImage, QIcon

import watermark
from .utils import format_size, pages_to_range_str, parse_page_range
from .workers import DetectionWorker, PreviewWorker, CleanWorker
from .dialogs import PreviewDialog


class PDFDropWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF Watermark Remover")
        self.setAcceptDrops(True)
        self.resize(500, 500)

        self._selected_pdf = None
        self._pdf_password = ""
        self._detected_watermarks = {}
        self._last_output_path = None
        self._input_size = 0
        self._detection_worker = None
        self._preview_worker = None
        self._clean_worker = None
        self._settings = QSettings("PDFWatermarkRemover", "app")

        self._build_ui()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(8)

        self.label = QLabel("Glissez-déposez un PDF ici\nou cliquez pour choisir un fichier.")
        self.label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label)

        self.button = QPushButton("Choisir un fichier PDF")
        self.button.clicked.connect(self.open_file_dialog)
        layout.addWidget(self.button)

        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.hide()
        layout.addWidget(self.status_label)

        self.wm_header = QLabel("Filigranes détectés — sélectionnez ceux à supprimer :")
        self.wm_header.hide()
        layout.addWidget(self.wm_header)

        self.wm_list = QListWidget()
        self.wm_list.setMaximumHeight(200)
        self.wm_list.hide()
        layout.addWidget(self.wm_list)

        wm_btn_row = QHBoxLayout()
        self.select_all_btn = self._hidden_btn("Tout sélectionner", self._select_all, wm_btn_row)
        self.deselect_all_btn = self._hidden_btn("Tout désélectionner", self._deselect_all, wm_btn_row)
        self.preview_btn = self._hidden_btn("Aperçu avant/après", self._start_preview, wm_btn_row)
        layout.addLayout(wm_btn_row)

        page_row = QHBoxLayout()
        self.pages_label = QLabel("Pages à traiter :")
        self.pages_label.hide()
        page_row.addWidget(self.pages_label)
        self.pages_input = QLineEdit()
        self.pages_input.setPlaceholderText("ex : 1-5, 10, 20-39  (vide = toutes)")
        self.pages_input.hide()
        page_row.addWidget(self.pages_input)
        layout.addLayout(page_row)

        out_row = QHBoxLayout()
        self.out_label = QLabel("Enregistrer dans :")
        self.out_label.hide()
        out_row.addWidget(self.out_label)
        self.out_input = QLineEdit()
        self.out_input.hide()
        out_row.addWidget(self.out_input)
        self.out_browse_btn = QPushButton("Parcourir…")
        self.out_browse_btn.clicked.connect(self._browse_output_dir)
        self.out_browse_btn.hide()
        out_row.addWidget(self.out_browse_btn)
        layout.addLayout(out_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)

        self.clean_button = QPushButton("Nettoyer le PDF")
        self.clean_button.clicked.connect(self.clean_pdf)
        self.clean_button.setEnabled(False)
        layout.addWidget(self.clean_button)

        self.size_label = QLabel("")
        self.size_label.setAlignment(Qt.AlignCenter)
        self.size_label.hide()
        layout.addWidget(self.size_label)

        self.open_button = QPushButton("Ouvrir le PDF nettoyé")
        self.open_button.clicked.connect(self._open_result)
        self.open_button.hide()
        layout.addWidget(self.open_button)

        self.setLayout(layout)

    @staticmethod
    def _hidden_btn(label: str, slot, row: QHBoxLayout) -> QPushButton:
        btn = QPushButton(label)
        btn.clicked.connect(slot)
        btn.hide()
        row.addWidget(btn)
        return btn

    # ── Panels visibility helpers ─────────────────────────────────────────────

    @property
    def _detection_widgets(self):
        return (self.wm_header, self.wm_list, self.select_all_btn,
                self.deselect_all_btn, self.preview_btn,
                self.pages_label, self.pages_input,
                self.out_label, self.out_input, self.out_browse_btn)

    def _hide_all_panels(self):
        for w in (*self._detection_widgets,
                  self.open_button, self.progress_bar, self.size_label):
            w.hide()

    # ── Drag & drop ───────────────────────────────────────────────────────────

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            url = event.mimeData().urls()[0].toLocalFile()
            if url.lower().endswith('.pdf'):
                event.acceptProposedAction()

    def dropEvent(self, event):
        url = event.mimeData().urls()[0].toLocalFile()
        self.set_selected_pdf(url)

    def open_file_dialog(self):
        last_dir = self._settings.value("last_dir", str(Path.home()))
        path, _ = QFileDialog.getOpenFileName(
            self, "Choisir un PDF", last_dir, "PDF Files (*.pdf)"
        )
        if path:
            self._settings.setValue("last_dir", str(Path(path).parent))
            self.set_selected_pdf(path)

    def _browse_output_dir(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Choisir le dossier de sortie", self.out_input.text()
        )
        if folder:
            self.out_input.setText(folder)

    # ── File selection & detection ────────────────────────────────────────────

    def set_selected_pdf(self, file_path: str):
        self._selected_pdf = file_path
        self._pdf_password = ""
        self.label.setText(f"PDF sélectionné :\n{Path(file_path).name}")
        self.status_label.setText("Détection des filigranes en cours…")
        self.status_label.show()
        self._hide_all_panels()
        self.wm_list.clear()
        self.pages_input.clear()
        self.clean_button.setEnabled(False)
        self.button.setEnabled(False)
        self._start_detection()

    def _start_detection(self):
        self._detection_worker = DetectionWorker(self._selected_pdf, self._pdf_password)
        self._detection_worker.finished.connect(self._on_detection_done)
        self._detection_worker.error.connect(self._on_detection_error)
        self._detection_worker.password_required.connect(self._on_password_required)
        self._detection_worker.start()

    def _on_password_required(self):
        password, ok = QInputDialog.getText(
            self, "PDF protégé",
            "Ce PDF est protégé par un mot de passe :",
            QLineEdit.Password,
        )
        if ok and password:
            self._pdf_password = password
            self.status_label.setText("Vérification du mot de passe…")
            self._start_detection()
        else:
            self.button.setEnabled(True)
            self.status_label.setText("Ouverture annulée.")

    def _on_detection_done(self, watermarks: dict):
        self.button.setEnabled(True)
        self._detected_watermarks = watermarks

        if not watermarks:
            self.status_label.setText("Aucun filigrane détecté dans ce fichier.")
            return

        if watermark.NO_TEXT_KEY in watermarks:
            self.wm_list.setIconSize(QSize(72, 96))

        for text, pages in watermarks.items():
            page_preview = f"{len(pages)} page(s) : {pages[:5]}"
            if len(pages) > 5:
                page_preview += "…"
            label = (
                f"Filigrane vectoriel  —  {page_preview}"
                if text == watermark.NO_TEXT_KEY
                else f'"{text}"  —  {page_preview}'
            )
            item = QListWidgetItem(label)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked)
            item.setData(Qt.UserRole, text)
            if text == watermark.NO_TEXT_KEY and pages:
                icon = self._render_thumbnail(pages[0])
                if icon:
                    item.setIcon(icon)
            self.wm_list.addItem(item)

        n = len(watermarks)
        self.status_label.setText(
            f"{n} filigrane{'s' if n > 1 else ''} unique{'s' if n > 1 else ''} "
            f"détecté{'s' if n > 1 else ''}."
        )
        all_pages = sorted({p for pages in watermarks.values() for p in pages})
        self.pages_input.setText(pages_to_range_str(all_pages))
        self.out_input.setText(str(Path(self._selected_pdf).parent))

        for w in self._detection_widgets:
            w.show()
        self.clean_button.setEnabled(True)

    def _on_detection_error(self, msg: str):
        self.button.setEnabled(True)
        self.status_label.setText("Erreur lors de la détection.")
        QMessageBox.critical(self, "Erreur", f"Erreur lors de la détection :\n{msg}")

    def _render_thumbnail(self, page_num: int, width=72, height=96):
        try:
            import fitz
            doc = fitz.open(self._selected_pdf)
            page = doc[page_num - 1]
            zoom = min(width / page.rect.width, height / page.rect.height)
            pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
            img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
            doc.close()
            return QIcon(QPixmap.fromImage(img))
        except Exception:
            return None

    # ── Preview ───────────────────────────────────────────────────────────────

    def _start_preview(self):
        all_pages = sorted({p for pages in self._detected_watermarks.values() for p in pages})
        if not all_pages:
            return
        self.preview_btn.setEnabled(False)
        self.preview_btn.setText("Chargement…")
        self._preview_worker = PreviewWorker(
            self._selected_pdf, all_pages[0], self._pdf_password
        )
        self._preview_worker.finished.connect(self._on_preview_done)
        self._preview_worker.error.connect(self._on_preview_error)
        self._preview_worker.start()

    def _on_preview_done(self, before: bytes, after: bytes):
        self.preview_btn.setEnabled(True)
        self.preview_btn.setText("Aperçu avant/après")
        PreviewDialog(before, after, parent=self).exec_()

    def _on_preview_error(self, msg: str):
        self.preview_btn.setEnabled(True)
        self.preview_btn.setText("Aperçu avant/après")
        QMessageBox.critical(self, "Erreur aperçu", msg)

    # ── Checkbox helpers ──────────────────────────────────────────────────────

    def _select_all(self):
        for i in range(self.wm_list.count()):
            self.wm_list.item(i).setCheckState(Qt.Checked)

    def _deselect_all(self):
        for i in range(self.wm_list.count()):
            self.wm_list.item(i).setCheckState(Qt.Unchecked)

    # ── Clean ─────────────────────────────────────────────────────────────────

    def clean_pdf(self):
        selected_texts = {
            self.wm_list.item(i).data(Qt.UserRole)
            for i in range(self.wm_list.count())
            if self.wm_list.item(i).checkState() == Qt.Checked
        }
        if not selected_texts:
            QMessageBox.warning(self, "Aucune sélection",
                                "Veuillez sélectionner au moins un filigrane à supprimer.")
            return

        with pikepdf.open(self._selected_pdf, password=self._pdf_password) as _pdf:
            total_pages = len(_pdf.pages)
        try:
            pages_filter = parse_page_range(self.pages_input.text(), total_pages)
        except ValueError as e:
            QMessageBox.warning(self, "Plage de pages invalide", str(e))
            return

        input_path = Path(self._selected_pdf)
        out_dir = Path(self.out_input.text().strip() or str(input_path.parent))

        if not out_dir.exists():
            reply = QMessageBox.question(
                self, "Dossier inexistant",
                f"Le dossier n'existe pas :\n{out_dir}\n\nVoulez-vous le créer ?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return
            out_dir.mkdir(parents=True, exist_ok=True)

        output_path = out_dir / (input_path.stem + "_clean.pdf")
        if output_path.exists():
            reply = QMessageBox.question(
                self, "Fichier existant",
                f"{output_path.name} existe déjà.\nVoulez-vous le remplacer ?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

        texts_arg = (
            None if selected_texts == set(self._detected_watermarks.keys())
            else selected_texts
        )
        self._last_output_path = output_path
        self._input_size = input_path.stat().st_size

        self.clean_button.setEnabled(False)
        self.button.setEnabled(False)
        self.open_button.hide()
        self.size_label.hide()
        self.progress_bar.setValue(0)
        self.progress_bar.show()
        self.status_label.setText("Nettoyage en cours…")

        self._clean_worker = CleanWorker(
            input_path, output_path, texts_arg, pages_filter, self._pdf_password
        )
        self._clean_worker.progress.connect(self._on_clean_progress)
        self._clean_worker.finished.connect(self._on_clean_done)
        self._clean_worker.error.connect(self._on_clean_error)
        self._clean_worker.start()

    def _on_clean_progress(self, current: int, total: int):
        self.progress_bar.setValue(int(current / total * 100))
        self.status_label.setText(f"Nettoyage en cours… page {current} / {total}")

    def _on_clean_done(self, count: int):
        self.clean_button.setEnabled(True)
        self.button.setEnabled(True)
        self.progress_bar.setValue(100)
        self.status_label.setText(f"Terminé — {count} page(s) modifiée(s).")
        if self._last_output_path and self._last_output_path.exists():
            out_size = self._last_output_path.stat().st_size
            delta = int((1 - out_size / self._input_size) * 100) if self._input_size else 0
            self.size_label.setText(
                f"{format_size(self._input_size)}  →  {format_size(out_size)}"
                + (f"  (-{delta}%)" if delta > 0 else "")
            )
            self.size_label.show()
        self.open_button.show()

    def _on_clean_error(self, msg: str):
        self.clean_button.setEnabled(True)
        self.button.setEnabled(True)
        self.progress_bar.hide()
        self.status_label.setText("Erreur lors du nettoyage.")
        QMessageBox.critical(self, "Erreur", f"Erreur lors du traitement :\n{msg}")

    def _open_result(self):
        if self._last_output_path and self._last_output_path.exists():
            subprocess.run(["open", str(self._last_output_path)])


def main():
    app = QApplication(sys.argv)
    window = PDFDropWidget()
    window.show()
    sys.exit(app.exec_())
