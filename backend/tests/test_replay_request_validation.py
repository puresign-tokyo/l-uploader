"""Exercise replay request validation through the FastAPI app."""

from importlib import import_module
import json
import os
from pathlib import Path
import sys
from types import ModuleType
from unittest import IsolatedAsyncioTestCase
from unittest.mock import Mock, patch
from urllib.parse import urlencode


class TestReplayRequestValidation(IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        usecase = ModuleType("backend.src.usecase")
        setattr(usecase, "Usecase", Mock())
        setattr(usecase, "AdminUsecase", Mock())
        with patch.dict(os.environ, {
            "ALLOW_FRONTEND_ORIGIN": "http://localhost",
            "USERNAME_LENGTH_LIMIT": "3",
            "UPLOAD_COMMENT_LENGTH_LIMIT": "3",
            "OPTIONAL_TAG_LENGTH_LIMIT": "3",
            "DELETE_PASSWORD_LENGTH_LIMIT": "3",
            "FILESIZE_KB_LIMIT": "1",
            "MAX_PAGINATION_PAGES": "10",
        }), patch.dict(sys.modules, {usecase.__name__: usecase}):
            cls.api = import_module("backend.src.app")

    async def request(self, method, path, **kwargs):
        status, _, payload = await self.raw_request(method, path, **kwargs)
        return status, json.loads(payload)

    async def raw_request(self, method, path, *, query=(), body=b"", headers=()):
        messages = []

        async def receive():
            return {"type": "http.request", "body": body}

        async def send(message):
            messages.append(message)

        await self.api.app({
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.4"},
            "method": method,
            "scheme": "http",
            "path": path,
            "client": ("127.0.0.1", 12345),
            "query_string": urlencode(query).encode(),
            "headers": list(headers),
        }, receive, send)
        payload = b"".join(
            message["body"] for message in messages
            if message["type"] == "http.response.body"
        )
        start = messages[0]
        return start["status"], dict(start["headers"]), payload

    async def test_replay_file_redirects_without_download_header(self):
        with patch.object(self.api.Usecase, "download_replay") as download:
            for request_headers in ((), ((b"l-uploader-replay-download", b"0"),)):
                with self.subTest(headers=request_headers):
                    status, headers, _ = await self.raw_request(
                        "GET", "/replays/123/file", headers=request_headers
                    )
                    self.assertEqual(status, 303)
                    self.assertEqual(headers[b"location"], b"http://localhost/replays/123")
                    self.assertEqual(headers[b"cache-control"], b"no-store")
                    self.assertIn(b"l-uploader-replay-download", headers[b"vary"].lower())
            download.assert_not_called()

    async def test_replay_file_download_with_cors(self):
        path = "/replays/123/file"
        origin = b"http://localhost"

        status, headers, _ = await self.raw_request("OPTIONS", path, headers=(
            (b"origin", origin),
            (b"access-control-request-method", b"GET"),
            (b"access-control-request-headers", b"l-uploader-replay-download"),
        ))
        self.assertEqual(status, 200)
        self.assertEqual(headers[b"access-control-allow-origin"], origin)
        self.assertIn(b"l-uploader-replay-download", headers[b"access-control-allow-headers"].lower())

        replay = Path(__file__).parent / "replays" / "th6_02_st3_prac.rpy"
        result = {"state": "success", "path": replay, "filename": "th6_ud007b.rpy"}
        with patch.object(self.api.Usecase, "download_replay", return_value=result) as download:
            status, headers, body = await self.raw_request("GET", path, headers=(
                (b"origin", origin),
                (b"l-uploader-replay-download", b"1"),
            ))
            download.assert_called_once_with(123)
        self.assertEqual(status, 200)
        self.assertEqual(body, replay.read_bytes())
        self.assertEqual(headers[b"content-disposition"], b'attachment; filename="th6_ud007b.rpy"')
        self.assertEqual(headers[b"access-control-allow-origin"], origin)
        self.assertIn(b"content-disposition", headers[b"access-control-expose-headers"].lower())
        self.assertEqual(headers[b"cache-control"], b"no-store")
        vary = {name.strip() for name in headers[b"vary"].lower().split(b",")}
        self.assertEqual(vary, {b"l-uploader-replay-download", b"origin"})

    async def test_get_optional_tag_defaults_and_length(self):
        for path, usecase, result in (
            ("/replays", "select_replays", []),
            ("/replays/count", "count_replays", {"count": 0}),
        ):
            with patch.object(self.api.Usecase, usecase, return_value=result) as handler:
                for query in ({}, {"optional_tag": "あいう"}):
                    with self.subTest(path=path, query=query):
                        status, _ = await self.request("GET", path, query=query)
                        self.assertEqual(status, 200)
                self.assertEqual(handler.call_count, 2)
                handler.reset_mock()
                status, payload = await self.request(
                    "GET", path, query={"optional_tag": "あいうえ"}
                )
                self.assertEqual(status, 422)
                self.assertEqual(payload["detail"][0]["loc"], ["query", "optional_tag"])
                handler.assert_not_called()

    async def test_get_game_id(self):
        for path, usecase, result in (
            ("/replays", "select_replays", []),
            ("/replays/count", "count_replays", {"count": 0}),
        ):
            with patch.object(self.api.Usecase, usecase, return_value=result) as handler:
                for game_id, expected in (("all", 200), ("th6", 200), ("unknown", 422)):
                    with self.subTest(path=path, game_id=game_id):
                        status, _ = await self.request("GET", path, query={"game_id": game_id})
                        self.assertEqual(status, expected)
                self.assertEqual(handler.call_count, 2)

    async def test_get_page_range(self):
        with patch.object(self.api.Usecase, "select_replays", return_value=[]) as handler:
            for page, expected in ((-1, 200), (10, 200), (-2, 422), (11, 422)):
                with self.subTest(page=page):
                    status, _ = await self.request("GET", "/replays", query={"page": page})
                    self.assertEqual(status, expected)
            self.assertEqual(handler.call_count, 2)

    async def post_replay(self, **overrides):
        fields = {
            "user_name": "あいう",
            "upload_comment": "abc",
            "optional_tag": "abc",
            "delete_password": "abc",
            "recaptcha_token": "test",
        } | overrides
        parts = [
            f'--test\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'
            for name, value in fields.items()
        ]
        parts.append(
            '--test\r\nContent-Disposition: form-data; name="replay_file"; '
            'filename="test.rpy"\r\n\r\nreplay\r\n--test--\r\n'
        )
        return await self.request(
            "POST", "/replays", body="".join(parts).encode(),
            headers=[(b"content-type", b"multipart/form-data; boundary=test")],
        )

    async def test_post_form_length(self):
        with patch.object(self.api.Usecase, "post_replay", return_value={
            "state": "ok", "replay_id": 1,
        }) as handler:
            status, _ = await self.post_replay()
            self.assertEqual(status, 200)
            handler.assert_called_once()
            handler.reset_mock()
            for field in ("user_name", "upload_comment", "optional_tag"):
                with self.subTest(field=field):
                    status, payload = await self.post_replay(**{field: "あいうえ"})
                    self.assertEqual(status, 422)
                    self.assertEqual(payload["detail"][0]["loc"], ["body", field])
            handler.assert_not_called()

    async def test_password_length_errors_do_not_echo_password(self):
        password = "private"
        post = await self.post_replay(delete_password=password)
        delete = await self.request(
            "DELETE", "/replays/1",
            body=json.dumps({"delete_password": password, "recaptcha_token": "test"}).encode(),
            headers=[(b"content-type", b"application/json")],
        )
        for status, payload in (post, delete):
            self.assertEqual(status, 400)
            self.assertNotIn(password, json.dumps(payload))
