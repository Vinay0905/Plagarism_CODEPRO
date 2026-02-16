"""
Utilities package for plagiarism detection.
"""

from .winnow import (
    fingerprint,
    normalize_and_fingerprint,
    jaccard_similarity,
    compute_kgram_hashes,
    select_fingerprints,
)

from .normalize import normalize_code

__all__ = [
    'fingerprint',
    'normalize_and_fingerprint',
    'jaccard_similarity',
    'compute_kgram_hashes',
    'select_fingerprints',
    'normalize_code',
]
