"""
Winnowing Algorithm Implementation for Plagiarism Detection
Based on MOSS-style fingerprinting using rolling hash and minimum window selection.

References:
- Schleimer, S., Wilkerson, D. S., & Aiken, A. (2003).
  "Winnowing: Local Algorithms for Document Fingerprinting"
"""

from typing import Set, List, Tuple
from .normalize import normalize_code


def compute_hash(s: str, base: int = 101, mod: int = 10**9 + 9) -> int:
    """
    Compute a simple polynomial rolling hash for a string.
    
    Args:
        s: Input string (k-gram)
        base: Base for polynomial hash (default: 101)
        mod: Modulus for hash (default: 10^9 + 9)
    
    Returns:
        Hash value as integer
    """
    hash_value = 0
    for char in s:
        hash_value = (hash_value * base + ord(char)) % mod
    return hash_value


def generate_kgrams(text: str, k: int = 5) -> List[str]:
    """
    Generate all contiguous k-grams from the input text.
    
    Args:
        text: Input text string
        k: Size of each k-gram (default: 5)
    
    Returns:
        List of k-gram strings
    """
    if len(text) < k:
        return [text] if text else []
    
    kgrams = []
    for i in range(len(text) - k + 1):
        kgrams.append(text[i:i + k])
    return kgrams


def compute_kgram_hashes(text: str, k: int = 5, base: int = 101, mod: int = 10**9 + 9) -> List[Tuple[int, int]]:
    """
    Generate k-grams and compute rolling hashes for each.
    
    Args:
        text: Input text string
        k: Size of each k-gram (default: 5)
        base: Base for polynomial hash (default: 101)
        mod: Modulus for hash (default: 10^9 + 9)
    
    Returns:
        List of (hash_value, position) tuples
    """
    if len(text) < k:
        if text:
            return [(compute_hash(text, base, mod), 0)]
        return []
    
    hashes = []
    # Compute initial hash for the first k-gram
    current_hash = 0
    base_power = 1
    
    for i in range(k):
        current_hash = (current_hash * base + ord(text[i])) % mod
        if i < k - 1:
            base_power = (base_power * base) % mod
    
    hashes.append((current_hash, 0))
    
    # Rolling hash for subsequent k-grams
    for i in range(1, len(text) - k + 1):
        # Remove the leftmost character and add the new rightmost character
        current_hash = (current_hash - ord(text[i - 1]) * base_power) % mod
        current_hash = (current_hash * base + ord(text[i + k - 1])) % mod
        current_hash = (current_hash + mod) % mod  # Ensure positive
        hashes.append((current_hash, i))
    
    return hashes


def select_fingerprints(hashes: List[Tuple[int, int]], w: int = 10) -> Set[int]:
    """
    Select fingerprints using the Winnowing algorithm.
    
    Slide a window of size w over the hash list and select the minimum hash
    in each window. This ensures document coverage while reducing fingerprint count.
    
    Args:
        hashes: List of (hash_value, position) tuples
        w: Window size (default: 10)
    
    Returns:
        Set of selected fingerprint hash values
    """
    if not hashes:
        return set()
    
    if len(hashes) < w:
        # If we have fewer hashes than window size, select the minimum
        return {min(hashes, key=lambda x: x[0])[0]}
    
    fingerprints = set()
    min_hash_in_prev_window = None
    
    for i in range(len(hashes) - w + 1):
        # Get the window of w consecutive hashes
        window = hashes[i:i + w]
        
        # Find the minimum hash in this window
        min_hash, min_pos = min(window, key=lambda x: (x[0], x[1]))
        
        # Select this fingerprint (deduplication happens via set)
        fingerprints.add(min_hash)
        min_hash_in_prev_window = min_hash
    
    return fingerprints


def fingerprint(text: str, k: int = 5, w: int = 10) -> Set[int]:
    """
    Generate Winnowing fingerprints for the given text.
    
    Args:
        text: Input text (should already be normalized)
        k: k-gram size (default: 5)
        w: Window size (default: 10)
    
    Returns:
        Set of fingerprint hash values
    """
    if not text:
        return set()
    
    # Generate k-gram hashes
    hashes = compute_kgram_hashes(text, k)
    
    # Select fingerprints using winnowing
    fingerprints = select_fingerprints(hashes, w)
    
    return fingerprints


def normalize_and_fingerprint(
    code: str,
    language: str = "python",
    k: int = 5,
    w: int = 10
) -> Set[int]:
    """
    Normalize code and generate Winnowing fingerprints.
    
    This is the main entry point for the plagiarism detection pipeline.
    
    Args:
        code: Raw source code or text
        language: Programming language (default: "python")
        k: k-gram size (default: 5)
        w: Window size (default: 10)
    
    Returns:
        Set of fingerprint hash values
    """
    # Normalize the code using the user-provided normalization function
    normalized_text = normalize_code(code, language)
    
    # Generate fingerprints
    fps = fingerprint(normalized_text, k, w)
    
    return fps


def jaccard_similarity(fps_a: Set[int], fps_b: Set[int]) -> float:
    """
    Compute Jaccard similarity between two fingerprint sets.
    
    Jaccard similarity = |A ∩ B| / |A ∪ B|
    
    Args:
        fps_a: First fingerprint set
        fps_b: Second fingerprint set
    
    Returns:
        Similarity score in range [0.0, 1.0]
    """
    # Handle empty sets gracefully
    if not fps_a and not fps_b:
        return 1.0  # Both empty, considered identical
    
    if not fps_a or not fps_b:
        return 0.0  # One empty, no similarity
    
    intersection = len(fps_a & fps_b)
    union = len(fps_a | fps_b)
    
    if union == 0:
        return 0.0
    
    return intersection / union


# Example usage and testing
if __name__ == "__main__":
    # Simple test
    sample_code_1 = "def add(a, b): return a + b"
    sample_code_2 = "def add(x, y): return x + y"
    
    fps1 = normalize_and_fingerprint(sample_code_1, language="python")
    fps2 = normalize_and_fingerprint(sample_code_2, language="python")
    
    similarity = jaccard_similarity(fps1, fps2)
    print(f"Fingerprints 1: {len(fps1)} fingerprints")
    print(f"Fingerprints 2: {len(fps2)} fingerprints")
    print(f"Jaccard Similarity: {similarity:.4f}")
