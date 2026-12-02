"""Replaceable multi-engine OCR adapter architecture (EN / KN / HI / TA / TE)."""

from __future__ import annotations

import shutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pytesseract
from PIL import Image

from database.models import BoundingBox, WordToken
from preprocessing.image_enhancement import enhance_for_ocr
from preprocessing.image_processor import auto_rotate_upright, load_image_bgr


def find_tesseract_executable() -> Optional[str]:
    """Locate tesseract binary in PATH or standard Windows installation folders."""
    on_path = shutil.which("tesseract")
    if on_path:
        return on_path
    candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    return None


class BaseOCRAdapter(ABC):
    """Interface allowing OCR engines (Tesseract, PaddleOCR, Arjuna OCR) to swap cleanly."""

    engine_name: str = "base"
    license_info: str = "Unknown"

    @abstractmethod
    def is_available(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def recognize_image(
        self,
        image_path: Path,
        page_number: int = 1,
        requested_langs: Optional[List[str]] = None,
        enable_preprocessing: bool = True,
    ) -> Tuple[str, List[WordToken], float, Optional[str]]:
        raise NotImplementedError


class TesseractOCRAdapter(BaseOCRAdapter):
    engine_name = "Tesseract-OCR"
    license_info = "Apache-2.0"

    def is_available(self) -> bool:
        return find_tesseract_executable() is not None

    def get_installed_languages(self) -> List[str]:
        exe = find_tesseract_executable()
        if not exe:
            return []
        pytesseract.pytesseract.tesseract_cmd = exe
        try:
            return pytesseract.get_languages(config="")
        except Exception:
            return []

    def recognize_image(
        self,
        image_path: Path,
        page_number: int = 1,
        requested_langs: Optional[List[str]] = None,
        enable_preprocessing: bool = True,
    ) -> Tuple[str, List[WordToken], float, Optional[str]]:
        exe = find_tesseract_executable()
        if not exe:
            return (
                "",
                [],
                0.0,
                "Tesseract OCR executable was not found on this machine. Digital PDFs still "
                "extract text natively via PyMuPDF, while scanned images require Tesseract-OCR "
                "with eng/kan/hin/tam/tel language packs.",
            )

        pytesseract.pytesseract.tesseract_cmd = exe
        available_langs = set(self.get_installed_languages())
        desired = requested_langs or ["eng", "kan", "hin", "tam", "tel", "mal"]
        active_langs = [lang for lang in desired if lang in available_langs]
        if not active_langs:
            active_langs = ["eng"] if "eng" in available_langs else list(available_langs)[:1]
        if not active_langs:
            return "", [], 0.0, "Tesseract is installed but no language traineddata files were found."

        lang_arg = "+".join(active_langs)
        warning: Optional[str] = None
        missing_desired = [lang for lang in desired if lang not in available_langs]
        if missing_desired:
            warning = (
                f"Tesseract language pack(s) not installed: {', '.join(missing_desired)}. "
                f"Running with: {lang_arg}."
            )

        enhanced_arr = None
        if enable_preprocessing:
            bgr = load_image_bgr(image_path)
            upright = auto_rotate_upright(bgr)
            enhanced_arr = enhance_for_ocr(upright)
            ocr_input = Image.fromarray(enhanced_arr)
            orig_w, orig_h = Image.open(image_path).size
            proc_w, proc_h = ocr_input.size
            scale_x = orig_w / float(proc_w)
            scale_y = orig_h / float(proc_h)
        else:
            ocr_input = Image.open(image_path)
            scale_x = 1.0
            scale_y = 1.0

        def _run_tesseract(img_pil: Image.Image, psm_cfg: str) -> Tuple[str, List[WordToken], float]:
            data = pytesseract.image_to_data(
                img_pil,
                lang=lang_arg,
                config=psm_cfg,
                output_type=pytesseract.Output.DICT,
            )
            toks: List[WordToken] = []
            confs: List[float] = []
            w_out: List[str] = []
            n_items = len(data.get("text", []))
            for i in range(n_items):
                word = str(data["text"][i]).strip()
                try:
                    conf = float(data["conf"][i])
                except (TypeError, ValueError):
                    conf = -1.0
                if not word or conf < 0:
                    continue
                x = int(round(int(data["left"][i]) * scale_x))
                y = int(round(int(data["top"][i]) * scale_y))
                w = max(1, int(round(int(data["width"][i]) * scale_x)))
                h = max(1, int(round(int(data["height"][i]) * scale_y)))
                toks.append(
                    WordToken(
                        text=word,
                        page_number=page_number,
                        bbox=BoundingBox(x=x, y=y, width=w, height=h, page_number=page_number),
                        confidence=conf,
                        source="tesseract",
                    )
                )
                confs.append(conf)
                w_out.append(word)
            m_conf = round(sum(confs) / len(confs), 2) if confs else 0.0
            f_txt = pytesseract.image_to_string(img_pil, lang=lang_arg, config=psm_cfg)
            if not f_txt.strip() and w_out:
                f_txt = " ".join(w_out)
            return f_txt, toks, m_conf

        full_text, tokens, mean_conf = _run_tesseract(ocr_input, "--oem 3 --psm 3")

        # Rescue pass for heavy scan noise / low contrast / dense tabular layouts
        if (mean_conf < 68.0 or len(tokens) < 12) and enhanced_arr is not None:
            import cv2

            adapt = cv2.adaptiveThreshold(
                enhanced_arr,
                255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                31,
                12,
            )
            txt2, toks2, conf2 = _run_tesseract(Image.fromarray(adapt), "--oem 3 --psm 6")
            score1 = mean_conf * min(1.0, len(tokens) / 20.0)
            score2 = conf2 * min(1.0, len(toks2) / 20.0)
            if score2 > score1 or (len(txt2.strip()) > len(full_text.strip()) * 1.25 and conf2 >= mean_conf - 4.0):
                full_text, tokens, mean_conf = txt2, toks2, conf2

        return full_text, tokens, mean_conf, warning


def get_ocr_adapter_catalogue() -> List[Dict[str, str]]:
    """Inventory of OCR engines, target languages, and verified license status."""
    tess_available = find_tesseract_executable() is not None
    return [
        {
            "engine": "PyMuPDF Text & Word Coordinates",
            "languages": "All Unicode scripts (EN/KN/HI/TA/TE/ML)",
            "status": "Active (Digital PDFs)",
            "license": "AGPL-3.0 / Commercial dual-license",
        },
        {
            "engine": "Tesseract OCR",
            "languages": "eng, kan, hin, tam, tel, mal",
            "status": "Active" if tess_available else "Binary not installed locally",
            "license": "Apache-2.0",
        },
        {
            "engine": "PaddleOCR (Candidate Adapter)",
            "languages": "English, Devanagari (Hindi), Tamil, Telugu",
            "status": "Evaluation / Optional install",
            "license": "Apache-2.0",
        },
        {
            "engine": "Arjuna OCR (Candidate Kannada Adapter)",
            "languages": "Kannada",
            "status": "Evaluation / License review required",
            "license": "Verify upstream weights license before production",
        },
    ]


def get_ocr_status() -> Dict[str, object]:
    """Return Tesseract availability and installed language packs for all 5 languages."""
    adapter = TesseractOCRAdapter()
    exe = find_tesseract_executable()
    if not exe:
        return {
            "tesseract_available": False,
            "executable": None,
            "languages": [],
            "supports_english": False,
            "supports_kannada": False,
            "supports_hindi": False,
            "supports_tamil": False,
            "supports_telugu": False,
            "supports_malayalam": False,
        }
    langs = adapter.get_installed_languages()
    return {
        "tesseract_available": True,
        "executable": exe,
        "languages": langs,
        "supports_english": "eng" in langs,
        "supports_kannada": "kan" in langs,
        "supports_hindi": "hin" in langs,
        "supports_tamil": "tam" in langs,
        "supports_telugu": "tel" in langs,
        "supports_malayalam": "mal" in langs,
    }


def run_tesseract_ocr(
    image_path: Path,
    page_number: int = 1,
    requested_langs: Optional[List[str]] = None,
    enable_preprocessing: bool = True,
) -> Tuple[str, List[WordToken], float, Optional[str]]:
    adapter = TesseractOCRAdapter()
    return adapter.recognize_image(
        image_path=image_path,
        page_number=page_number,
        requested_langs=requested_langs,
        enable_preprocessing=enable_preprocessing,
    )
