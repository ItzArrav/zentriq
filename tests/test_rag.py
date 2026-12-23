from __future__ import annotations

import math

from zentriq.config import get_settings
from zentriq.rag import embed_text


def test_embedding_is_deterministic_and_normalised():
    dim = get_settings().zentriq_embedding_dim
    a = embed_text("login form validation checkout 401")
    b = embed_text("login form validation checkout 401")
    assert len(a) == dim
    assert a == b
    assert math.isclose(sum(v * v for v in a), 1.0, rel_tol=1e-6)


def test_embeddings_differ_for_different_text():
    a = embed_text("login form validation")
    b = embed_text("pricing page dark mode toggle")
    assert a != b


def test_empty_text_is_zero_vector():
    vec = embed_text("")
    assert all(v == 0.0 for v in vec)
