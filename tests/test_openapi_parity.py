"""Static parity checklist vs known OpenAPI / DriveClient C# routes."""

from __future__ import annotations

import inspect

from kdrive_client import KDriveClient

# (python method name, substring expected in source / documented path version)
REQUIRED_METHODS = {
    # PR #4 coverage
    "update_private_directory_settings": "settings/files/private",
    "update_storage_report_settings": "settings/report/storage_report",
    "notify_mentioned_users": "notify",
    "get_hash_v3": "files/{file_id}/hash",
    "update_creation_date": "created-at",
    "list_category_files": "categories/{category_id}/files",
    "get_total_drive_activities": "activities/total",
    "validate_ai_category": "ai-feedback",
    "create_dropbox_from_body": "files/dropboxes",
    # Core surface that must stay present
    "list_files": "files/{directory_id}/files",
    "search": "files/search",
    "upload": None,
    "download": "files/{file_id}/download",
    "create_directory": "directory",
    "create_share_link": "link",
    "list_comments": "comments",
    "list_categories": "categories",
    "wake": "wake",
    "bootstrap": None,
    "list_all_category_files": None,
    "get_private_directory_settings": "files/private",
    "get_storage_report_settings": "storage_report",
}


def test_required_methods_exist_on_client():
    missing = [name for name in REQUIRED_METHODS if not hasattr(KDriveClient, name)]
    assert not missing, f"Missing client methods: {missing}"


def test_required_paths_appear_in_method_source():
    failures = []
    for name, needle in REQUIRED_METHODS.items():
        if needle is None:
            continue
        method = getattr(KDriveClient, name)
        try:
            source = inspect.getsource(method)
        except OSError:
            # Inherited / C-implemented — skip path check
            continue
        if needle.split("{")[0] not in source and needle not in source:
            # Allow f-string fragments
            fragment = needle.replace("{file_id}", "").replace("{directory_id}", "").replace(
                "{category_id}", ""
            )
            if fragment not in source:
                failures.append(f"{name} missing path fragment {needle!r}")
    assert not failures, "\n".join(failures)
