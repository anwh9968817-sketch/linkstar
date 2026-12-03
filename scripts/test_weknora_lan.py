import asyncio
import unittest

from scripts.weknora_lan import start_listener


class LANListenerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.servers = []
        self.writers = []

    async def asyncTearDown(self):
        for writer in self.writers:
            writer.close()
            await writer.wait_closed()
        for server in self.servers:
            server.close()
            await server.wait_closed()

    async def proxy(self, allowed, backend):
        target = await asyncio.start_server(backend, "127.0.0.1", 0)
        self.servers.append(target)
        listener = await start_listener(
            "127.0.0.1", 0, allowed, target_port=target.sockets[0].getsockname()[1]
        )
        self.servers.append(listener)
        reader, writer = await asyncio.open_connection(
            "127.0.0.1", listener.sockets[0].getsockname()[1]
        )
        self.writers.append(writer)
        return reader, writer

    async def test_outside_subnet_never_reaches_backend(self):
        reached = []

        async def backend(reader, writer):
            reached.append(True)
            writer.close()

        reader, _ = await self.proxy("192.168.99.0/24", backend)
        self.assertEqual(await asyncio.wait_for(reader.read(), 2), b"")
        self.assertEqual(reached, [])

    async def test_headers_and_body_reach_existing_authentication_unchanged(self):
        received = []
        request = b"POST /api/v1/example HTTP/1.1\r\nX-API-Key: test-only\r\nContent-Length: 2\r\n\r\n{}"

        async def backend(reader, writer):
            received.append(await reader.readexactly(len(request)))
            writer.write(b"HTTP/1.1 401 Unauthorized\r\nContent-Length: 0\r\n\r\n")
            await writer.drain()
            writer.close()

        reader, writer = await self.proxy("127.0.0.0/8", backend)
        writer.write(request)
        await writer.drain()
        response = await asyncio.wait_for(reader.read(), 2)
        self.assertEqual(received, [request])
        self.assertIn(b"401 Unauthorized", response)

    async def test_streaming_is_forwarded_before_connection_finishes(self):
        release = asyncio.Event()

        async def backend(reader, writer):
            await reader.readexactly(1)
            writer.write(b"first")
            await writer.drain()
            await release.wait()
            writer.write(b"second")
            await writer.drain()
            writer.close()

        reader, writer = await self.proxy("127.0.0.0/8", backend)
        writer.write(b"x")
        await writer.drain()
        self.assertEqual(await asyncio.wait_for(reader.readexactly(5), 2), b"first")
        release.set()
        self.assertEqual(await asyncio.wait_for(reader.read(), 2), b"second")


if __name__ == "__main__":
    unittest.main()
