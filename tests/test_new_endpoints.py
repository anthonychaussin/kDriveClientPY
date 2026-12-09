from __future__ import annotations

import json
import threading
from unittest import mock

import pytest
import responses

from kdrive_client import Comment, Category, KDriveClient, OperationCancelled, PaginatedList


BASE = "https://api.infomaniak.com"
DRIVE_ID = "111"
TOKEN = "test-token"


@pytest.fixture
def client() -> KDriveClient:
    return KDriveClient(TOKEN, DRIVE_ID, parallelism=4, max_retries=1, timeout=5.0)


@responses.activate
def test_private_and_storage_settings(client: KDriveClient) -> None:
    responses.add(
        responses.PUT,
        f"{BASE}/2/drive/{DRIVE_ID}/settings/files/private",
        json={"result": "success", "data": True},
        status=200,
    )
    responses.add(
        responses.PUT,
        f"{BASE}/2/drive/{DRIVE_ID}/settings/report/storage_report",
        json={"result": "success", "data": True},
        status=200,
    )
    assert client.update_private_directory_settings(size_threshold=1024) is True
    body = json.loads(responses.calls[0].request.body.decode())
    assert body["size_threshold"] == 1024
    assert client.update_storage_report_settings(frequency="weekly") is True
    body = json.loads(responses.calls[1].request.body.decode())
    assert body["frequency"] == "weekly"


@responses.activate
def test_notify_mentioned_users(client: KDriveClient) -> None:
    responses.add(
        responses.POST,
        f"{BASE}/2/drive/{DRIVE_ID}/files/7/notify",
        json={"result": "success", "data": []},
        status=200,
    )
    client.notify_mentioned_users(
        7,
        comment="Hi",
        link_code="abc1",
        link_type="comment",
        user_ids=[9],
    )
    body = json.loads(responses.calls[0].request.body.decode())
    assert body["user_ids"] == [9]
    assert body["link_code"] == "abc1"


@responses.activate
def test_hash_v3_and_creation_date(client: KDriveClient) -> None:
    responses.add(
        responses.GET,
        f"{BASE}/3/drive/{DRIVE_ID}/files/7/hash",
        json={"result": "success", "data": {"hash": "xxh3:abc"}},
        status=200,
    )
    responses.add(
        responses.POST,
        f"{BASE}/3/drive/{DRIVE_ID}/files/7/created-at",
        json={"result": "success", "data": {"id": 7, "name": "f.txt", "type": "file"}},
        status=200,
    )
    assert client.get_hash_v3(7)["hash"] == "xxh3:abc"
    entry = client.update_creation_date(7, 1700000000)
    assert entry.id == 7
    body = json.loads(responses.calls[1].request.body.decode())
    assert body["created_at"] == 1700000000


@responses.activate
def test_category_files(client: KDriveClient) -> None:
    responses.add(
        responses.GET,
        f"{BASE}/3/drive/{DRIVE_ID}/categories/12/files",
        json={
            "result": "success",
            "data": [{"id": 1, "name": "a.txt", "type": "file"}],
            "cursor": None,
            "has_more": False,
        },
        status=200,
    )
    page = client.list_category_files(12)
    assert isinstance(page, PaginatedList)
    assert page[0].name == "a.txt"
    assert client.list_all_category_files(12)[0].id == 1


@responses.activate
def test_comments_pagination_and_typing(client: KDriveClient) -> None:
    responses.add(
        responses.GET,
        f"{BASE}/2/drive/{DRIVE_ID}/files/3/comments",
        json={
            "result": "success",
            "data": [{"id": 1, "body": "a"}],
            "cursor": "c2",
            "has_more": True,
        },
        status=200,
    )
    responses.add(
        responses.GET,
        f"{BASE}/2/drive/{DRIVE_ID}/files/3/comments",
        json={
            "result": "success",
            "data": [{"id": 2, "body": "b"}],
            "cursor": None,
            "has_more": False,
        },
        status=200,
    )
    responses.add(
        responses.POST,
        f"{BASE}/2/drive/{DRIVE_ID}/files/3/comments",
        json={"result": "success", "data": {"id": 9, "body": "yo"}},
        status=200,
    )
    all_comments = client.list_all_comments(3)
    assert isinstance(all_comments[0], Comment)
    assert [c.id for c in all_comments] == [1, 2]
    created = client.create_comment(3, "yo")
    assert isinstance(created, Comment)
    assert created.body == "yo"


@responses.activate
def test_categories_typed(client: KDriveClient) -> None:
    responses.add(
        responses.GET,
        f"{BASE}/2/drive/{DRIVE_ID}/categories",
        json={"result": "success", "data": [{"id": 7, "name": "tag"}], "has_more": False},
        status=200,
    )
    responses.add(
        responses.POST,
        f"{BASE}/2/drive/{DRIVE_ID}/categories",
        json={"result": "success", "data": {"id": 8, "name": "new", "color": "#fff"}},
        status=200,
    )
    cats = client.list_categories()
    assert isinstance(cats[0], Category)
    created = client.create_category({"name": "new", "color": "#fff"})
    assert isinstance(created, Category)
    assert created.name == "new"


@responses.activate
def test_get_hash_v2_deprecated(client: KDriveClient) -> None:
    responses.add(
        responses.GET,
        f"{BASE}/2/drive/{DRIVE_ID}/files/7/hash",
        json={"result": "success", "data": {"hash": "sha256:x"}},
        status=200,
    )
    with pytest.warns(DeprecationWarning, match="get_hash_v3"):
        client.get_hash(7)


@responses.activate
def test_download_cancel(client: KDriveClient) -> None:
    responses.add(
        responses.GET,
        f"{BASE}/2/drive/{DRIVE_ID}/files/9/download",
        body=b"abcdefghij" * 200,
        status=200,
        content_type="application/octet-stream",
    )
    client.cancel_check = lambda: True
    with pytest.raises(OperationCancelled):
        list(client.download_iter(9, chunk_size=8))


def test_probe_bandwidth_default_skips_network(client: KDriveClient) -> None:
    client.use_auto_chunk_size = True
    client.probe_bandwidth = False
    with mock.patch.object(client, "measure_upload_bandwidth") as probe:
        size = client.resolve_chunk_size()
        probe.assert_not_called()
    assert size > 0


def test_session_requests_are_not_globally_serialized(client: KDriveClient) -> None:
    """Parallel callers must overlap without waiting on a session lock."""
    barrier = threading.Barrier(2, timeout=2)
    entered = []

    original = client.session.request

    def slow_request(*args, **kwargs):
        entered.append(threading.current_thread().name)
        barrier.wait()
        return original(*args, **kwargs)

    with mock.patch.object(client.session, "request", side_effect=slow_request):
        with mock.patch.object(client.rate_limiter, "acquire", return_value=None):
            with mock.patch.object(
                client,
                "handle_json",
                return_value={"result": "success", "data": True},
            ):
                # Force request path without real network by mocking session.request
                # to return a fake response after barrier.
                class Resp:
                    status_code = 200
                    headers = {}
                    text = "{}"
                    content = b"{}"
                    ok = True

                    def json(self):
                        return {"result": "success", "data": True}

                def fake_request(*args, **kwargs):
                    entered.append(threading.current_thread().name)
                    barrier.wait()
                    return Resp()

                client.session.request = fake_request  # type: ignore[method-assign]
                t1 = threading.Thread(target=lambda: client.request("GET", "https://example.test/a"))
                t2 = threading.Thread(target=lambda: client.request("GET", "https://example.test/b"))
                t1.start()
                t2.start()
                t1.join(timeout=3)
                t2.join(timeout=3)
                assert not t1.is_alive() and not t2.is_alive()
                assert len(entered) >= 2


@responses.activate
def test_transport_retry_on_connection_error(client: KDriveClient) -> None:
    client.max_retries = 2
    calls = {"n": 0}

    def flaky(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] < 2:
            raise __import__("requests").ConnectionError("boom")
        from requests import Response

        resp = Response()
        resp.status_code = 200
        resp._content = b'{"result":"success","data":true}'
        resp.headers["Content-Type"] = "application/json"
        return resp

    with mock.patch.object(client.session, "request", side_effect=flaky):
        with mock.patch.object(client.rate_limiter, "acquire", return_value=None):
            with mock.patch("kdrive_client.http.time.sleep", return_value=None):
                response = client.request("GET", f"{BASE}/ok")
    assert response.status_code == 200
    assert calls["n"] == 2


@responses.activate
def test_new_v3_file_share_and_drive_endpoints(client: KDriveClient) -> None:
    responses.add(
        responses.GET,
        f"{BASE}/3/drive/{DRIVE_ID}/files/last_modified",
        json={"result": "success", "data": [{"id": 4, "name": "recent.txt", "type": "file"}], "has_more": False},
        status=200,
    )
    responses.add(
        responses.POST,
        f"{BASE}/3/drive/{DRIVE_ID}/files/dropboxes",
        json={"result": "success", "data": {"id": 8, "name": "inbox"}},
        status=200,
    )
    responses.add(
        responses.GET,
        f"{BASE}/3/drive/{DRIVE_ID}/activities",
        json={"result": "success", "data": [{"id": 1}]},
        status=200,
    )
    responses.add(
        responses.GET,
        f"{BASE}/3/drive/{DRIVE_ID}/activities/total",
        json={"result": "success", "data": [{"id": 1}]},
        status=200,
    )
    responses.add(
        responses.GET,
        f"{BASE}/2/drive/preferences",
        json={"result": "success", "data": {"language": "fr"}},
        status=200,
    )

    assert client.list_last_modified()[0].id == 4
    assert client.create_dropbox_item("inbox", parent_directory_id=2)["id"] == 8
    assert client.list_drive_activities_v3()[0]["id"] == 1
    assert client.list_drive_activities_total()[0]["id"] == 1
    assert client.get_global_preferences()["language"] == "fr"
    body = json.loads(responses.calls[1].request.body.decode())
    assert body == {"name": "inbox", "parent_directory_id": 2}
