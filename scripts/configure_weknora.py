"""Configure the private local WeKnora instance; never publish product facts automatically."""

import json
import os
import secrets
import subprocess
from pathlib import Path

import httpx
from app.db import KnowledgeCollection, KnowledgeDocument, transaction
from app.feishu import FeishuClient, credentials, source_url
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / ".local/secrets"
STATE = ROOT / ".local/weknora-runtime/bootstrap-state.json"
BASE = "http://127.0.0.1:8080"
EMBEDDING = "doubao-embedding-vision-251215"


def private_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    if os.name == "nt":
        sid = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "[System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value",
            ],
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ).strip()
        subprocess.run(
            [
                "icacls",
                str(path),
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:F",
                "*S-1-5-18:F",
            ],
            check=True,
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )


def main():
    feishu = credentials()
    model = json.loads(
        (SECRETS / "knowledge-model.json").read_text(encoding="utf-8-sig")
    )
    if model.get("org_id") != feishu["org_id"]:
        raise SystemExit("Credential organization mismatch")
    admin_file = SECRETS / "weknora-admin.json"
    if admin_file.exists():
        admin = json.loads(admin_file.read_text(encoding="utf-8"))
    else:
        admin = {
            "email": "admin@linkstar.local",
            "username": "linkstar-admin",
            "password": "Aa1!" + secrets.token_hex(12),
        }
        private_write(admin_file, admin)
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    with httpx.Client(base_url=BASE + "/api/v1", trust_env=False, timeout=45) as client:

        def request(method, path, **kwargs):
            r = client.request(method, path, **kwargs)
            if not r.is_success:
                # Do not print provider responses, credential-bearing request bodies or tokens.
                raise RuntimeError(
                    f"WeKnora {method} {path} returned HTTP {r.status_code}"
                )
            return r.json() if r.content else None

        login = client.post(
            "/auth/login", json={"email": admin["email"], "password": admin["password"]}
        )
        if login.status_code in (401, 404) and not state.get("tenant_id"):
            request("POST", "/auth/register", json=admin)
            login = client.post(
                "/auth/login",
                json={"email": admin["email"], "password": admin["password"]},
            )
        if not login.is_success:
            raise SystemExit(
                "WeKnora admin login failed; existing accounts were not reset."
            )
        auth = login.json()
        client.headers["Authorization"] = "Bearer " + auth["token"]
        tenant = auth.get("active_tenant") or auth.get("tenant")
        if not tenant:
            tenant = request("POST", "/tenants", json={"name": "LinkStar Knowledge"})[
                "data"
            ]
            switched = request(
                "POST", "/auth/switch-tenant", json={"tenant_id": tenant["id"]}
            )
            client.headers["Authorization"] = "Bearer " + switched["token"]
        state["tenant_id"] = tenant["id"]
        private_write(STATE, state)
        models = request("GET", "/models")["data"]

        def ensure_model(name, kind):
            existing = next(
                (m for m in models if m["name"] == name and m["type"] == kind), None
            )
            if existing:
                return existing["id"]
            parameters = {
                "provider": "volcengine",
                "base_url": model["base_url"],
                "api_key": model["api_key"],
            }
            if kind == "Embedding":
                parameters["embedding_parameters"] = {"dimension": 2048}
            item = request(
                "POST",
                "/models",
                json={
                    "name": name,
                    "type": kind,
                    "source": "remote",
                    "parameters": parameters,
                },
            )["data"]
            return item["id"]

        state["chat_model_id"] = ensure_model(model["model"], "KnowledgeQA")
        state["embedding_model_id"] = ensure_model(EMBEDDING, "Embedding")
        private_write(STATE, state)
        print("WeKnora chat and embedding model configurations saved.", flush=True)
        existing_kbs = request("GET", "/knowledge-bases")["data"]
        if isinstance(existing_kbs, dict):
            existing_kbs = existing_kbs.get("items", [])

        def ensure_kb(name, description, wiki=False):
            existing = next((k for k in existing_kbs if k["name"] == name), None)
            if existing:
                return existing["id"]
            data = {
                "name": name,
                "description": description,
                "type": "document",
                "embedding_model_id": state["embedding_model_id"],
                "summary_model_id": state["chat_model_id"],
                "indexing_strategy": {
                    "vector_enabled": True,
                    "keyword_enabled": True,
                    "wiki_enabled": wiki,
                    "graph_enabled": False,
                },
            }
            if wiki:
                data["wiki_config"] = {
                    "synthesis_model_id": state["chat_model_id"],
                    "extraction_granularity": "focused",
                    "max_pages_per_ingest": 8,
                    "ingest_map_parallel": 2,
                    "ingest_reduce_parallel": 2,
                    "ingest_max_inflight": 1,
                    "content_instructions": "使用中文。产品参数保留单位、批次、适用条件与限制，使用方法和QA分章节。区分原文声明与实测证据，冲突和未知项明确标注。保留来源引用。此库为待审核工作区，不表示产品事实已批准。",
                }
            return request("POST", "/knowledge-bases", json=data)["data"]["id"]

        state["raw_kb_id"] = ensure_kb(
            "01 飞书原始资料（待整理）",
            "集中管理从飞书同步的产品资料，保留原始内容与来源。",
        )
        state["working_kb_id"] = ensure_kb(
            "02 产品知识整理（待审核）",
            "整理产品参数、使用说明和常见问题，审核后供团队使用。",
            wiki=True,
        )
        departments = {
            "content": "内容",
            "bd": "达人BD",
            "selection": "选品",
            "ads": "广告",
        }
        official = {
            d: [
                ensure_kb(
                    f"正式知识 · {label}",
                    f"供{label}团队查询使用的产品资料、使用说明和常见问题。",
                )
            ]
            for d, label in departments.items()
        }
        state["department_knowledge_bases"] = official
        private_write(STATE, state)
        request(
            "PUT",
            "/tenants/kv/default-settings",
            json={
                "chat_model_id": state["chat_model_id"],
                "auxiliary_model_id": state["chat_model_id"],
                "embedding_model_id": state["embedding_model_id"],
            },
        )
        gateway_file = SECRETS / "weknora.json"
        if not gateway_file.exists():
            created = request(
                "POST",
                f"/tenants/{tenant['id']}/api-keys",
                json={
                    "name": "LinkStar published knowledge retrieval",
                    "full_access": False,
                    "knowledge_base_ids": [ids[0] for ids in official.values()],
                    "capabilities": ["retrieve"],
                },
            )["data"]
            private_write(
                gateway_file,
                {
                    "org_id": feishu["org_id"],
                    "base_url": BASE,
                    "api_key": created["token"],
                    "department_knowledge_bases": official,
                },
            )
            state["retrieval_key_id"] = created["id"]
            private_write(STATE, state)
        with transaction() as db:
            docs = db.scalars(
                select(KnowledgeDocument).where(
                    KnowledgeDocument.product_key == "c316",
                    KnowledgeDocument.enabled.is_(True),
                )
            ).all()
            docs = [d for d in docs if str(d.org_id) == feishu["org_id"]]
            draft = db.scalar(
                select(KnowledgeCollection).where(
                    KnowledgeCollection.product_key == "c316",
                    KnowledgeCollection.org_id == feishu["org_id"],
                )
            )
            draft_data = (
                {"title": draft.name, "content": draft.draft_text}
                if draft and str(draft.org_id) == feishu["org_id"]
                else None
            )
            selected = [{"url": d.source_url, "title": d.title} for d in docs]
        if selected and not state.get("datasource_id"):
            ids = []
            fc = FeishuClient(feishu)
            for doc in selected:
                kind, token, _ = source_url(doc["url"])
                if kind != "wiki":
                    continue
                node = fc._request("GET", "wiki/v2/spaces/get_node?token=" + token)[
                    "data"
                ]["node"]
                ids.append(str(node["space_id"]) + ":" + token)
            if ids:
                ds = request(
                    "POST",
                    "/datasource",
                    json={
                        "knowledge_base_id": state["raw_kb_id"],
                        "name": "C316 selected Feishu source",
                        "type": "feishu",
                        "config": {
                            "type": "feishu",
                            "credentials": {
                                "app_id": feishu["app_id"],
                                "app_secret": feishu["app_secret"],
                            },
                            "resource_ids": ids,
                            "settings": {"docx_parse_mode": "blocks"},
                        },
                        "sync_schedule": "",
                        "sync_deletions": False,
                    },
                )
                state["datasource_id"] = ds["id"]
                private_write(STATE, state)
        if draft_data and not state.get("legacy_draft_id"):
            item = request(
                "POST",
                f"/knowledge-bases/{state['working_kb_id']}/knowledge/manual",
                json={**draft_data, "status": "draft"},
            )["data"]
            state["legacy_draft_id"] = item["id"]
            private_write(STATE, state)
        print(
            "Knowledge workspaces and scoped retrieval key prepared; official libraries remain empty.",
            flush=True,
        )
        print(
            "Existing C316 draft copied as a draft. Original LinkStar data retained.",
            flush=True,
        )
        print(
            "Selected Feishu data source saved; no organization-wide crawl or automatic fact approval.",
            flush=True,
        )


if __name__ == "__main__":
    main()
