"""Read-only Feishu client. Provider payloads and credentials never become errors."""

import hashlib
import json
import re
import time
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx

from .settings import local_path


class FeishuError(ValueError):
    pass


def credentials():
    try:
        data = json.loads(
            local_path(
                "FEISHU_CREDENTIAL_FILE", ".local/secrets/feishu.json"
            ).read_text(encoding="utf-8-sig")
        )
        if not all(
            isinstance(data.get(k), str) and data[k]
            for k in ("app_id", "app_secret", "org_id")
        ):
            raise ValueError
        return data
    except (OSError, ValueError, TypeError):
        raise FeishuError("FEISHU_NOT_CONFIGURED") from None


def source_url(value):
    """Parse an identifier, never fetch a user-supplied host or follow redirects."""
    parsed = urlparse(value)
    match = re.fullmatch(r"/(wiki|docx)/([A-Za-z0-9]{5,100})/?", parsed.path)
    try:
        port = parsed.port
    except ValueError:
        raise FeishuError("FEISHU_URL_INVALID") from None
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or not parsed.hostname.endswith(".feishu.cn")
        or parsed.username
        or parsed.password
        or port not in (None, 443)
        or not match
    ):
        raise FeishuError("FEISHU_URL_INVALID")
    return (
        match.group(1),
        match.group(2),
        f"https://{parsed.hostname}{parsed.path.rstrip('/')}",
    )


@dataclass
class DocumentSnapshot:
    title: str
    document_id: str
    revision: int
    blocks: list
    text: str
    unsupported: list
    sha256: str


def parse_blocks(blocks):
    paragraphs, unsupported = [], []
    # API returns a depth-first flat block list. Text cells retain their block IDs
    # and parents, so table cell relationships remain inspectable in the snapshot.
    for block in blocks:
        kind = block.get("block_type")
        runs = []
        for value in block.values():
            if isinstance(value, dict) and isinstance(value.get("elements"), list):
                for element in value["elements"]:
                    if "text_run" in element:
                        runs.append(element["text_run"].get("content", ""))
                    elif "mention_doc" in element:
                        runs.append(
                            element["mention_doc"].get("title", "[引用文档未读取]")
                        )
        if runs:
            paragraphs.append(
                {
                    "block_id": block.get("block_id"),
                    "parent_id": block.get("parent_id"),
                    "text": "".join(runs),
                }
            )
        elif kind not in (1, 19, 20, 21, 22, 24, 25, 31, 32):
            unsupported.append({"block_id": block.get("block_id"), "block_type": kind})
    return paragraphs, unsupported


class FeishuClient:
    def __init__(self, config, *, transport=None, pulse=None):
        self.config = config
        self.client = httpx.Client(
            base_url="https://open.feishu.cn/open-apis/",
            timeout=httpx.Timeout(15, connect=8),
            follow_redirects=False,
            transport=transport,
        )
        self.token = None
        self.expires = 0
        self.deadline = time.monotonic() + 120
        self.pulse = pulse or (lambda: None)

    def close(self):
        self.client.close()

    def _request(self, method, path, *, body=None, authenticated=True):
        for attempt in range(3):
            if time.monotonic() >= self.deadline:
                raise FeishuError("FEISHU_SYNC_TIMEOUT")
            self.pulse()
            headers = {}
            if authenticated:
                if not self.token or time.monotonic() >= self.expires:
                    self.authenticate()
                headers["Authorization"] = "Bearer " + self.token
            try:
                with self.client.stream(
                    method, path, json=body, headers=headers
                ) as response:
                    payload = bytearray()
                    for chunk in response.iter_bytes():
                        if time.monotonic() >= self.deadline:
                            raise FeishuError("FEISHU_SYNC_TIMEOUT")
                        payload.extend(chunk)
                        if len(payload) > 5_000_000:
                            raise FeishuError("FEISHU_RESPONSE_TOO_LARGE")
                    data = json.loads(payload)
            except (httpx.HTTPError, ValueError) as exc:
                if isinstance(exc, FeishuError):
                    raise
                raise FeishuError("FEISHU_NETWORK_OR_RESPONSE_ERROR") from None
            code = data.get("code") if isinstance(data, dict) else None
            if (
                response.status_code == 429
                or code == 99991400
                or response.status_code >= 500
            ):
                if attempt < 2:
                    time.sleep(0.5 * 2**attempt)
                    continue
                raise FeishuError("FEISHU_RATE_LIMIT_OR_UNAVAILABLE")
            if code in (99991663, 99991661) and authenticated and attempt == 0:
                self.token = None
                continue
            if not response.is_success or code != 0:
                suffix = (
                    str(code) if isinstance(code, int) else str(response.status_code)
                )
                raise FeishuError("FEISHU_API_" + suffix)
            return data
        raise FeishuError("FEISHU_AUTH_FAILED")

    def authenticate(self):
        data = self._request(
            "POST",
            "auth/v3/tenant_access_token/internal",
            body={
                "app_id": self.config["app_id"],
                "app_secret": self.config["app_secret"],
            },
            authenticated=False,
        )
        if (
            not isinstance(data.get("tenant_access_token"), str)
            or not data["tenant_access_token"]
        ):
            raise FeishuError("FEISHU_AUTH_RESPONSE_INVALID")
        self.token = data["tenant_access_token"]
        self.expires = time.monotonic() + max(1, int(data.get("expire", 60)) - 30)

    def document(self, url):
        kind, token, _ = source_url(url)
        if kind == "wiki":
            data = self._request("GET", f"wiki/v2/spaces/get_node?token={token}")
            node = data.get("data", {}).get("node", {})
            if node.get("obj_type") != "docx":
                raise FeishuError("FEISHU_TYPE_UNSUPPORTED")
            token = node.get("obj_token", "")
        if not re.fullmatch(r"[A-Za-z0-9]{5,100}", token):
            raise FeishuError("FEISHU_DOCUMENT_INVALID")
        for _ in range(2):
            meta = self._request("GET", f"docx/v1/documents/{token}")["data"][
                "document"
            ]
            revision = meta["revision_id"]
            blocks, seen, page = [], set(), ""
            for _ in range(100):
                # Some Wiki documents deny explicit historical revisions even at
                # the current revision. Read latest and verify before/after instead.
                path = f"docx/v1/documents/{token}/blocks?page_size=500&document_revision_id=-1"
                if page:
                    # Cursor is provider data, always URL-encode it.
                    from urllib.parse import quote

                    path += "&page_token=" + quote(page, safe="")
                payload = self._request("GET", path)["data"]
                blocks.extend(payload.get("items", []))
                if len(json.dumps(blocks, ensure_ascii=False)) > 10_000_000:
                    raise FeishuError("FEISHU_DOCUMENT_TOO_LARGE")
                if not payload.get("has_more"):
                    break
                page = payload.get("page_token")
                if not isinstance(page, str) or not page or page in seen:
                    raise FeishuError("FEISHU_PAGINATION_INVALID")
                seen.add(page)
            else:
                raise FeishuError("FEISHU_PAGE_LIMIT")
            after = self._request("GET", f"docx/v1/documents/{token}")["data"][
                "document"
            ]
            if revision != after["revision_id"]:
                continue
            paragraphs, unsupported = parse_blocks(blocks)
            text = "\n\n".join(p["text"] for p in paragraphs)
            if not text.strip():
                raise FeishuError("FEISHU_EMPTY_DOCUMENT")
            # Include original structural blocks and title in content identity.
            normalized = {"title": meta["title"], "blocks": blocks}
            digest = hashlib.sha256(
                json.dumps(
                    normalized,
                    sort_keys=True,
                    ensure_ascii=False,
                    separators=(",", ":"),
                ).encode()
            ).hexdigest()
            return DocumentSnapshot(
                meta["title"], token, revision, blocks, text, unsupported, digest
            )
        raise FeishuError("FEISHU_DOCUMENT_CHANGED")
