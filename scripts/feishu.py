"""Configure a local credential reference and sync authorized product documents."""

import argparse
import json
import os
from pathlib import Path
import re
import sys

# Also runnable before the editable install from an explicit project checkout.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps/api"))

from sqlalchemy import select
from app.db import KnowledgeDocument, KnowledgeSyncJob, Membership, transaction
from app.feishu import FeishuError, source_url
from app.knowledge import claim_sync, process_sync, queue_sync
from app.settings import local_path


def main():
    parser = argparse.ArgumentParser(
        description="Feishu read-only setup (never prints secrets)"
    )
    parser.add_argument("command", choices=["configure", "sync"])
    parser.add_argument("--credentials-file", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--org-id")
    args = parser.parse_args()
    with transaction() as db:
        owners = db.scalars(select(Membership).where(Membership.role == "owner")).all()
        owners = [o for o in owners if not args.org_id or str(o.org_id) == args.org_id]
        if len(owners) != 1:
            raise SystemExit(
                "Specify an organization with exactly one owner using --org-id."
            )
        org_id, user_id = owners[0].org_id, owners[0].user_id
    if args.command == "configure":
        if not args.credentials_file:
            raise SystemExit(
                "--credentials-file is required; use a local file, never inline secrets."
            )
        lines = [
            s.strip()
            for s in args.credentials_file.read_text(encoding="utf-8-sig").splitlines()
            if s.strip()
        ]
        values = {}
        for i, line in enumerate(lines[:-1]):
            label = re.sub(r"[\s_:-]", "", line).lower()
            if label in ("appid", "appsecret"):
                values[label] = lines[i + 1]
        if not re.fullmatch(
            r"cli_[A-Za-z0-9]+", values.get("appid", "")
        ) or not re.fullmatch(r"[A-Za-z0-9_-]{16,256}", values.get("appsecret", "")):
            raise SystemExit(
                "Credential file format invalid; contents were not printed."
            )
        path = local_path("FEISHU_CREDENTIAL_FILE", ".local/secrets/feishu.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "app_id": values["appid"],
                    "app_secret": values["appsecret"],
                    "org_id": str(org_id),
                }
            ),
            encoding="utf-8",
        )
        if os.name != "nt":
            path.chmod(0o600)
        print(
            "Feishu credentials configured for the specified organization; no values printed."
        )
        return
    if not args.source:
        raise SystemExit(
            "--source is required (private JSON with source_url or url and product_key)."
        )
    source = json.loads(args.source.read_text(encoding="utf-8-sig"))
    _, _, url = source_url(source.get("source_url", source.get("url", "")))
    product = source.get("product_key", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", product):
        raise SystemExit("Invalid product_key")
    with transaction() as db:
        doc = db.scalar(
            select(KnowledgeDocument)
            .where(
                KnowledgeDocument.org_id == org_id, KnowledgeDocument.source_url == url
            )
            .with_for_update()
        )
        if doc is None:
            doc = KnowledgeDocument(
                org_id=org_id, source_url=url, product_key=product, created_by=user_id
            )
            db.add(doc)
            db.flush()
        if not doc.enabled or doc.product_key != product:
            raise SystemExit("Document is disabled or belongs to another product.")
        job = queue_sync(db, doc, user_id)
        job_id = job.id
    claim = claim_sync()
    if claim:
        process_sync(claim)
    with transaction() as db:
        job = db.get(KnowledgeSyncJob, job_id)
        print(
            json.dumps(
                {
                    "state": job.state,
                    "error_code": job.error_code,
                    "version_id": str(job.version_id) if job.version_id else None,
                }
            )
        )
        if job.state != "succeeded":
            raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except FeishuError as exc:
        raise SystemExit(str(exc)) from None
