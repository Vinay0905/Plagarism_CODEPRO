# Phase 1: Core Winnowing Algorithm & Normalization

**Status:** ✅ Complete

## Overview

Implemented the foundational Winnowing algorithm (MOSS-style) and normalization system for plagiarism detection.

## Files Created

### 1. `utils/winnow.py`
Complete Winnowing implementation:
- **k-gram generation**: Configurable k-gram size (default: 5)
- **Rolling hash**: Rabin-Karp formula (base=101, mod=10^9+9)
- **Fingerprint selection**: Window-based minimum selection (default w=10)
- **Jaccard similarity**: Set-based similarity computation

**Key Functions:**
```python
normalize_and_fingerprint(code, language="python", k=5, w=10) -> Set[int]
fingerprint(text, k=5, w=10) -> Set[int]
jaccard_similarity(fps_a, fps_b) -> float
```

### 2. `utils/normalize.py`
Token-based normalization:
- **Comment removal**: Python `#`, C/C++/Java `//`, `/* */`
- **Whitespace normalization**: Collapse to single spaces
- **Token extraction**: Regex-based tokenization
- **Identifier replacement**: `VAR0`, `VAR1`, `VAR2`, ...
- **Number replacement**: All numbers → `NUM`
- **Type keywords**: `int`, `float`, etc. → `TYPE`
- **Keyword preservation**: `if`, `for`, `while`, etc. (lowercased)

## Test Results

### Lazy Plagiarism Detection
```python
# Original
def calculate_sum(a, b):
    total = a + b
    return total

# Lazy Copy (renamed variables)
def calculate_sum(x, y):
    result = x + y
    return result

# Similarity: 100% ✅ PLAGIARISM DETECTED!
```

Both normalize to:
```
def VAR0 ( VAR1 , VAR2 ) : VAR3 = VAR1 + VAR2 return VAR3
```

## Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `k` | 5 | k-gram size for fingerprinting |
| `w` | 10 | Window size for minimum selection |

## Next Steps
→ Phase 2: CLI Pipeline + Logging System
