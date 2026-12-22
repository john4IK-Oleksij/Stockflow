"""Shared DRF pagination classes."""

from rest_framework.pagination import PageNumberPagination


class StandardResultsSetPagination(PageNumberPagination):
    """Standard page-number pagination with bounded page_size override."""

    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100
