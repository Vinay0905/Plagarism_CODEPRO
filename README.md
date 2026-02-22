# Plagiarism Detector - Winnowing Algorithm (MOSS-style)

A modular, phased plagiarism detection system for detecting **lazy plagiarism** (copy-paste with minor changes) using the Winnowing algorithm.

## 🎯 Project Status

| Phase | Status | Description |
|-------|--------|-------------|
| **Phase 1** | ✅ Complete | Core Winnowing + Normalization |
| **Phase 2** | ✅ Complete | CLI Pipeline + Logging |
| **Phase 3** | ✅ Complete | Streamlit UI + Unit Tests |
| **Phase 4** | ✅ Complete | FastAPI REST API + Docker Deployment |

## 🚀 Quick Start

### Docker (Recommended)
```bash
docker compose up
```
- UI: `http://localhost:8501`
- API: `http://localhost:8000/docs`

### Local Installation
```bash
cd plagiarism_detector
pip3 install -r requirements.txt
streamlit run app.py
```

## 📁 Project Structure

```
plagiarism_detector/
├── api/                   # FastAPI backend
├── core/
│   ├── detector.py        # Detection pipeline
│   ├── report_generator.py # PDF generation
│   └── logs.py            # Logging system
├── utils/
│   ├── winnow.py          # Winnowing algorithm
│   ├── normalize.py       # Code normalization
│   └── graph_utils.py     # Network visualizations
├── tests/                 # Unit tests
├── Dockerfile.api         # API container
├── Dockerfile.ui          # UI container
└── docker-compose.yml     # Orchestration
```

## 🔍 Core Algorithms & Techniques

1. **Code Normalization**: Token-based preprocessing using Regex.
   - Cleans comments, normalizes whitespace, and abstracts identifiers (`VAR0`, `VAR1`) and literals (`NUM`) to detect logic-preserving changes.
2. **Winnowing Algorithm**: MOSS-style document fingerprinting.
   - Creates a compact signature of the code that is resistant to minor modifications.
3. **Polynomial Rolling Hash**: Efficiently computes hashes for k-grams (Rabin-Karp style).
4. **Jaccard Similarity**: Measures the overlap between fingerprint sets to calculate similarity percentages.
5. **Score Adjustment**: A custom formula that preserves 100% matches but applies a 22.56% reduction to lower scores to account for common code structures.
6. **Network Graph Analysis**: Uses **Connected Components** and **Spring Layout** algorithms (NetworkX) to visualize plagiarism clusters and high-risk student networks.

## 📊 Features

- **Multi-language Support**: Python, Java, C++, and more.
- **Interactive UI**: Drag-and-drop CSV upload with real-time progress.
- **Visualizations**: Similarity heatmaps and interactive network graphs.
- **Reports**: Automated PDF report generation with summary statistics.
- **REST API**: Full-featured API for integration with other systems.
- **Containerized**: Easy deployment with Docker.

## 📖 Documentation

- [PHASE1.md](PHASE1.md) - Algorithm details
- [PHASE2.md](PHASE2.md) - CLI & Logging
- [PHASE3.md](PHASE3.md) - UI & Testing

---

**Built with Python 3.10+ • FastAPI • Streamlit • Plotly • NetworkX**
