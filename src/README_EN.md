# VulSCA — Software Composition Analysis Based on Function Communities

VulSCA detects the use of third-party libraries (TPLs) in target repositories (Repos) by performing community detection on function call graphs of C/C++ projects and extracting structural and semantic features.

---

## Overall Architecture

```
src/
├── pre/        # Preprocessing: function extraction, call graph construction and normalization
├── Vector/     # Feature construction: community detection, graph features, tokenization, vector merging
├── SCA/        # Similarity computation: vector construction, GPU-based comparison, F1 evaluation
├── info.py     # Community detection entry point (Infomap, first step of the Vector pipeline)
├── tpls/       # Third-party library source code (each subdirectory contains a library with Git tags)
├── repos/      # Source code of target repositories to analyze
├── doxygen/    # Doxygen executable, configuration templates, and XML output
├── graph/      # Call graph files (raw and normalized graphs)
└── funcom/     # Community partitioning results (PKL format)
```

---

## Module Descriptions

### `pre/` — Preprocessing Module

Extracts function information from TPL and target repository source code, constructs function call graphs, and normalizes graph nodes.

Main steps:
1. `xmltpl.py` / `xmlrepos.py` — Run Doxygen to generate raw XML call graph data
2. `repy.py` / `reposrepy.py` — Extract function bodies using ctags and compute MD5 hashes
3. `threadinggraph.py` / `graph.py` — Parse XML and construct call graphs in GraphML format
4. `getfinaltpl.py` / `getfinalrepos.py` — Normalize call graphs by replacing node IDs with function hashes
5. `fortime.py` — Retrieve the earliest Git commit timestamp for each TPL source file
6. `build_funinfo.py` — Identify the source TPLs and occurrence count for each function hash

See [pre/README.md](pre/README.md) for details.

---

### `Vector/` — Feature Vector Construction Module

Extracts two types of features (structural and semantic) for each function community based on normalized call graphs.

Main steps:
1. `info.py` — Perform community detection using the Infomap algorithm to cluster call graph nodes into functional communities
2. `ossfpfun.py` / `reposossfpfun.py` — Hash community subgraphs and build mapping indexes
3. `zSorce.py` — Compute 13 graph structural metrics for each community (density, connectivity, etc.)
4. `build_origincode.py` — Tokenize TPL functions and build a global vocabulary
5. `build_reposcode.py` — Tokenize functions in an individual repository using the TPL vocabulary
6. `comfunlist.py` — Map communities to their representative function hashes
7. `comcombine.py` / `reposcombine.py` — Combine function tokens within each community to generate community-level semantic vectors

See [Vector/README.md](Vector/README.md) for details.

---

### `SCA/` — Similarity Computation and Evaluation Module

Packages feature vectors and performs large-scale GPU-based similarity computation to produce community matching results between TPLs and target repositories and evaluate detection accuracy.

Main steps:
1. `prepare_vectors.py` — Combine semantic vectors and structural features, apply Z-score normalization, and save the results as `.npz` files
2. `run_sca.py` — Compute cosine similarity and Jaccard similarity in parallel using CUDA kernels and filter for highly similar pairs
3. `F1.py` — Compare results against the ground truth and calculate Precision / Recall / F1 at different thresholds

See [SCA/README.md](SCA/README.md) for details.

---

## Complete Execution Workflow

```
[Source Code]
  │
  ▼
pre/xmltpl.py & xmlrepos.py          # Generate Doxygen XML
  │
  ▼
pre/repy.py & reposrepy.py           # Extract function bodies (ctags)
  │
  ▼
pre/threadinggraph.py                # Construct call graphs (GraphML)
  │
  ▼
pre/getfinaltpl.py & getfinalrepos.py # Normalize call graph nodes
  │
  ▼
pre/fortime.py → pre/build_funinfo.py # Function timestamps & provenance information
  │
  ▼
info.py --mode tpl/repos             # Infomap community detection
  │
  ▼
Vector/ossfpfun.py & reposossfpfun.py # Community hash mapping
  │
  ▼
Vector/zSorce.py                     # Graph structural features (13 metrics)
  │
  ▼
Vector/build_origincode.py           # TPL tokenization + vocabulary
Vector/build_reposcode.py            # Target repository tokenization
  │
  ▼
Vector/comfunlist.py                 # Community-function membership
  │
  ▼
Vector/comcombine.py & reposcombine.py # Merge community vectors
  │
  ▼
SCA/prepare_vectors.py               # Construct final feature vectors (.npz)
  │
  ▼
SCA/run_sca.py                       # GPU-based similarity computation
  │
  ▼
SCA/F1.py                            # Evaluate F1
```

---

## Key Data Flows

| Data | Format | Producer | Consumer |
|------|------|--------|--------|
| `pre/rawfun/<tpl>/<tag>.json` | JSON | `repy.py` | `getfinaltpl.py`, `build_origincode.py` |
| `pre/reposrawfun/<repo>.json` | JSON | `reposrepy.py` | `getfinalrepos.py`, `build_reposcode.py` |
| `graph/final_tpls/` | GraphML | `getfinaltpl.py` | `info.py`, `ossfpfun.py` |
| `graph/final_repos/` | GraphML | `getfinalrepos.py` | `info.py`, `reposossfpfun.py` |
| `funcom/tplpkl/` | Pickle | `info.py` | `ossfpfun.py` |
| `funcom/repospkl/` | Pickle | `info.py` | `reposossfpfun.py` |
| `Vector/graph_features.csv` | CSV | `zSorce.py` | `prepare_vectors.py` |
| `Vector/tplcomlcs.pkl` | Pickle | `comcombine.py` | `prepare_vectors.py` |
| `Vector/reposcomlcs.pkl` | Pickle | `reposcombine.py` | `prepare_vectors.py` |
| `SCA/tpl_vectors.npz` | NPZ | `prepare_vectors.py` | `run_sca.py` |
| `SCA/repos_vectors.npz` | NPZ | `prepare_vectors.py` | `run_sca.py` |
| `SCA/results.npz` | NPZ | `run_sca.py` | `F1.py` |

---

## Environment Setup

### 1. Python Environment (Conda)

```bash
conda env create -f src/environment.yml
conda activate VulSCA
```

The complete list of dependencies is specified in `src/environment.yml`. The core package versions are listed below:

| Package | Version |
|----|------|
| Python | 3.9.7 |
| networkx | 2.6.3 |
| numba | 0.54.1 |
| llvmlite | 0.37.0 |
| numpy | 1.20.3 |
| pandas | 1.3.4 |
| scipy | 1.7.1 |
| tqdm | 4.62.3 |
| infomap | Latest |

> `run_sca.py` uses `numba.cuda` for GPU acceleration and requires a CUDA environment. This step cannot run without a GPU.

---

### 2. Doxygen

Place the Doxygen executable at `src/doxygen/doxygen` and ensure that it has execute permission:

```bash
chmod +x src/doxygen/doxygen
```

---

### 3. ctags

This project uses **Exuberant Ctags** with the following version information:

```
Exuberant Ctags 5.9~svn20110310, Copyright (C) 1996-2009 Darren Hiebert
  Addresses: <dhiebert@users.sourceforge.net>, http://ctags.sourceforge.net
  Optional compiled features: +wildcards, +regex
```

Installation on Ubuntu/Debian:

```bash
sudo apt-get install exuberant-ctags
```

Verify the version:

```bash
ctags --version
```

> Note: Do not install Universal Ctags (`u-ctags`), as its parameter format differs from that of Exuberant Ctags, which will cause function extraction to fail.
