from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Union

from .models import Comment, PaginatedList

JsonDict = Dict[str, Any]


class CommentsMixin:
    """File comment CRUD, likes, and mention notification endpoints (API v2)."""

    def list_comments(
        self,
        file_id: Union[str, int],
        *,
        cursor: Optional[str] = None,
        limit: int = 100,
        with_: Optional[Union[str, List[str]]] = None,
    ) -> PaginatedList[Comment]:
        params = self.as_params(
            {
                "cursor": cursor,
                "limit": limit,
                "with": self.normalize_with(with_),
            }
        )
        payload = self.json_request(
            "GET",
            self.url(2, f"files/{file_id}/comments"),
            params=params,
        )
        return self.paginated_items(payload, Comment.from_dict)

    def get_comment(
        self,
        file_id: Union[str, int],
        comment_id: Union[str, int],
        *,
        with_: Optional[Union[str, List[str]]] = None,
    ) -> Comment:
        params = self.as_params({"with": self.normalize_with(with_)})
        payload = self.json_request(
            "GET",
            self.url(2, f"files/{file_id}/comments/{comment_id}"),
            params=params or None,
        )
        data = self.data(payload)
        if not isinstance(data, dict):
            data = payload if isinstance(payload.get("id"), int) else {"id": comment_id}
        return Comment.from_dict(data)

    def create_comment(
        self,
        file_id: Union[str, int],
        body: Union[str, Dict[str, Any]],
        **extra: Any,
    ) -> Comment:
        payload_body: Dict[str, Any]
        if isinstance(body, str):
            payload_body = {"body": body, **extra}
        else:
            payload_body = {**body, **extra}
        payload = self.json_request(
            "POST",
            self.url(2, f"files/{file_id}/comments"),
            json=payload_body,
        )
        data = self.data(payload)
        if not isinstance(data, dict):
            raise ValueError("unexpected comment payload")
        return Comment.from_dict(data)

    def reply_comment(
        self,
        file_id: Union[str, int],
        comment_id: Union[str, int],
        body: Union[str, Dict[str, Any]],
        **extra: Any,
    ) -> Comment:
        payload_body: Dict[str, Any]
        if isinstance(body, str):
            payload_body = {"body": body, **extra}
        else:
            payload_body = {**body, **extra}
        payload = self.json_request(
            "POST",
            self.url(2, f"files/{file_id}/comments/{comment_id}"),
            json=payload_body,
        )
        data = self.data(payload)
        if not isinstance(data, dict):
            raise ValueError("unexpected comment payload")
        return Comment.from_dict(data)

    def update_comment(
        self,
        file_id: Union[str, int],
        comment_id: Union[str, int],
        body: Union[str, Dict[str, Any]],
        **extra: Any,
    ) -> Comment:
        payload_body: Dict[str, Any]
        if isinstance(body, str):
            payload_body = {"body": body, **extra}
        else:
            payload_body = {**body, **extra}
        payload = self.json_request(
            "PUT",
            self.url(2, f"files/{file_id}/comments/{comment_id}"),
            json=payload_body,
        )
        data = self.data(payload)
        if not isinstance(data, dict):
            raise ValueError("unexpected comment payload")
        return Comment.from_dict(data)

    def delete_comment(
        self,
        file_id: Union[str, int],
        comment_id: Union[str, int],
    ) -> bool:
        payload = self.json_request(
            "DELETE",
            self.url(2, f"files/{file_id}/comments/{comment_id}"),
        )
        data = self.data(payload)
        return True if data is None else bool(data)

    def like_comment(
        self,
        file_id: Union[str, int],
        comment_id: Union[str, int],
    ) -> bool:
        payload = self.json_request(
            "POST",
            self.url(2, f"files/{file_id}/comments/{comment_id}/like"),
        )
        data = self.data(payload)
        return True if data is None else bool(data)

    def unlike_comment(
        self,
        file_id: Union[str, int],
        comment_id: Union[str, int],
    ) -> bool:
        payload = self.json_request(
            "POST",
            self.url(2, f"files/{file_id}/comments/{comment_id}/unlike"),
        )
        data = self.data(payload)
        return True if data is None else bool(data)

    def notify_mentioned_users(
        self,
        file_id: Union[str, int],
        *,
        comment: str,
        link_code: str,
        link_type: str,
        user_ids: Sequence[int],
    ) -> Any:
        payload = self.json_request(
            "POST",
            self.url(2, f"files/{file_id}/notify"),
            json={
                "comment": comment,
                "link_code": link_code,
                "link_type": link_type,
                "user_ids": list(user_ids),
            },
        )
        return self.data(payload)
