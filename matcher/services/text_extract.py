"""Read text out of an uploaded PDF / DOCX (Django UploadedFile)."""
import io

import pypdf
from docx import Document


class ExtractionError(Exception):
    pass


def extract_text(uploaded_file):
    name = uploaded_file.name.lower()
    data = uploaded_file.read()
    uploaded_file.seek(0)

    if name.endswith('.pdf'):
        text = _from_pdf(data)
    elif name.endswith('.docx'):
        text = _from_docx(data)
    else:
        raise ExtractionError('Only PDF and DOCX files are supported.')

    if not text.strip():
        raise ExtractionError('Could not read any text from this file. '
                              'If it is a scanned PDF, try a text-based PDF or DOCX.')
    return text


def _from_pdf(data):
    try:
        reader = pypdf.PdfReader(io.BytesIO(data))
        return '\n'.join((page.extract_text() or '') for page in reader.pages)
    except Exception as e:
        raise ExtractionError(f'PDF reading failed: {e}')


def _from_docx(data):
    try:
        doc = Document(io.BytesIO(data))
        return '\n'.join(p.text for p in doc.paragraphs)
    except Exception as e:
        raise ExtractionError(f'DOCX reading failed: {e}')
