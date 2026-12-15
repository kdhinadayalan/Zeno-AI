from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import pymupdf
from docx import Document as DocxDocument
from openpyxl import load_workbook
from pptx import Presentation


@dataclass
class ExtractedSection:
    text: str
    page_no: Optional[int] = None
    slide_no: Optional[int] = None
    sheet_name: Optional[str] = None


def parse_document_file(file_path: Path, mime_type: str) -> tuple[List[ExtractedSection], int]:
    ext = file_path.suffix.lower()
    sections: List[ExtractedSection] = []

    if ext == ".pdf" or "pdf" in mime_type:
        doc = pymupdf.open(str(file_path))
        page_count = len(doc)
        for idx, page in enumerate(doc, start=1):
            txt = (page.get_text("text") or "").strip()
            if txt:
                sections.append(ExtractedSection(text=txt, page_no=idx))
            elif len(page.get_images()) > 0:
                sections.append(
                    ExtractedSection(
                        text=f"[Page {idx} appears scanned/image-only; text OCR is required to read embedded images.]",
                        page_no=idx,
                    )
                )
        doc.close()
        return sections, page_count

    if ext == ".docx" or "wordprocessingml" in mime_type:
        doc = DocxDocument(str(file_path))
        paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    paras.append(" | ".join(cells))
        combined = "\n".join(paras)
        if combined:
            sections.append(ExtractedSection(text=combined, page_no=1))
        return sections, max(1, len(paras) // 25 + 1)

    if ext == ".pptx" or "presentationml" in mime_type:
        prs = Presentation(str(file_path))
        for idx, slide in enumerate(prs.slides, start=1):
            parts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    t = shape.text_frame.text.strip()
                    if t:
                        parts.append(t)
                if shape.has_table:
                    for row in shape.table.rows:
                        cells = [c.text.strip() for c in row.cells if c.text.strip()]
                        if cells:
                            parts.append(" | ".join(cells))
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                notes = slide.notes_slide.notes_text_frame.text.strip()
                if notes:
                    parts.append(f"[Speaker Notes] {notes}")
            if parts:
                sections.append(ExtractedSection(text="\n".join(parts), slide_no=idx))
        return sections, len(prs.slides)

    if ext in (".xlsx", ".xlsm") or "spreadsheetml" in mime_type:
        wb = load_workbook(str(file_path), data_only=True)
        for sheet in wb.worksheets:
            rows_text = []
            for row in sheet.iter_rows(values_only=True):
                vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
                if vals:
                    rows_text.append(" | ".join(vals))
            if rows_text:
                sections.append(ExtractedSection(text="\n".join(rows_text), sheet_name=sheet.title))
        return sections, len(wb.worksheets)

    # Plain text / Markdown / CSV fallback
    raw = file_path.read_text(encoding="utf-8", errors="replace").strip()
    if raw:
        sections.append(ExtractedSection(text=raw, page_no=1))
    return sections, 1


def chunk_sections(
    sections: List[ExtractedSection],
    chunk_size: int = 900,
    overlap: int = 150,
) -> List[ExtractedSection]:
    chunks: List[ExtractedSection] = []
    for sec in sections:
        text = sec.text.strip()
        if not text:
            continue
        if len(text) <= chunk_size:
            chunks.append(sec)
            continue
        start = 0
        while start < len(text):
            end = min(len(text), start + chunk_size)
            piece = text[start:end].strip()
            if piece:
                chunks.append(
                    ExtractedSection(
                        text=piece,
                        page_no=sec.page_no,
                        slide_no=sec.slide_no,
                        sheet_name=sec.sheet_name,
                    )
                )
            if end >= len(text):
                break
            start = max(0, end - overlap)
    return chunks
