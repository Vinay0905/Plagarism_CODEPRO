# Phase 2: CLI Pipeline & Logging System

**Status:** ✅ Complete

## Overview

Built a complete CLI-based plagiarism detection pipeline with comprehensive logging, CSV processing, and automated pairwise comparison.

## Files Created

### 1. `core/logs.py`
Centralized logging system:
- **Dual output**: Console + file (`plagiarism.log`)
- **Format**: `YYYY-MM-DD HH:MM:SS | logger | LEVEL | message`
- **Configurable**: Log level, file path, format strings

**Functions:**
```python
setup_logging(log_file="plagiarism.log", log_level=INFO)
get_logger(name="plagiarism_detector") -> Logger
```

### 2. `core/detector.py`
Main detection pipeline with 4 stages:

**Stage 1: Load Submissions**
- Read CSV with `student_id`, `submission_code` (or `submission_file_path`), `language`
- Validate and handle missing/empty entries

**Stage 2: Generate Fingerprints**
- Normalize code using `normalize.py`
- Generate Winnowing fingerprints
- Progress tracking with `tqdm`

**Stage 3: Compute Similarities**
- Pairwise Jaccard similarity: n(n-1)/2 comparisons
- Flag pairs above threshold
- Log high-similarity warnings

**Stage 4: Export Results**
- Save to CSV: `student1, student2, similarity_score`
- Sorted by similarity (descending)

### 3. `sample.csv`
Test data with 5 submissions including lazy plagiarism examples.

### 4. `requirements.txt`
Dependencies: `pandas`, `numpy`, `tqdm`

## CLI Usage

### Basic Usage
```bash
python3 -m plagiarism_detector.core.detector \
  --csv_path sample.csv
```

### Custom Parameters
```bash
python3 -m plagiarism_detector.core.detector \
  --csv_path submissions.csv \
  --output_path results.csv \
  --k 7 \
  --w 15 \
  --threshold 0.5 \
  --log_file my_log.log
```

### Help
```bash
python3 -m plagiarism_detector.core.detector --help
```

## CLI Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `--csv_path` | *required* | Input CSV file path |
| `--output_path` | `results.csv` | Output results file |
| `--k` | 5 | k-gram size |
| `--w` | 10 | Window size |
| `--threshold` | 0.3 | Similarity threshold |
| `--log_file` | `plagiarism.log` | Log file path |
| `--quiet` | False | Suppress console output |

## Test Results

**Sample Run:**
```
Total submissions: 5
Total comparisons: 10
Flagged pairs (≥ 0.3): 10
```

**Top Suspicious Pairs:**
```
student_a ↔ student_b: 100% ⚠️ PLAGIARISM
student_c ↔ student_d: 100% ⚠️ PLAGIARISM
student_c ↔ student_e: 57%
student_a ↔ student_c: 50%
```

## CSV Format

Required columns:
- `student_id`: Unique identifier
- `submission_code`: Inline code (OR use `submission_file_path`)
- `language` (optional): Default is "python"

Example:
```csv
student_id,submission_code,language
student_a,"def add(a, b): return a + b",python
student_b,"def add(x, y): return x + y",python
```

## Next Steps
→ Phase 3: Streamlit UI + Unit Tests
