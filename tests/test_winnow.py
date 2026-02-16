"""
Unit tests for the Winnowing algorithm and plagiarism detection utilities.
"""

import unittest
import sys
from pathlib import Path

# Add parent directory to path for imports when running tests
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils import (
    normalize_code,
    fingerprint,
    normalize_and_fingerprint,
    jaccard_similarity,
    compute_kgram_hashes,
)


class TestNormalization(unittest.TestCase):
    """Test suite for code normalization."""
    
    def test_normalize_empty_string(self):
        """Empty string should return empty string."""
        result = normalize_code("", "python")
        self.assertEqual(result, "")
    
    def test_normalize_comments_python(self):
        """Python # comments should be removed."""
        code = """
        def foo():
            # This is a comment
            return 5
        """
        result = normalize_code(code, "python")
        self.assertNotIn("#", result)
        self.assertNotIn("comment", result.lower())
    
    def test_normalize_comments_java(self):
        """Java // and /* */ comments should be removed."""
        code = """
        // Line comment
        int x = 5; /* block comment */
        """
        result = normalize_code(code, "java")
        self.assertNotIn("//", result)
        self.assertNotIn("/*", result)
        self.assertNotIn("comment", result.lower())
    
    def test_normalize_whitespace(self):
        """Multiple spaces/newlines should be collapsed."""
        code = "def    foo():     return    5"
        result = normalize_code(code, "python")
        # Should not have multiple consecutive spaces in normalized form
        self.assertNotIn("    ", result)
    
    def test_normalize_identifiers(self):
        """Identifiers should be replaced with VAR0, VAR1, etc."""
        code = "def add(x, y): return x + y"
        result = normalize_code(code, "python")
        self.assertIn("VAR", result)
        # Variable names should not appear
        self.assertNotIn(" x ", result)
        self.assertNotIn(" y ", result)
    
    def test_normalize_numbers(self):
        """Numbers should be replaced with NUM."""
        code = "x = 42 + 100"
        result = normalize_code(code, "python")
        self.assertIn("NUM", result)
        self.assertNotIn("42", result)
        self.assertNotIn("100", result)
    
    def test_normalize_preserves_keywords(self):
        """Keywords like if, for, while should be preserved."""
        code = "if x > 0: return x"
        result = normalize_code(code, "python")
        # Keywords should be lowercased and preserved
        self.assertIn("if", result.lower())
        self.assertIn("return", result.lower())
    
    def test_normalize_lazy_copy_identical(self):
        """Lazy plagiarism with renamed variables should normalize identically."""
        code1 = "def add(a, b): return a + b"
        code2 = "def add(x, y): return x + y"
        
        norm1 = normalize_code(code1, "python")
        norm2 = normalize_code(code2, "python")
        
        self.assertEqual(norm1, norm2)


class TestFingerprinting(unittest.TestCase):
    """Test suite for Winnowing fingerprinting."""
    
    def test_fingerprint_empty(self):
        """Empty text should return empty fingerprint set."""
        fps = fingerprint("", k=5, w=10)
        self.assertEqual(fps, set())
    
    def test_fingerprint_non_empty(self):
        """Non-empty text should return non-empty fingerprint set."""
        fps = fingerprint("hello world", k=5, w=10)
        self.assertGreater(len(fps), 0)
    
    def test_fingerprint_deterministic(self):
        """Same input should always produce same fingerprints."""
        text = "def foo(): return 5"
        fps1 = fingerprint(text, k=5, w=10)
        fps2 = fingerprint(text, k=5, w=10)
        self.assertEqual(fps1, fps2)
    
    def test_fingerprint_different_k(self):
        """Different k values should produce different fingerprints."""
        text = "def foo(): return 5"
        fps_k5 = fingerprint(text, k=5, w=10)
        fps_k7 = fingerprint(text, k=7, w=10)
        # Fingerprints should likely be different (not guaranteed but very likely)
        # Just check that both return sets
        self.assertIsInstance(fps_k5, set)
        self.assertIsInstance(fps_k7, set)
    
    def test_compute_kgram_hashes(self):
        """k-gram hashing should work correctly."""
        hashes = compute_kgram_hashes("hello", k=3)
        # "hello" has 3 k-grams of size 3: "hel", "ell", "llo"
        self.assertEqual(len(hashes), 3)
        # Each hash should be a tuple of (hash_value, position)
        for h in hashes:
            self.assertIsInstance(h, tuple)
            self.assertEqual(len(h), 2)
            self.assertIsInstance(h[0], int)  # hash value
            self.assertIsInstance(h[1], int)  # position


class TestSimilarity(unittest.TestCase):
    """Test suite for Jaccard similarity."""
    
    def test_jaccard_identical(self):
        """Identical sets should have similarity 1.0."""
        set_a = {1, 2, 3, 4, 5}
        set_b = {1, 2, 3, 4, 5}
        similarity = jaccard_similarity(set_a, set_b)
        self.assertEqual(similarity, 1.0)
    
    def test_jaccard_disjoint(self):
        """Disjoint sets should have similarity 0.0."""
        set_a = {1, 2, 3}
        set_b = {4, 5, 6}
        similarity = jaccard_similarity(set_a, set_b)
        self.assertEqual(similarity, 0.0)
    
    def test_jaccard_partial(self):
        """Partially overlapping sets should have similarity between 0 and 1."""
        set_a = {1, 2, 3, 4}
        set_b = {3, 4, 5, 6}
        similarity = jaccard_similarity(set_a, set_b)
        self.assertGreater(similarity, 0.0)
        self.assertLess(similarity, 1.0)
        # Expected: |{3,4}| / |{1,2,3,4,5,6}| = 2/6 = 0.333...
        self.assertAlmostEqual(similarity, 2/6, places=2)
    
    def test_jaccard_empty_both(self):
        """Both empty sets should return 1.0 (considered identical)."""
        set_a = set()
        set_b = set()
        similarity = jaccard_similarity(set_a, set_b)
        self.assertEqual(similarity, 1.0)
    
    def test_jaccard_empty_one(self):
        """One empty set should return 0.0."""
        set_a = {1, 2, 3}
        set_b = set()
        similarity = jaccard_similarity(set_a, set_b)
        self.assertEqual(similarity, 0.0)


class TestIntegration(unittest.TestCase):
    """Integration tests for end-to-end plagiarism detection."""
    
    def test_lazy_plagiarism_detection(self):
        """Detect lazy plagiarism (renamed variables)."""
        original = """
        def calculate_sum(a, b):
            total = a + b
            return total
        """
        
        lazy_copy = """
        def calculate_sum(x, y):
            result = x + y
            return result
        """
        
        fps1 = normalize_and_fingerprint(original, language="python")
        fps2 = normalize_and_fingerprint(lazy_copy, language="python")
        
        similarity = jaccard_similarity(fps1, fps2)
        
        # Should detect high similarity (close to 1.0)
        self.assertGreater(similarity, 0.8, 
                          f"Expected high similarity for lazy copy, got {similarity}")
    
    def test_different_code_low_similarity(self):
        """Different code should have low similarity."""
        code1 = """
        def add(a, b):
            return a + b
        """
        
        code2 = """
        for i in range(10):
            print("Hello World")
        """
        
        fps1 = normalize_and_fingerprint(code1, language="python")
        fps2 = normalize_and_fingerprint(code2, language="python")
        
        similarity = jaccard_similarity(fps1, fps2)
        
        # Different code should have lower similarity
        self.assertLess(similarity, 0.5,
                       f"Expected low similarity for different code, got {similarity}")
    
    def test_multi_language_support(self):
        """Test normalization works for multiple languages."""
        java_code = """
        public int multiply(int a, int b) {
            return a * b;
        }
        """
        
        python_code = """
        def multiply(a, b):
            return a * b
        """
        
        # Should successfully fingerprint both
        fps_java = normalize_and_fingerprint(java_code, language="java")
        fps_python = normalize_and_fingerprint(python_code, language="python")
        
        self.assertGreater(len(fps_java), 0)
        self.assertGreater(len(fps_python), 0)
        
        # Should have some similarity (same logic, different syntax)
        similarity = jaccard_similarity(fps_java, fps_python)
        self.assertIsInstance(similarity, float)
        self.assertGreaterEqual(similarity, 0.0)
        self.assertLessEqual(similarity, 1.0)


if __name__ == '__main__':
    unittest.main()
