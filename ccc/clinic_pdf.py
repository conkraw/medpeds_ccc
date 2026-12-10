"""Read clinic visit totals from the program's ACGME pivot-table PDF.

The reader never assigns roster identities or saves totals. Scanned exports
are read locally with Tesseract and returned for review before saving.
"""

from __future__ import annotations

import csv
from datetime import date
import hashlib
from io import BytesIO, StringIO
import os
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import tempfile
import time
from typing import Any

from PIL import Image
import pdfplumber
from pypdf import PdfReader

from ccc.model import ValidationError


MAX_BYTES = 15 * 1024 * 1024
MAX_PAGES = 5
MAX_IMAGE_PIXELS = 25_000_000
MAX_ROWS = 500
MAX_OCR_SECONDS = 35
_CREDENTIAL = re.compile(r"^(?:M\.?\s*D\.?|D\.?\s*O\.?|MBBS|MBChB|Ph\.?\s*D\.?)$", re.I)
_VISITS = re.compile(r"\bChecked\s+Out\s+Visits\b", re.I)
_AGE = {
    "adult": re.compile(r"\bChecked\s+Out\s+Visits\s*[-\u2013\u2014]?\s*Adult\b", re.I),
    "pediatric": re.compile(r"\bChecked\s+Out\s+Visits\s*[-\u2013\u2014]?\s*Pediatric(?:s)?\b", re.I),
}


def _name(value: str) -> str:
    value = re.sub(r"^[^\w]+", "", value.strip()).strip(" |")
    parts = [part.strip() for part in value.split(",") if part.strip()]
    parts = [part for part in parts if not _CREDENTIAL.fullmatch(part)]
    return ", ".join(parts)


def _integer(value: str) -> int | None:
    value = value.strip()
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)", value):
        return None
    result = int(value.replace(",", ""))
    return result if result <= 1_000_000 else None


def _date_hint(filename: str) -> tuple[str | None, str]:
    """A filename date is only a proposed as-of date, never a slicer value."""
    name = Path(str(filename)).name
    values = set()
    for value in re.findall(r"(?<!\d)20\d{2}-\d{2}-\d{2}(?!\d)", name):
        try:
            values.add(date.fromisoformat(value).isoformat())
        except ValueError:
            pass
    months = "January February March April May June July August September October November December".split()
    expression = r"\b(" + "|".join(months) + r")\s+(\d{1,2})(?:,)?\s+(20\d{2})\b"
    for month, day, year in re.findall(expression, name, re.I):
        try:
            number = next(i for i, word in enumerate(months, 1) if word.casefold() == month.casefold())
            values.add(date(int(year), number, int(day)).isoformat())
        except (StopIteration, ValueError):
            pass
    return (next(iter(values)), "filename") if len(values) == 1 else (None, "")


def _lines(words: list[dict]) -> list[list[dict]]:
    lines = []
    for word in sorted(words, key=lambda item: ((item["top"] + item["bottom"]) / 2, item["x0"])):
        center = (word["top"] + word["bottom"]) / 2
        height = max(1, word["bottom"] - word["top"])
        if not lines or abs(center - lines[-1][0]) > max(2, height * .55):
            lines.append([center, [word]])
        else:
            lines[-1][1].append(word)
    return [sorted(line, key=lambda item: item["x0"]) for _, line in lines]


def _line_text(words: list[dict]) -> tuple[str, list[tuple[int, int, dict]]]:
    text, spans = "", []
    for word in words:
        if text:
            text += " "
        first = len(text)
        text += word["text"].strip()
        spans.append((first, len(text), word))
    return text, spans


def _bbox(spans: list[tuple], match: Any) -> tuple[float, float, float]:
    selected = [word for first, last, word in spans if first < match.end() and last > match.start()]
    return min(word["x0"] for word in selected), max(word["x1"] for word in selected), max(word["bottom"] for word in selected)


def _headers(lines: list[list[dict]]) -> tuple[list[float], float] | None:
    for words in lines:
        text, spans = _line_text(words)
        adult, pediatric = _AGE["adult"].search(text), _AGE["pediatric"].search(text)
        if not adult or not pediatric:
            continue
        total = next((match for match in _VISITS.finditer(text)
                      if not any(match.start() >= age.start() and match.end() <= age.end()
                                 for age in (adult, pediatric))), None)
        if not total:
            continue
        boxes = [_bbox(spans, match) for match in (adult, pediatric, total)]
        centers = [(first + last) / 2 for first, last, _ in boxes]
        if not centers[0] < centers[1] < centers[2]:
            raise ValidationError("The clinic PDF's count columns are not in the expected order. Use an export with Adult, Pediatric and total checked-out visit columns.")
        width1, width2 = centers[1] - centers[0], centers[2] - centers[1]
        edges = [centers[0] - width1 / 2, (centers[0] + centers[1]) / 2,
                 (centers[1] + centers[2]) / 2, centers[2] + width2 / 2]
        return edges, max(box[2] for box in boxes)
    return None


def _rows(words: list[dict], *, image: bool) -> list[dict]:
    lines = _lines(words)
    header = _headers(lines)
    if header is None:
        return []
    edges, header_bottom = header
    rows = []
    for line in lines:
        if min(word["top"] for word in line) <= header_bottom:
            continue
        names = [word for word in line if (word["x0"] + word["x1"]) / 2 < edges[0]]
        columns = [[word for word in line if edges[i] <= (word["x0"] + word["x1"]) / 2 < edges[i + 1]]
                   for i in range(3)]
        if not names or not any(columns):
            continue
        resident_name = _name(" ".join(word["text"] for word in names))
        if (not resident_name or not any(char.isalpha() for char in resident_name)
                or re.fullmatch(r"(?:grand\s+)?total(?:s)?", resident_name, re.I)):
            continue
        issues = []
        counts = []
        for label, column in zip(("Adult", "Pediatric", "Total"), columns):
            value = _integer(" ".join(word["text"] for word in column))
            counts.append(value)
            if value is None:
                issues.append(f"{label} count could not be read. Check the PDF and enter it.")
            elif image and any(word.get("confidence", 0) < 85 for word in column):
                issues.append(f"Check the {label.lower()} count against the PDF because the image reading is uncertain.")
        if all(value is not None for value in counts) and counts[0] + counts[1] != counts[2]:
            issues.append("Adult and pediatric counts do not add up to the printed total. Check all three numbers against the PDF.")
        if image and any(word.get("confidence", 0) < 75 for word in names if any(char.isalpha() for char in word["text"])):
            issues.append("Check the resident name against the PDF because the image reading is uncertain.")
        rows.append({"resident_name": resident_name, "adult_clinic_count": counts[0],
                     "pediatric_clinic_count": counts[1], "total": counts[2], "issues": issues,
                     **({"_columns": columns, "_name_words": names} if image else {})})
        if len(rows) > MAX_ROWS:
            raise ValidationError("This clinic PDF contains too many rows. Upload a report with 500 or fewer residents.")
    return rows


def _ocr_words(image: Image.Image, executable: str, workspace: Path, deadline: float, *, digits: bool = False) -> list[dict]:
    if image.width * image.height > MAX_IMAGE_PIXELS:
        raise ValidationError("A page image in this clinic PDF is too large to read. Export a smaller PDF and try again.")
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ValidationError("Reading the clinic PDF took too long. Try a smaller report or enter the clinic totals in Yearly progress.")
    source = workspace / "page.png"
    image.convert("RGB").save(source, format="PNG")
    environment = os.environ.copy()
    environment["OMP_THREAD_LIMIT"] = "1"
    try:
        command = [executable, str(source), "stdout", "-l", "eng", "--psm", "6"]
        if digits:
            command += ["-c", "tessedit_char_whitelist=0123456789"]
        result = subprocess.run([*command, "tsv"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=min(12, remaining),
                                check=False, env=environment)
    except (OSError, subprocess.TimeoutExpired):
        raise ValidationError("The clinic PDF image could not be read in time. Try a smaller report or enter the totals in Yearly progress.") from None
    if result.returncode != 0 or len(result.stdout) > 4_000_000:
        raise ValidationError("The clinic PDF image reader could not finish. Check that tesseract-ocr and tesseract-ocr-eng are installed, then restart the app.")
    words = []
    try:
        for row in csv.DictReader(StringIO(result.stdout.decode("utf-8", errors="replace")), delimiter="\t"):
            text = row.get("text", "").strip()
            if not text:
                continue
            x, y, width, height = (float(row[key]) for key in ("left", "top", "width", "height"))
            words.append({"text": text, "x0": x, "x1": x + width, "top": y, "bottom": y + height,
                          "confidence": float(row["conf"])})
    except (ValueError, KeyError):
        raise ValidationError("The clinic PDF image reader returned an unreadable result. Try exporting the PDF again.") from None
    return words


def _image_rows(picture: Image.Image, executable: str, workspace: Path, deadline: float) -> list[dict]:
    rows = _rows(_ocr_words(picture, executable, workspace, deadline), image=True)
    if not rows:
        return []
    # Read numeric cells again without grid lines and name text. A normalized
    # vertical strip preserves row identity and gives slashed zero enough
    # resolution. These are OCR readings, never values inferred from totals.
    results = []
    for column in range(3):
        words = [word for row in rows for word in row["_columns"][column]]
        if not words:
            results.append({})
            continue
        height = median(word["bottom"] - word["top"] for word in words)
        if height <= 0:
            results.append({})
            continue
        right = median(word["x1"] for word in words) + round(height * .6)
        width = round(height * 5.63)
        strip = Image.new("L", (140, len(rows) * 42 + 20), 255)
        for index, row in enumerate(rows):
            cells = row["_columns"][column]
            anchors = cells or row["_name_words"]
            top = median(word["top"] for word in anchors) - round(height * .32)
            box = (max(0, round(right - width)), max(0, round(top)),
                   min(picture.width, round(right)), min(picture.height, round(top + height * 1.74)))
            crop = picture.crop(box).convert("L").resize((107, 33), Image.Resampling.LANCZOS)
            strip.paste(crop, (15, index * 42 + 10))
        strip = strip.resize((210, round(strip.height * 1.5)), Image.Resampling.LANCZOS)
        read = _ocr_words(strip, executable, workspace, deadline, digits=True)
        by_row = {}
        for word in read:
            index = int((word["top"] + word["bottom"]) / 2 / 63)
            if 0 <= index < len(rows):
                by_row.setdefault(index, []).append(word)
        results.append(by_row)
    keys = ("adult_clinic_count", "pediatric_clinic_count", "total")
    for index, row in enumerate(rows):
        issues = [issue for issue in row["issues"] if "resident name" in issue]
        for key, label, reading in zip(keys, ("adult", "pediatric", "total"), results):
            words = sorted(reading.get(index, []), key=lambda item: item["x0"])
            value = _integer(" ".join(word["text"] for word in words))
            original = row[key]
            if value is not None:
                row[key] = value
                if value != original:
                    issues.append(f"Image readings differed for the {label} count. Verify the displayed number against the PDF.")
                if any(word["confidence"] < 85 for word in words):
                    issues.append(f"Check the {label} count against the PDF because the image reading is uncertain.")
            else:
                issues.append(f"The {label} count could not be confirmed by the image reader. Check the PDF and enter the correct count.")
        counts = [row[key] for key in keys]
        if all(value is not None for value in counts) and counts[0] + counts[1] != counts[2]:
            issues.append("Adult and pediatric counts do not add up to the printed total. Check all three numbers against the PDF.")
        row["issues"] = issues
        row.pop("_columns", None)
        row.pop("_name_words", None)
    return rows


def _check_image_resources(page: Any) -> None:
    """Reject oversized image resources before their pixel data is decoded."""
    seen = set()
    def inspect(resources: Any, depth: int = 0) -> None:
        if not resources:
            return
        if depth > 8:
            raise ValidationError("The clinic PDF has a complex image layout. Export the clinic table as a single PDF page and try again.")
        resources = resources.get_object()
        objects = resources.get("/XObject")
        if not objects:
            return
        for reference in objects.get_object().values():
            identity = (getattr(reference, "idnum", None), getattr(reference, "generation", None))
            obj = reference.get_object()
            identity = identity if identity[0] is not None else id(obj)
            if identity in seen:
                continue
            seen.add(identity)
            if len(seen) > 100:
                raise ValidationError("The clinic PDF has too many image resources. Export the clinic table as a single PDF page and try again.")
            if obj.get("/Subtype") == "/Image":
                width, height = int(obj.get("/Width", 0)), int(obj.get("/Height", 0))
                if width * height > MAX_IMAGE_PIXELS:
                    raise ValidationError("A page image in this clinic PDF is too large to read. Export a smaller PDF and try again.")
            elif obj.get("/Subtype") == "/Form":
                inspect(obj.get("/Resources"), depth + 1)
    inspect(page.get("/Resources"))


def parse_clinic_pdf(data: bytes, filename: str = "") -> dict:
    """Return separate checked-out adult/pediatric totals for review.

    Each upload is a dated total, not an increment to existing clinic counts.
    The displayed date slicer does not establish the reporting period.
    """
    if not isinstance(data, bytes) or not data or not data.startswith(b"%PDF-"):
        raise ValidationError("Choose a clinic report saved as a PDF.")
    if len(data) > MAX_BYTES:
        raise ValidationError("The clinic PDF is larger than 15 MB. Export a smaller report and try again.")
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise ValidationError("The clinic PDF is password protected. Upload an unlocked PDF.")
        if not 1 <= len(reader.pages) <= MAX_PAGES:
            raise ValidationError("Upload a clinic PDF with one to five pages.")
        deadline = time.monotonic() + MAX_OCR_SECONDS
        all_rows = []
        method = "text"
        warnings = []
        with pdfplumber.open(BytesIO(data)) as pdf, tempfile.TemporaryDirectory(prefix="ccc-clinic-") as temporary:
            for number, page in enumerate(pdf.pages, 1):
                parsed = _rows(page.extract_words(x_tolerance=2, y_tolerance=3), image=False)
                if not parsed:
                    executable = shutil.which("tesseract")
                    if not executable:
                        raise ValidationError("This clinic PDF contains an image. Add tesseract-ocr and tesseract-ocr-eng to packages.txt, then reboot the app to enable image reading.")
                    method = "image"
                    candidates = []
                    # Native embedded images retain the report's original
                    # resolution, including small slashed-zero digits.
                    _check_image_resources(reader.pages[number - 1])
                    for item in reader.pages[number - 1].images:
                        picture = item.image
                        if picture.width * picture.height > MAX_IMAGE_PIXELS:
                            raise ValidationError("A page image in this clinic PDF is too large to read. Export a smaller PDF and try again.")
                        if picture.width >= 500 and picture.height >= 180:
                            candidates.append(picture)
                    candidates.sort(key=lambda item: item.width * item.height, reverse=True)
                    if len(candidates) > 4:
                        raise ValidationError("This clinic PDF has too many separate page images. Export the clinic table as a single PDF page and try again.")
                    for picture in candidates:
                        parsed.extend(_image_rows(picture, executable, Path(temporary), deadline))
                    if not parsed:
                        if page.width * page.height * (250 / 72) ** 2 > MAX_IMAGE_PIXELS:
                            raise ValidationError("The clinic PDF page is too large to read. Export it at a standard page size and try again.")
                        picture = page.to_image(resolution=250).original
                        parsed = _image_rows(picture, executable, Path(temporary), deadline)
                    if not parsed:
                        raise ValidationError(f"Clinic rows could not be read on page {number}. Use the visit-count table with Adult, Pediatric and total checked-out visit columns.")
                for row in parsed:
                    row["source_page"] = number
                    all_rows.append(row)
        # The same table can occur in both a background screenshot and a
        # higher-resolution overlay. Never add identical totals twice.
        unique = []
        seen = set()
        for row in all_rows:
            identity = (row["resident_name"], row["adult_clinic_count"], row["pediatric_clinic_count"], row["total"])
            if identity not in seen:
                seen.add(identity)
                row["row_id"] = hashlib.sha256(repr(identity).encode("utf-8")).hexdigest()[:20]
                unique.append(row)
        if not unique:
            raise ValidationError("No clinic visit rows were found in this PDF.")
        if len(unique) > MAX_ROWS:
            raise ValidationError("This clinic PDF contains too many rows. Upload a report with 500 or fewer residents.")
        names = [row["resident_name"].casefold() for row in unique]
        for row in unique:
            if names.count(row["resident_name"].casefold()) > 1:
                row["issues"].append("This name appears more than once with different totals. Choose the correct row before saving.")
        if method == "image":
            warnings.append("This PDF is an image. Review the resident matches and numbers against the PDF before saving. Image reading can confuse digits such as 0 and 8.")
        hint, hint_source = _date_hint(filename)
        if hint:
            warnings.append("The proposed reporting date comes from the filename. Confirm the period represented by these totals.")
        else:
            warnings.append("The PDF does not establish a reliable reporting date. Enter the date represented by these totals.")
        return {"rows": unique, "date_hint": hint, "date_hint_source": hint_source,
                "warnings": warnings, "method": method}
    except ValidationError:
        raise
    except Exception:
        raise ValidationError("This clinic PDF could not be read. Export the visit-count table as a PDF and try again.") from None
