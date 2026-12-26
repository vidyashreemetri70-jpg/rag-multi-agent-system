from pathlib import Path
from pypdf import PdfReader
from docx import Document
import csv


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        reader = PdfReader(file_path)
        pages = []

        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                pages.append(page_text)

        return "\n".join(pages)

    elif extension == ".docx":
        document = Document(file_path)
        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        return "\n".join(paragraphs)

    elif extension == ".txt":
        return path.read_text(encoding="utf-8")

    elif extension == ".csv":
        rows = []

        with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file)

            for row in reader:
                rows.append(" | ".join(row))

        return "\n".join(rows)

    else:
        raise ValueError(
            f"Unsupported file type: {extension}. "
            "Supported types are PDF, DOCX, TXT and CSV."
        )


def clean_text(text: str) -> str:
    return " ".join(text.split()).strip()
