import io
import re

from brazilfiscalreport import dacte, damdfe, danfe, danfse
from brazilfiscalreport.dacce import DaCCe

from .document_detection import DOCUMENT_TYPES, detect_document_type, validate_xml


class PdfGenerationError(RuntimeError):
    pass


def _as_image(data):
    return io.BytesIO(data) if data else None


def _enum(enum_cls, value, default):
    if value is None:
        return default
    try:
        return enum_cls[str(value)]
    except KeyError as error:
        allowed = ", ".join(enum_cls.__members__)
        raise ValueError(f"Invalid value '{value}'. Allowed values: {allowed}.") from error


def _number(options, key, default):
    value = options.get(key, default)
    if value is None:
        return default
    return value


def _margins(module, options):
    return module.Margins(
        top=_number(options, "margin_top", module.Margins.top),
        right=_number(options, "margin_right", module.Margins.right),
        bottom=_number(options, "margin_bottom", module.Margins.bottom),
        left=_number(options, "margin_left", module.Margins.left),
    )


def _force_orientation(raw_xml, orientation):
    if orientation is None or orientation == "AUTO":
        return raw_xml
    if orientation not in ("PORTRAIT", "LANDSCAPE"):
        raise ValueError("Invalid orientation. Allowed values: AUTO, PORTRAIT, LANDSCAPE.")
    value = b"1" if orientation == "PORTRAIT" else b"2"
    return re.sub(
        rb"<tpImp>\s*\d+\s*</tpImp>",
        b"<tpImp>" + value + b"</tpImp>",
        raw_xml,
        count=1,
    )


def _build_danfe_config(options, logo, stamp_logo):
    return danfe.DanfeConfig(
        logo=_as_image(logo),
        margins=_margins(danfe, options),
        receipt_pos=_enum(
            danfe.ReceiptPosition,
            options.get("receipt_pos"),
            danfe.ReceiptPosition.TOP,
        ),
        decimal_config=danfe.DecimalConfig(
            price_precision=options.get("price_precision", 4),
            quantity_precision=options.get("quantity_precision", 4),
        ),
        invoice_display=_enum(
            danfe.InvoiceDisplay,
            options.get("invoice_display"),
            danfe.InvoiceDisplay.FULL_DETAILS,
        ),
        font_type=_enum(danfe.FontType, options.get("font_type"), danfe.FontType.TIMES),
        font_size=_enum(danfe.FontSize, options.get("font_size"), danfe.FontSize.SMALL),
        display_pis_cofins=bool(options.get("display_pis_cofins", False)),
        watermark_cancelled=bool(options.get("watermark_cancelled", False)),
        infcpl_semicolon_newline=bool(options.get("infcpl_semicolon_newline", False)),
        product_description_config=danfe.ProductDescriptionConfig(
            display_branch=bool(options.get("display_branch", False)),
            display_anp=bool(options.get("display_anp", False)),
            display_anvisa=bool(options.get("display_anvisa", False)),
            branch_info_prefix=options.get("branch_info_prefix", ""),
            display_additional_info=bool(options.get("display_additional_info", True)),
        ),
        footer_stamp=danfe.FooterStamp(
            logo=_as_image(stamp_logo),
            text=options.get("stamp_text", ""),
            height=options.get("stamp_height", 5),
            logo_max_width=options.get("stamp_logo_max_width", 20),
            spacing=options.get("stamp_spacing", 1),
        ),
    )


def _build_dacte_config(options, logo):
    return dacte.DacteConfig(
        logo=_as_image(logo),
        margins=_margins(dacte, options),
        font_type=_enum(dacte.FontType, options.get("font_type"), dacte.FontType.TIMES),
        watermark_cancelled=bool(options.get("watermark_cancelled", False)),
        display_ibs_cbs=bool(options.get("display_ibs_cbs", False)),
    )


def _build_damdfe_config(options, logo):
    return damdfe.DamdfeConfig(
        logo=_as_image(logo),
        margins=_margins(damdfe, options),
        font_type=_enum(damdfe.FontType, options.get("font_type"), damdfe.FontType.TIMES),
        display_origem_destino_prestacao=bool(
            options.get("display_origem_destino_prestacao", False)
        ),
    )


def _build_danfse_config(options):
    return danfse.DanfseConfig(
        margins=_margins(danfse, options),
        decimal_config=danfse.DecimalConfig(
            price_precision=options.get("price_precision", 2),
            quantity_precision=options.get("quantity_precision", 2),
        ),
        font_type=_enum(
            danfse.FontType,
            options.get("font_type"),
            danfse.FontType.HELVETICA,
        ),
        watermark_cancelled=bool(options.get("watermark_cancelled", False)),
        watermark_replaced=bool(options.get("watermark_replaced", False)),
        display_canhoto=bool(options.get("display_canhoto", False)),
    )


def _build_dacce_emitente(options):
    return {
        "nome": options.get("nome", ""),
        "end": options.get("end", ""),
        "bairro": options.get("bairro", ""),
        "cep": options.get("cep", ""),
        "cidade": options.get("cidade", ""),
        "uf": options.get("uf", ""),
        "fone": options.get("fone", ""),
    }


def generate_pdf(raw_xml, document_type=None, options=None, logo=None, stamp_logo=None):
    options = options or {}
    validate_xml(raw_xml)
    doc_type = document_type or detect_document_type(raw_xml)
    if doc_type not in DOCUMENT_TYPES:
        raise ValueError(
            "Unsupported document_type. Allowed values: "
            + ", ".join(DOCUMENT_TYPES)
            + "."
        )

    try:
        if doc_type == "DANFE":
            raw_xml = _force_orientation(raw_xml, options.get("orientation"))
            document = danfe.Danfe(
                xml=raw_xml,
                config=_build_danfe_config(options, logo, stamp_logo),
            )
        elif doc_type == "DACTE":
            document = dacte.Dacte(
                xml=raw_xml,
                config=_build_dacte_config(options, logo),
            )
        elif doc_type == "DAMDFE":
            document = damdfe.Damdfe(
                xml=raw_xml,
                config=_build_damdfe_config(options, logo),
            )
        elif doc_type == "DANFSE":
            document = danfse.Danfse(
                xml=raw_xml,
                config=_build_danfse_config(options),
            )
        else:
            document = DaCCe(
                xml=raw_xml,
                emitente=_build_dacce_emitente(options),
                image=_as_image(logo),
            )
        return bytes(document.output()), doc_type
    except ValueError:
        raise
    except Exception as error:
        raise PdfGenerationError(str(error)) from error
