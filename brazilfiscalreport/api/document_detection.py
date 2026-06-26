from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring as safe_fromstring

NFE_NS = "{http://www.portalfiscal.inf.br/nfe}"
CCE_TP_EVENTO = "110110"

ROOT_TAG_TO_DOC = {
    "nfeProc": "DANFE",
    "NFe": "DANFE",
    "cteProc": "DACTE",
    "CTe": "DACTE",
    "mdfeProc": "DAMDFE",
    "MDFe": "DAMDFE",
    "procEventoNFe": "DACCe",
    "NFSe": "DANFSE",
}

DOCUMENT_TYPES = ("DANFE", "DACTE", "DAMDFE", "DACCe", "DANFSE")


class DocumentDetectionError(ValueError):
    pass


def validate_xml(raw_xml):
    try:
        return safe_fromstring(raw_xml, forbid_dtd=True)
    except DefusedXmlException as error:
        raise DocumentDetectionError(
            "XML with DTD or entities is not accepted."
        ) from error
    except Exception as error:
        raise DocumentDetectionError("Invalid XML document.") from error


def detect_document_type(raw_xml):
    root = validate_xml(raw_xml)
    tag = root.tag.split("}")[-1]
    doc_type = ROOT_TAG_TO_DOC.get(tag)
    if doc_type is None:
        raise DocumentDetectionError(f"Unsupported fiscal XML root tag: {tag}.")

    if doc_type == "DACCe":
        element = root.find(f".//{NFE_NS}infEvento/{NFE_NS}tpEvento")
        tp_evento = (element.text or "").strip() if element is not None else ""
        if tp_evento != CCE_TP_EVENTO:
            raise DocumentDetectionError(
                "Unsupported NF-e event. Only CC-e event 110110 can be rendered."
            )

    return doc_type
