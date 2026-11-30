from io import BytesIO

from django.http import HttpResponse
from django.template.loader import render_to_string

from .audit import log_audit


def render_pdf_bytes(template_name: str, context: dict) -> bytes:
    """Render an HTML template to PDF bytes using WeasyPrint when available or xhtml2pdf."""
    html_string = render_to_string(template_name, context)

    try:
        import weasyprint

        return weasyprint.HTML(string=html_string).write_pdf()
    except Exception:
        from xhtml2pdf import pisa

        buffer = BytesIO()
        pisa.CreatePDF(html_string, dest=buffer, encoding="utf-8")
        return buffer.getvalue()


def pdf_response(
    template_name: str,
    context: dict,
    filename: str,
    *,
    inline: bool = True,
    user=None,
    model_name: str = "Document",
    object_id: str = "",
) -> HttpResponse:
    pdf_bytes = render_pdf_bytes(template_name, context)
    log_audit(
        action="print",
        model=model_name,
        object_id=object_id,
        after={"filename": filename},
        user=user,
    )
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    disposition = "inline" if inline else "attachment"
    response["Content-Disposition"] = f'{disposition}; filename="{filename}"'
    return response
