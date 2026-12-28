"""Local HTTP only, with a synthetic model and deterministic barriers."""
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from urllib.error import HTTPError

from local_llm_benchmark.core_profile_gateway import CoreProfileGateway
from tests.test_core_profile import FixtureBackend, admission, binding, post


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        bound = binding()
        self.payload = {"model": bound.profile["model"], "messages": [], "stream": True}
        self.backend = FixtureBackend(bound)
        self.g = CoreProfileGateway(bound, directory=Path(tmp.name)/"wire", backend=self.backend,
                                    admission=admission(bound), deadline=time.monotonic()+15)
        self.barrier = threading.Event()
        self.resume = threading.Event()

    def hold(self):
        self.barrier.set()
        if not self.resume.wait(4):
            raise TimeoutError("test barrier")

    def test_followup_during_journal_write(self):
        save = self.g.save

        def slow_save():
            if len(self.g.requests) == 1 and not self.barrier.is_set():
                self.hold()
            save()

        self.g.save = slow_save
        with self.g, ThreadPoolExecutor(max_workers=1) as pool:
            client = http.client.HTTPConnection(*self.g.server.server_address, timeout=5)
            reply = None
            try:
                client.request("POST", "/api/chat", json.dumps(self.payload))
                reply = client.getresponse()
                self.assertFalse(json.loads(reply.readline())["done"])
                self.assertTrue(json.loads(reply.readline())["done"])
                self.assertTrue(self.barrier.wait(2))
                follow = pool.submit(post, self.g, "/api/chat", self.payload)
                end = time.monotonic() + 2
                while not self.g._entry.locked() and not follow.done() and time.monotonic() < end:
                    time.sleep(0.005)
                self.assertTrue(self.g._entry.locked())
                self.assertFalse(follow.done(), "follow-up was rejected or raced ahead")
                self.assertEqual(len(self.backend.requests), 1)
                with self.assertRaises(HTTPError) as err:
                    post(self.g, "/api/chat", self.payload)
                self.assertEqual(err.exception.code, 409)
                err.exception.close()
            finally:
                self.resume.set()
                if reply is not None:
                    reply.close()
                client.close()
            self.assertIn(b'"done": true', follow.result())
        self.assertEqual([r["status"] for r in self.g.requests], ["complete", "complete"])

    def test_parallel_call_while_generating_is_rejected(self):
        generate = self.backend.stream_chat

        def blocked(request):
            self.hold()
            yield from generate(request)

        self.backend.stream_chat = blocked
        with self.g, ThreadPoolExecutor(max_workers=1) as pool:
            first = pool.submit(post, self.g, "/api/chat", self.payload)
            try:
                self.assertTrue(self.barrier.wait(2))
                with self.assertRaises(HTTPError) as err:
                    post(self.g, "/api/chat", self.payload)
                self.assertEqual(err.exception.code, 409)
                err.exception.close()
            finally:
                self.resume.set()
            self.assertIn(b'"done": true', first.result())
        self.assertEqual(len(self.g.requests), 1)
