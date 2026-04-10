"""Background QThread workers for detection, preview and cleaning."""
from pathlib import Path

import pikepdf
from PyQt5.QtCore import QThread, pyqtSignal

import watermark


class DetectionWorker(QThread):
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    password_required = pyqtSignal()

    def __init__(self, file_path: str, password: str = ""):
        super().__init__()
        self.file_path = file_path
        self.password = password

    def run(self):
        try:
            self.finished.emit(
                watermark.detect_all_watermarks(Path(self.file_path), password=self.password)
            )
        except pikepdf.PasswordError:
            self.password_required.emit()
        except Exception as e:
            self.error.emit(str(e))


class PreviewWorker(QThread):
    finished = pyqtSignal(bytes, bytes)   # before_png, after_png
    error = pyqtSignal(str)

    def __init__(self, file_path: str, page_num: int, password: str = ""):
        super().__init__()
        self.file_path = file_path
        self.page_num = page_num
        self.password = password

    def run(self):
        try:
            before, after = watermark.render_page_comparison(
                Path(self.file_path), self.page_num, password=self.password
            )
            self.finished.emit(before, after)
        except Exception as e:
            self.error.emit(str(e))


class CleanWorker(QThread):
    progress = pyqtSignal(int, int)   # current_page, total_pages
    finished = pyqtSignal(int)        # pages_modified
    error = pyqtSignal(str)

    def __init__(self, input_path, output_path, texts_to_remove,
                 pages_filter, password: str = ""):
        super().__init__()
        self.input_path = input_path
        self.output_path = output_path
        self.texts_to_remove = texts_to_remove
        self.pages_filter = pages_filter
        self.password = password

    def run(self):
        try:
            count = watermark.remove_watermarks(
                self.input_path,
                self.output_path,
                texts_to_remove=self.texts_to_remove,
                pages_filter=self.pages_filter,
                password=self.password,
                verbose=False,
                progress_callback=lambda cur, tot: self.progress.emit(cur, tot),
            )
            self.finished.emit(count)
        except Exception as e:
            self.error.emit(str(e))
