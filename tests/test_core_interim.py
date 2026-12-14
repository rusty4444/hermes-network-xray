"""Interim 1xx responses (such as 103 Early Hints) before the final response."""

import pytest

from network_xray import collector
from network_xray.bundles import overall, validate_bundle
from test_core import server

EARLY_HINTS = b"HTTP/1.1 103 Early Hints\r\nLink: </style.css>; rel=preload\r\n\r\n"


@pytest.mark.parametrize("interim_count", [1, 2])
def test_interim_responses_are_skipped(interim_count):
    response = EARLY_HINTS * interim_count + b"HTTP/1.1 200 OK\r\nServer: fixture\r\n\r\n"
    with server(response) as (port, _):
        result = collector.probe(f"http://127.0.0.1:{port}/", "Loopback")
    validate_bundle(result)
    assert overall(result) == "healthy"
    assert result["stages"][3]["details"]["status_code"] == 200
    assert result["stages"][3]["details"]["server"] == "fixture"


def test_unbounded_interim_responses_fail():
    response = EARLY_HINTS * (collector.MAX_INTERIM_RESPONSES + 1) + b"HTTP/1.1 200 OK\r\n\r\n"
    with server(response) as (port, _):
        result = collector.probe(f"http://127.0.0.1:{port}/", "Loopback")
    assert result["stages"][3]["status"] == "error"
    assert overall(validate_bundle(result)) == "failed"


def test_switching_protocols_is_not_treated_as_interim():
    response = b"HTTP/1.1 101 Switching Protocols\r\n\r\nHTTP/1.1 200 OK\r\n\r\n"
    with server(response) as (port, _):
        result = collector.probe(f"http://127.0.0.1:{port}/", "Loopback")
    assert result["stages"][3]["status"] == "error"
