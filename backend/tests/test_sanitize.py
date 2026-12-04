"""Tests for safe rich-text sanitization (FR-03)."""

from app.core.sanitize import clean_html


def test_fr03_safe_formatting_is_preserved():
    """Safe HTML formatting must remain unchanged."""
    body = "<p>Hello <strong>everyone!</strong></p>"
    assert clean_html(body) == body


def test_fr03_script_is_removed():
    """Unsafe scripts must be removed."""
    body = "<p>Hello</p><script>alert('Unsafe')</script>"
    assert clean_html(body) == "<p>Hello</p>"


def test_fr03_unsafe_attributes_are_removed():
    """JavaScript event attributes must be removed."""
    body = '<p onclick="alert(1)">Hello</p>'
    assert clean_html(body) == "<p>Hello</p>"


def test_fr03_safe_links_are_preserved():
    """HTTP, HTTPS and mailto links must be preserved."""
    for url in (
        "http://example.com",
        "https://example.com",
        "mailto:student@example.com",
    ):
        body = f'<a href="{url}">Link</a>'
        assert clean_html(body) == body


def test_fr03_unsafe_links_are_removed():
    """JavaScript links must not be allowed."""
    body = '<a href="javascript:alert(1)">Link</a>'
    assert clean_html(body) == "<a>Link</a>"


def test_fr03_unsupported_tags_are_removed():
    """Unsupported tags are removed while keeping text."""
    body = "<div>Hello</div>"
    assert clean_html(body) == "Hello"


def test_fr03_data_links_are_removed():
    """Data URLs must not be allowed."""
    body = '<a href="data:text/html,Hello">Link</a>'
    assert clean_html(body) == "<a>Link</a>"


def test_fr03_relative_links_are_removed():
    """Links without an allowed scheme must be removed."""
    body = '<a href="/login">Link</a>'
    assert clean_html(body) == "<a>Link</a>"


def test_fr03_protocol_relative_links_are_removed():
    """Protocol-relative links must not be allowed."""
    body = '<a href="//example.com">Link</a>'
    assert clean_html(body) == "<a>Link</a>"
