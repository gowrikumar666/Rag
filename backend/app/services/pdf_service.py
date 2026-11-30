from io import BytesIO

from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader

from app.services.chunking import PageText


async def extract_pdf(upload: UploadFile, max_bytes: int) -> tuple[list[PageText], int, bytes]:
    filename = upload.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Only PDF files are accepted.")

    content = await upload.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail="PDF exceeds the 20 MB upload limit.")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="The uploaded file is not a valid PDF.")

    try:
        reader = PdfReader(BytesIO(content), strict=True)
        if reader.is_encrypted:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Password-protected PDFs are not supported.")
        pages = [PageText(page=index + 1, text=page.extract_text() or "") for index, page in enumerate(reader.pages)]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Could not read this PDF. Check that it is not corrupted.") from exc

    if not any(page.text.strip() for page in pages):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No selectable text was found in the PDF. Scanned PDFs require OCR.")
    return pages, len(pages), content