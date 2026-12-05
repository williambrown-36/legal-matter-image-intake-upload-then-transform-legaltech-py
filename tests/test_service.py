from datetime import date
from io import BytesIO
from urllib.error import HTTPError

import pytest

from src.legal_matter_service import InfraiClient, InfraiError, MatterIntake, follow_up_needed
from src.legal_matter_service import intake_document


def test_intake_passes_image_bytes_when_storage_returns_only_metadata():
    class Client:
        def ensure_bucket(self, name):
            return {"name": name}

        def put_object(self, bucket, key, data, content_type):
            return {"key": key, "etag": "etag"}

        def resize(self, image, width, height):
            assert image == {"base64": "aW1hZ2U="}
            assert (width, height) == (1600, 1200)
            return {"format": "webp"}

    result = intake_document(Client(), MatterIntake("matter", "Client", date.today()),
                             "order.jpg", b"image")
    assert result["delivery_image"] == {"format": "webp"}


def test_deadline_follow_up_decision_is_visible():
    matter = MatterIntake("matter-17", "A. Chen", date(2026, 9, 19))
    assert follow_up_needed(matter, date(2026, 9, 13)) is True
    assert follow_up_needed(matter, date(2026, 9, 1)) is False


@pytest.mark.parametrize("status", [409, 403])
def test_ensure_bucket_accepts_only_existing_bucket(monkeypatch, status):
    def reject(req, timeout):
        assert req.full_url.endswith("/v1/storage/bucket/create")
        raise HTTPError(req.full_url, status, "rejected", {}, BytesIO(
            b'{"ok":false,"error":{"message":"bucket rejected"}}'))

    monkeypatch.setattr("src.legal_matter_service.request.urlopen", reject)
    client = InfraiClient(key="test")
    if status == 409:
        assert client.ensure_bucket("existing") == {"name": "existing"}
    else:
        with pytest.raises(InfraiError) as error:
            client.ensure_bucket("existing")
        assert error.value.status == 403
