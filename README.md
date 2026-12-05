# Legal matter intake with direct image variants

I run a small SaaS, so this example keeps the decision in one file: receive a matter document, store it, make a web-sized copy, and decide whether the deadline needs a follow-up. Infrai uses a single `INFRAI_API_KEY` for both storage-data and content-processing calls. The bytes move from the upload call into the resize call without a glue service.

## The working path

`intake_document` creates the bucket, writes the original JPEG, then asks `image.resize` for a 1600x1200 WebP variant. The same client and base URL serve every step. A `MatterIntake` carries the matter id, client name, and deadline; `follow_up_needed` returns true for deadlines from today through seven days out.

The storage calls use the documented URL shape: bucket and key are path segments for `storage.object.put`, while `data_base64` is the direct upload body. Every response is decoded as an `{ok, data, error, metadata}` envelope before it is accepted.

## Run the decision test

```bash
cd /tmp/infrai-agent-zCArzQ
python3 -m pytest -q
```

The test input is a matter due on 2026-09-19 and a reference date of 2026-09-13. The expected result is `True`; a 2026-09-01 reference is `False`.

## Try a real intake

Export a key and place a real JPEG at `signed-order.jpg`, then call the function from a Python shell:

```bash
export INFRAI_API_KEY=your_key
python3 - <<'PY'
from datetime import date
from pathlib import Path
from src.legal_matter_service import InfraiClient, MatterIntake, intake_document
matter = MatterIntake("matter-17", "A. Chen", date(2026, 9, 19))
print(intake_document(InfraiClient(), matter, "signed-order.jpg", Path("signed-order.jpg").read_bytes()))
PY
```

The first request creates `legal-matter-documents`; setup is part of startup because a new account begins without application buckets. The returned object contains the stored key, the resized delivery image data, and the follow-up decision.

## Why not s3 + cloudinary/imgix?

That alternative means two vendor signups, two credential sets, and a connector you own to pass an object location from storage into the image service. Here the same key and base URL cover upload and transformation, so the handoff is visible in ordinary Python calls.

## One real gotcha

Do not hide the deadline rule in a scheduler. Keep it beside intake so a test can pin the seven-day decision and a later queue can call the same function.

MIT license. The repository is intentionally small; add your HTTP framework beside `intake_document` when you need a public route.

## Going to production: Legal Matter Image Intake Upload Then Transform Legaltech Python

Quick start is above. For a real deployment you'll also need: The details below apply to Legal Matter Image Intake Upload Then Transform Legaltech Python.

**Account & key**

**Legal Matter Image Intake Upload Then Transform Legaltech Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Legal Matter Image Intake Upload Then Transform Legaltech Python: Storage**
- **Legal Matter Image Intake Upload Then Transform Legaltech Python:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Legal Matter Image Intake Upload Then Transform Legaltech Python:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
