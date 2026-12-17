# pre — Preprocessing Module

This module extracts function information from the source code of third-party libraries (TPLs) and target repositories (Repos), constructs function call graphs, and normalizes graph nodes to provide input for subsequent community detection and feature vector construction.

---

## Directory Structure Prerequisites

Before running this module, ensure that the following directories exist and that the source code is ready:

```
src/
├── tpls/           # TPL source code; each subdirectory contains a library with Git tags
├── repos/          # Target repository source code; each subdirectory contains a project
├── doxygen/
│   ├── doxygen     # Doxygen executable (requires execute permission)
│   └── base.conf   # Base Doxygen configuration template
```

---

## Complete Execution Sequence

### Stage 1: Generate Doxygen XML (Raw Call Graph Data)

**TPLs (with version tags):**
```bash
python src/pre/xmltpl.py --project <tpl_name>
```
- Input: `src/tpls/<tpl_name>/` (Git repository with multiple tags)
- Output: `src/doxygen/hxml/<tpl_name>/<tag>/xml/`
- Notes: Automatically iterates over all Git tags, checks out each version, and runs Doxygen to generate XML

**Repos (without version tags):**
```bash
python src/pre/xmlrepos.py --project <repo_name>
```
- Input: `src/repos/<repo_name>/`
- Output: `src/doxygen/hreposxml/<repo_name>/xml/`
- Notes: Runs Doxygen directly on the entire repository without iterating over tags

---

### Stage 2: Extract Function Bodies (rawfun)

Uses the `hxml/` directory generated in the first stage to determine the list of versions and extracts function bodies from source code using ctags.

**TPLs:**
```bash
python src/pre/repy.py --project <tpl_name>
```
- Dependencies: `src/tpls/<tpl_name>/` (Git repository), `src/doxygen/hxml/<tpl_name>/` (version directories)
- Output: `src/pre/rawfun/<tpl_name>/<tag>.json`
- Format: `{function_signature: [file_path, [start_line, end_line], function_code, md5_hash]}`
- Notes: Checks out each version, runs ctags, parses function signatures, extracts function bodies, removes comments, and computes MD5 hashes; automatically skips previously processed versions

**Repos:**
```bash
python src/pre/reposrepy.py --project <repo_name>
```
- Dependencies: `src/repos/<repo_name>/`
- Output: `src/pre/reposrawfun/<repo_name>.json`

---

### Stage 3: Construct Function Call Graphs (GraphML)

Parse Doxygen XML to extract calling relationships between functions and construct directed call graphs.

Process an individual project:
```bash
# Individual TPL version
python src/pre/graph.py --project <tpl_name> --version <tag>

# Individual target repository (leave the version parameter empty)
python src/pre/graph.py --project <repo_name> --version ""
```

Alternatively, use parallel batch processing (recommended; 12 threads, automatically skips previously processed items):
```bash
python src/pre/threadinggraph.py --mode tpl                        # All TPLs
python src/pre/threadinggraph.py --mode tpl --project <tpl_name>   # Individual TPL
python src/pre/threadinggraph.py --mode repos                      # All target repositories
python src/pre/threadinggraph.py --mode repos --project <repo_name>
```
- TPL output: `src/graph/tpls/<tpl_name>/<tag>/<tpl_name>:<tag>.graphml`
- Repos output: `src/graph/repos/<repo_name>/<repo_name>.graphml`

---

### Stage 4: Normalize Call Graph Nodes (Final Graphs)

Replace Doxygen's internal node IDs with function MD5 hashes to generate normalized graphs that can be compared across versions.

**TPLs (batch processing, automatically skips processed items):**
```bash
python src/pre/getfinaltpl.py
```
- Dependencies: `src/graph/tpls/`, `src/pre/rawfun/`
- Output: `src/graph/final_tpls/<tpl_name>/<tag>/<tpl_name>:<tag>.graphml`

**Repos (batch processing, automatically skips processed items):**
```bash
python src/pre/getfinalrepos.py
```
- Dependencies: `src/graph/repos/`, `src/pre/reposrawfun/`
- Output: `src/graph/final_repos/<repo_name>/<repo_name>.graphml`

---

### Stage 5: Extract File Timestamps (TPLs Only)

```bash
python src/pre/fortime.py
```
- Dependencies: `src/pre/rawfun/` (function information for each TPL), `src/tpls/<tpl>/` (Git repositories, used for `git log`)
- Output: `src/pre/time/<tpl_name>.json`, format: `{file_path: unix_timestamp}`
- Notes: Iterates over all TPLs and uses `git log --follow` to retrieve the earliest commit timestamp for each source file; automatically skips previously processed projects

---

### Stage 6: Construct the Global Function Information Table

```bash
python src/pre/build_funinfo.py
```
- Dependencies: `src/pre/rawfun/`, `src/pre/time/`
- Output: `src/pre/funinfo.json`
- Format: `{md5_hash: [number_of_projects, earliest_source_tpl_name]}`
- Notes: Counts the number of TPLs in which each function hash occurs and records its earliest source for subsequent feature construction

---

## Summary of Outputs by Stage

| Stage | Output Path |
|------|---------|
| Doxygen XML (TPLs) | `src/doxygen/hxml/<tpl>/<tag>/xml/` |
| Doxygen XML (Repos) | `src/doxygen/hreposxml/<repo>/xml/` |
| Function bodies (TPLs) | `src/pre/rawfun/<tpl>/<tag>.json` |
| Function bodies (Repos) | `src/pre/reposrawfun/<repo>.json` |
| Call graphs (TPLs) | `src/graph/tpls/<tpl>/<tag>/<tpl>:<tag>.graphml` |
| Call graphs (Repos) | `src/graph/repos/<repo>/<repo>.graphml` |
| Normalized graphs (TPLs) | `src/graph/final_tpls/<tpl>/<tag>/<tpl>:<tag>.graphml` |
| Normalized graphs (Repos) | `src/graph/final_repos/<repo>/<repo>.graphml` |
| File timestamps (TPLs) | `src/pre/time/<tpl>.json` |
| Global function information table | `src/pre/funinfo.json` |

---

## Script Reference

| Script | Purpose | Key Parameters |
|------|------|----------|
| `xmltpl.py` | Generate TPL Doxygen XML by iterating over versions | `--project <tpl>` |
| `xmlrepos.py` | Generate target repository Doxygen XML | `--project <repo>` |
| `repy.py` | TPL function body extraction (ctags) | `--project <tpl>` |
| `reposrepy.py` | Target repository function body extraction (ctags) | `--project <repo>` |
| `graph.py` | Construct an individual call graph | `--project`, `--version` |
| `threadinggraph.py` | Parallel batch call graph construction (12 threads) | `--mode tpl/repos`, `--project` |
| `getfinaltpl.py` | TPL call graph node normalization (parallel) | None |
| `getfinalrepos.py` | Target repository call graph node normalization (parallel) | None |
| `fortime.py` | Extract the earliest commit timestamps of TPL files | None |
| `build_funinfo.py` | Construct the global function information table | None |
| `clean_gadget.py` | Code cleaning utility (called internally by repy/reposrepy) | — |

---

## Dependencies

- `doxygen`: Place the executable at `src/doxygen/doxygen`; the configuration template is `src/doxygen/base.conf`
- `ctags`: Universal Ctags must be installed on the system (with support for `--fields=+n+S`)
- Python packages: `networkx`, `tqdm`

---

## Complete Execution Example

Using the TPL `abseil-cpp` and the target repository `bimg` as examples:

```bash
# TPL processing pipeline
python src/pre/xmltpl.py --project abseil-cpp
python src/pre/repy.py --project abseil-cpp
python src/pre/threadinggraph.py --mode tpl --project abseil-cpp
python src/pre/getfinaltpl.py

# Target repository processing pipeline
python src/pre/xmlrepos.py --project bimg
python src/pre/reposrepy.py --project bimg
python src/pre/threadinggraph.py --mode repos --project bimg
python src/pre/getfinalrepos.py

# Timestamps and global function information table (all TPLs, run once)
python src/pre/fortime.py
python src/pre/build_funinfo.py
```
