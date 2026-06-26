import json

import pytest

fastapi = pytest.importorskip("fastapi")
pytest.importorskip("multipart")

from fastapi.testclient import TestClient

from brazilfiscalreport.api.app import create_app


@pytest.fixture
def client():
    return TestClient(create_app())


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_document_types(client):
    response = client.get("/v1/document-types")
    assert response.status_code == 200
    assert "DANFE" in response.json()["document_types"]


def test_generate_pdf_with_auto_detection(client):
    with open("tests/fixtures/danfe/nfe_test_1.xml", "rb") as xml_file:
        response = client.post(
            "/v1/pdf",
            files={"xml": ("nfe.xml", xml_file, "application/xml")},
        )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_generate_pdf_with_options(client):
    with open("tests/fixtures/danfe/nfe_test_1.xml", "rb") as xml_file:
        response = client.post(
            "/v1/pdf",
            data={
                "document_type": "DANFE",
                "options": json.dumps(
                    {
                        "font_type": "TIMES",
                        "font_size": "SMALL",
                        "margin_top": 5,
                        "margin_right": 5,
                        "margin_bottom": 5,
                        "margin_left": 5,
                    }
                ),
            },
            files={"xml": ("nfe.xml", xml_file, "application/xml")},
        )

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


def test_invalid_xml_returns_bad_request(client):
    response = client.post(
        "/v1/pdf",
        files={"xml": ("invalid.xml", b"<xml>", "application/xml")},
    )

    assert response.status_code == 400
