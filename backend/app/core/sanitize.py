"""Shared HTML sanitizer for posts and announcement drafts."""

import nh3

ALLOWED_TAGS = {
    "p",
    "br",
    "hr",
    "strong",
    "em",
    "u",
    "s",
    "h1",
    "h2",
    "h3",
    "ul",
    "ol",
    "li",
    "blockquote",
    "code",
    "pre",
    "a",
}

ALLOWED_ATTRIBUTES = {"a": {"href"}}

ALLOWED_URL_SCHEMES = {"http", "https", "mailto"}


def clean_html(body: str) -> str:
    """Remove unsafe HTML while preserving allowed formatting."""
    return nh3.clean(
        body,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=ALLOWED_URL_SCHEMES,
        url_relative="deny",
        clean_content_tags={"script", "style"},
        link_rel=None,
    )
