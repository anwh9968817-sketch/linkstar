"""Expose the existing local knowledge service to one explicitly allowed LAN.

The backend and its authentication stay unchanged. This listener binds only to
the selected LAN address and rejects peers outside the configured IPv4 subnet.
It forwards streams directly, including SSE, downloads and file uploads.
"""

import argparse
import asyncio
import contextlib
import ipaddress
import json
import os
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".local/weknora-runtime/lan-access.json"


async def forward(reader, writer):
    while data := await reader.read(65536):
        writer.write(data)
        await writer.drain()
    if writer.can_write_eof():
        writer.write_eof()


async def start_listener(
    bind, port, allowed, *, target_host="127.0.0.1", target_port=8080
):
    network = ipaddress.IPv4Network(allowed, strict=False)

    async def connection(reader, writer):
        upstream = None
        pumps = []
        try:
            peer = writer.get_extra_info("peername")
            if not peer or ipaddress.ip_address(peer[0]) not in network:
                return
            try:
                upstream_reader, upstream = await asyncio.wait_for(
                    asyncio.open_connection(target_host, target_port), timeout=5
                )
            except (OSError, TimeoutError):
                writer.write(
                    b"HTTP/1.1 503 Service Unavailable\r\n"
                    b"Content-Length: 0\r\nConnection: close\r\n\r\n"
                )
                await writer.drain()
                return
            pumps = [
                asyncio.create_task(forward(reader, upstream)),
                asyncio.create_task(forward(upstream_reader, writer)),
            ]
            await asyncio.gather(*pumps)
        except (ConnectionError, OSError, ValueError):
            pass
        finally:
            for task in pumps:
                task.cancel()
            if pumps:
                await asyncio.gather(*pumps, return_exceptions=True)
            for stream in (writer, upstream):
                if stream is not None:
                    stream.close()
                    with contextlib.suppress(ConnectionError, OSError):
                        await stream.wait_closed()

    return await asyncio.start_server(connection, bind, port)


async def run(args):
    bind = ipaddress.IPv4Address(args.bind)
    network = ipaddress.IPv4Network(args.allow, strict=False)
    private_lans = tuple(
        ipaddress.IPv4Network(cidr)
        for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    )
    if bind not in network or not any(network.subnet_of(lan) for lan in private_lans):
        raise SystemExit(
            "Bind address and allowed subnet must belong to a private LAN."
        )
    server = await start_listener(str(bind), args.port, str(network))
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "url": f"http://{bind}:{args.port}",
                "bind": str(bind),
                "port": args.port,
                "allowed_subnet": str(network),
                "target": "127.0.0.1:8080",
                "started_at": datetime.now(UTC).isoformat(),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Knowledge LAN: http://{bind}:{args.port} | allowed {network}", flush=True)
    async with server:
        await server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bind", required=True, help="This computer's private LAN IPv4"
    )
    parser.add_argument(
        "--allow", required=True, help="Allowed local subnet in CIDR form"
    )
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
