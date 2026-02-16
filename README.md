# Plagiarism Detector - Winnowing Algorithm (MOSS-style)

A modular, phased plagiarism detection system for detecting **lazy plagiarism** (copy-paste with minor changes) using the Winnowing algorithm.

## 🎯 Project Status

| Phase | Status | Description |
|-------|--------|-------------|
| **Phase 1** | ✅ Complete | Core Winnowing + Normalization |
| **Phase 2** | ✅ Complete | CLI Pipeline + Logging |
| **Phase 3** | 🔄 In Progress | Streamlit UI + Tests |

## 🚀 Quick Start

### Installation
```bash
cd plagiarism_detector
pip3 install -r requirements.txt
```

### Run Detection (CLI)
```bash
python3 -m core.detector --csv_path sample.csv
```

### View Results
Results saved to `results.csv` and logs to `plagiarism.log`

## 📁 Project Structure

```
plagiarism_detector/
├── utils/
│   ├── winnow.py          # Winnowing algorithm
│   └── normalize.py        # Code normalization
├── core/
│   ├── logs.py            # Logging system
│   └── detector.py        # Detection pipeline + CLI
├── tests/
│   └── test_winnow.py     # Unit tests (Phase 3)
├── app.py                 # Streamlit UI (Phase 3)
├── sample.csv             # Example data
├── requirements.txt       # Dependencies
├── PHASE1.md             # Phase 1 documentation
└── PHASE2.md             # Phase 2 documentation
```

## 🔍 How It Works

1. **Normalization**: Remove comments, normalize whitespace, replace identifiers/numbers
2. **k-gram Generation**: Create overlapping k-character substrings (default k=5)
3. **Hashing**: Compute rolling hash for each k-gram (Rabin-Karp)
4. **Winnowing**: Select minimum hash in each window (default w=10)
5. **Similarity**: Compare fingerprint sets using Jaccard similarity

## 📊 Example

**Original Code:**
```python
def add(a, b):
    return a + b
```

**Lazy Copy:**
```python
def add(x, y):
    return x + y
```

**Result:** 100% similarity detected! ✅

## 🛠️ Configuration

| Parameter | Default | Description |
|-----------|---------|-------------|
| `k` | 5 | k-gram size |
| `w` | 10 | Window size |
| `threshold` | 0.3 | Similarity threshold |

## 📖 Documentation

- [PHASE1.md](PHASE1.md) - Winnowing algorithm & normalization
- [PHASE2.md](PHASE2.md) - CLI pipeline & logging

## 🧪 Testing

See Phase 3 for unit tests.

## 📝 CSV Format

```csv
student_id,submission_code,language
student_a,"def add(a,b): return a+b",python
student_b,"def add(x,y): return x+y",python
```

## 🔮 Coming in Phase 3

- Streamlit web UI
- Interactive results visualization
- Unit test suite
- Log viewer in UI

---

**Built with Python 3.10+ • Pandas • NumPy • tqdm**
