from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Union

from .enums import Order, OrderBy
from .models import Category, DriveEntry, PaginatedList
from .queries import ListQuery

JsonDict = Dict[str, Any]
WithParam = Union[str, Sequence[str]]


class CategoriesMixin:
    """Drive category management and file categorization endpoints."""

    def list_categories(
        self,
        *,
        cursor: Optional[str] = None,
        limit: int = 100,
        with_: Optional[Union[str, Sequence[str]]] = None,
    ) -> PaginatedList[Category]:
        params = self.as_params(
            {
                "cursor": cursor,
                "limit": limit,
                "with": self.normalize_with(with_),
            }
        )
        payload = self.json_request("GET", self.url(2, "categories"), params=params or None)
        return self.paginated_items(payload, Category.from_dict)

    def create_category(self, body: Dict[str, Any]) -> Category:
        payload = self.json_request("POST", self.url(2, "categories"), json=body)
        data = self.data(payload)
        if not isinstance(data, dict):
            raise ValueError("unexpected category payload")
        return Category.from_dict(data)

    def update_category(
        self,
        category_id: Union[str, int],
        body: Dict[str, Any],
    ) -> Category:
        payload = self.json_request(
            "PUT",
            self.url(2, f"categories/{category_id}"),
            json=body,
        )
        data = self.data(payload)
        if not isinstance(data, dict):
            raise ValueError("unexpected category payload")
        return Category.from_dict(data)

    def delete_category(self, category_id: Union[str, int]) -> bool:
        payload = self.json_request("DELETE", self.url(2, f"categories/{category_id}"))
        data = self.data(payload)
        return True if data is None else bool(data)

    def get_category_rights(self) -> Dict[str, Any]:
        payload = self.json_request("GET", self.url(2, "categories/rights"))
        data = self.data(payload)
        return data if isinstance(data, dict) else {"data": data}

    def set_category_rights(self, body: Dict[str, Any]) -> Dict[str, Any]:
        payload = self.json_request("PUT", self.url(2, "categories/rights"), json=body)
        data = self.data(payload)
        return data if isinstance(data, dict) else {"data": data}

    def list_category_files(
        self,
        category_id: Union[str, int],
        *,
        query: Optional[ListQuery] = None,
        cursor: Optional[str] = None,
        limit: int = 100,
        order_by: Optional[Union[OrderBy, str, Sequence[Union[OrderBy, str]]]] = None,
        order: Optional[Union[Order, str]] = None,
        with_: Optional[WithParam] = None,
    ) -> PaginatedList[DriveEntry]:
        if query is not None:
            params = self.as_params(query.to_params())
        else:
            order_by_list: Optional[List[Any]] = None
            if order_by is not None:
                order_by_list = list(order_by) if isinstance(order_by, (list, tuple)) else [order_by]
            params = self.as_params(
                {
                    "cursor": cursor,
                    "limit": limit,
                    "order_by": order_by_list,
                    "order": order,
                    "with": self.normalize_with(with_),
                }
            )
        payload = self.json_request(
            "GET",
            self.url(3, f"categories/{category_id}/files"),
            params=params,
        )
        return self.paginated_entries(payload)

    def add_category(
        self,
        file_id: Union[str, int],
        category_id: Union[str, int],
    ) -> bool:
        payload = self.json_request(
            "POST",
            self.url(2, f"files/{file_id}/categories/{category_id}"),
        )
        data = self.data(payload)
        return True if data is None else bool(data)

    def remove_category(
        self,
        file_id: Union[str, int],
        category_id: Union[str, int],
    ) -> bool:
        payload = self.json_request(
            "DELETE",
            self.url(2, f"files/{file_id}/categories/{category_id}"),
        )
        data = self.data(payload)
        return True if data is None else bool(data)

    def remove_all_categories(self, file_id: Union[str, int]) -> bool:
        payload = self.json_request(
            "DELETE",
            self.url(2, f"files/{file_id}/categories"),
        )
        data = self.data(payload)
        return True if data is None else bool(data)

    def bulk_add_categories(self, body: Dict[str, Any]) -> Any:
        payload = self.json_request(
            "POST",
            self.url(2, "files/categories"),
            json=body,
        )
        return self.data(payload)

    def bulk_remove_categories(self, body: Dict[str, Any]) -> Any:
        payload = self.json_request(
            "DELETE",
            self.url(2, "files/categories"),
            json=body,
        )
        return self.data(payload)

    def category_ai_feedback(self, file_id: Union[str, int], category_id: Union[str, int], body: Dict[str, Any]) -> bool:
        """Send AI feedback for a category prediction on a file."""
        payload = self.json_request(
            "POST", self.url(2, f"files/{file_id}/categories/{category_id}/ai-feedback"), json=body
        )
        data = self.data(payload)
        return True if data is None else bool(data)

    def bulk_add_category_files(self, category_id: Union[str, int], body: Dict[str, Any]) -> bool:
        payload = self.json_request("POST", self.url(2, f"files/categories/{category_id}"), json=body)
        data = self.data(payload)
        return True if data is None else bool(data)

    def bulk_remove_category_files(self, category_id: Union[str, int], body: Dict[str, Any]) -> bool:
        payload = self.json_request("DELETE", self.url(2, f"files/categories/{category_id}"), json=body)
        data = self.data(payload)
        return True if data is None else bool(data)

    def ai_feedback(self, body: Dict[str, Any]) -> Dict[str, Any]:
        payload = self.json_request(
            "POST",
            self.url(2, "categories/ai/feedback"),
            json=body,
        )
        data = self.data(payload)
        return data if isinstance(data, dict) else {"data": data}
