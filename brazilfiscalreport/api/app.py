import json

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from brazilfiscalreport import __version__

from .document_detection import DOCUMENT_TYPES, DocumentDetectionError
from .service import PdfGenerationError, generate_pdf


def create_app():
    api = FastAPI(
        title="BrazilFiscalReport API",
        version=__version__,
        description="Generate Brazilian fiscal auxiliary PDFs from fiscal XML files.",
    )

    @api.get("/health")
    def health():
        return {"status": "ok", "version": __version__}

    @api.get("/v1/document-types")
    def document_types():
        return {"document_types": list(DOCUMENT_TYPES)}

    @api.post("/v1/pdf")
    async def create_pdf(
        xml: UploadFile = File(...),
        document_type: str = Form(None),
        options: str = Form("{}"),
        logo: UploadFile = File(None),
        stamp_logo: UploadFile = File(None),
    ):
        try:
            parsed_options = json.loads(options or "{}")
        except json.JSONDecodeError as error:
            raise HTTPException(status_code=422, detail="Invalid options JSON.") from error
        if not isinstance(parsed_options, dict):
            raise HTTPException(status_code=422, detail="Options must be a JSON object.")

        raw_xml = await xml.read()
        logo_bytes = await logo.read() if logo is not None else None
        stamp_logo_bytes = await stamp_logo.read() if stamp_logo is not None else None

        try:
            pdf, resolved_type = generate_pdf(
                raw_xml=raw_xml,
                document_type=document_type,
                options=parsed_options,
                logo=logo_bytes,
                stamp_logo=stamp_logo_bytes,
            )
        except DocumentDetectionError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        except PdfGenerationError as error:
            raise HTTPException(status_code=500, detail=str(error)) from error

        filename = f"{resolved_type.lower()}.pdf"
        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    return api


app = create_app()
