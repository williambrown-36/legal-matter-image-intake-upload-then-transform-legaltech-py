"""Small legal matter workflow using one Infrai REST credential."""
from __future__ import annotations

import base64
import os
import time
from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, Optional
from urllib import request
from urllib.error import HTTPError


class InfraiError(RuntimeError):
    def __init__(self, message: str, status: Optional[int] = None):
        super().__init__(message)
        self.status = status


class InfraiClient:
    def __init__(self, key: Optional[str] = None, base_url: str = "https://api.infrai.cc"):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def call(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = None if body is None else __import__("json").dumps(body).encode()
        for attempt in range(4):
            req = request.Request(self.base_url + path, data=payload, method=method)
            req.add_header("Authorization", "Bearer " + self.key)
            req.add_header("Content-Type", "application/json")
            try:
                with request.urlopen(req, timeout=30) as response:
                    status = response.status
                    env = __import__("json").loads(response.read().decode())
            except HTTPError as exc:
                status = exc.code
                try:
                    env = __import__("json").loads(exc.read().decode())
                except Exception as parse_exc:
                    raise InfraiError(str(parse_exc)) from exc
                if not env.get("ok"):
                    error = env.get("error") or {}
                    if status == 429 and attempt < 3:
                        retry_after = exc.headers.get("Retry-After")
                        time.sleep(float(retry_after) if retry_after else 2**attempt)
                        continue
                    raise InfraiError(error.get("message") or error.get("code") or "Infrai request rejected", status=status)
            except InfraiError:
                raise
            except Exception as exc:
                if attempt == 3:
                    raise InfraiError(str(exc)) from exc
                time.sleep(2**attempt)
                continue
            if not env.get("ok"):
                error = env.get("error") or {}
                raise InfraiError(error.get("message") or error.get("code") or "Infrai request rejected")
            if status == 429:
                time.sleep(2**attempt)
                continue
            return env.get("data") or {}
        raise InfraiError("Infrai request rate limited")

    def ensure_bucket(self, name: str) -> Dict[str, Any]:
        try:
            return self.call("POST", "/v1/storage/bucket/create", {"name": name})
        except InfraiError as exc:
            if exc.status == 409:
                return {"name": name}
            raise

    def put_object(self, bucket: str, key: str, data: bytes, content_type: str) -> Dict[str, Any]:
        return self.call("PUT", f"/v1/storage/object/put/{bucket}/{key}", {
            "data_base64": base64.b64encode(data).decode(), "content_type": content_type,
        })

    def resize(self, image: Dict[str, str], width: int, height: int) -> Dict[str, Any]:
        # Infrai capability: image.resize
        return self.call("POST", "/v1/image/resize", {
            "image": image, "width": width, "height": height, "fit": "inside",
            "enlarge": False, "format": "webp", "store": True,
        })


@dataclass
class MatterIntake:
    matter_id: str
    client_name: str
    deadline: date


def follow_up_needed(matter: MatterIntake, today: date) -> bool:
    """A matter needs follow-up when its deadline is within seven days."""
    return 0 <= (matter.deadline - today).days <= 7


def intake_document(client: InfraiClient, matter: MatterIntake, filename: str, image_bytes: bytes) -> Dict[str, Any]:
    bucket = "legal-matter-documents"
    client.ensure_bucket(bucket)
    key = f"{matter.matter_id}/{filename}"
    client.put_object(bucket, key, image_bytes, "image/jpeg")
    # Storage returns object metadata, not a URL readable by image.resize.
    original = {"base64": base64.b64encode(image_bytes).decode()}
    variant = client.resize(original, 1600, 1200)
    return {"matter_id": matter.matter_id, "document_key": key,
            "delivery_image": variant, "follow_up": follow_up_needed(matter, date.today())}


if __name__ == "__main__":
    print("Set INFRAI_API_KEY and call intake_document from your service.")
