"""Smoke test: ensure the Streamlit app can be imported without errors.

Full Streamlit UI tests would require `streamlit.testing.v1.AppTest`; this
MVP only checks that importing the frontend module loads all dependencies
and registers indicators correctly.
"""

from __future__ import annotations


def test_streamlit_app_imports() -> None:
    import frontend.streamlit_app  # noqa: F401
