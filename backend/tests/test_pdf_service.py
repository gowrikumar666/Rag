from io import BytesIO

import pytest
from fastapi import HTTPException, UploadFile

from app.services.pdf_service import extract_pdf


@pytest.mark.asyncio
async def test_rejects_non_pdf_upload() -> None:
    upload = UploadFile(filename="notes.txt", file=BytesIO(b"plain text"))

    with pytest.raises(HTTPException) as error:
        await extract_pdf(upload, 1000)

    assert error.value.status_code == 415


@pytest.mark.asyncio
async def test_rejects_upload_over_limit() -> None:
    upload = UploadFile(filename="large.pdf", file=BytesIO(b"%PDF-" + b"a" * 20))

    with pytest.raises(HTTPException) as error:
        await extract_pdf(upload, 10)

    assert error.value.status_code == 413