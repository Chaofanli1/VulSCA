# Vector — Feature Vector Construction Module

Building on the outputs of the `pre` module, this module performs community detection, graph structural feature computation, and function tokenization. It ultimately generates a dual-feature vector for each function community, consisting of semantic features (token vectors) and structural features (graph metrics), for use in SCA similarity computation.

> Note: The community detection script `info.py` is located in the `src/` directory but logically belongs to the first step of this module's pipeline.

---

## Prerequisites

Before running this module, ensure that the `pre` module pipeline has generated the following outputs:

- `src/pre/rawfun/<tpl>/<tag>.json` — TPL function bodies
- `src/pre/reposrawfun/<repo>.json` — Target repository function bodies
- `src/pre/funinfo.json` — Global function information table
- `src/graph/final_tpls/<tpl>/<tag>/<tpl>:<tag>.graphml` — Normalized TPL call graphs
- `src/graph/final_repos/<repo>/<repo>.graphml` — Normalized target repository call graphs

---

## Complete Execution Sequence

### Step 1: Community Detection (Infomap)

Apply the Infomap algorithm to normalized call graphs to partition them into functional communities by clustering graph nodes.

```bash
# All TPLs
python src/info.py --mode tpl

# Individual TPL project
python src/info.py --mode tpl --project <tpl_name>

# All target repositories
python src/info.py --mode repos

# Individual target repository
python src/info.py --mode repos --project <repo_name>
```

- Dependencies: `src/graph/final_tpls/` (TPLs), `src/graph/final_repos/` (Repos)
- TPL output: `src/funcom/tplpkl/<tpl>/<tag>.pkl`, format: `{module_id: [list of nodes]}`
- Repos output: `src/funcom/repospkl/<repo>.pkl`
- Automatically skips previously processed projects

---

### Step 2: Community Hashing and Node Mapping

Hash the subgraph structure of each community and build mapping indexes between community IDs and graph hashes.

**TPLs:**
```bash
python src/Vector/fun.py
```
- Dependencies: `src/graph/final_tpls/`, `src/funcom/tplpkl/`
- Outputs:
  - `src/Vector/cpdict.json` — `tpl:tag:comidx` → content hash (preserving node names)
  - `src/Vector/normdict.json` — `tpl:tag:comidx` → normalized hash (nodes assigned numeric IDs)
  - `src/Vector/hashglist.json` — content hash → list of nodes
  - `src/Vector/cpmap.json` — content hash → list of community IDs (deduplicated and aggregated)
  - `src/Vector/normmap.json` — normalized hash → list of community IDs
  - `src/Vector/commutites.pkl` — normalized hash → NetworkX subgraph object

**Repos:**
```bash
python src/Vector/reposfun.py
```
- Dependencies: `src/graph/final_repos/`, `src/funcom/repospkl/`
- Outputs:
  - `src/Vector/reposnormdict.json` — `repo:comidx` → normalized hash
  - `src/Vector/reposhashglist.json` — `repo:comidx` → list of nodes
  - `src/Vector/reposcommutites.pkl` — normalized hash → NetworkX subgraph object

---

### Step 3: Graph Structural Feature Computation

Compute 13 structural metrics for each community subgraph to form a structural feature vector (used after Z-score normalization).

```bash
python src/Vector/zSorce.py
```

- Dependencies: `src/Vector/commutites.pkl`, `src/Vector/reposcommutites.pkl`
- Output: `src/Vector/graph_features.csv`
- Columns: `hash, nodes, edges, degree_avg, density, eccentricity_avg, transitivity, bridge_number, algebraic_connectivity, reciprocity, radius, diameter, strongly_connected_components_number, weakly_connected_components_number`
- Notes: Processes TPL communities first, then adds target repository communities; automatically skips existing records in the CSV file; uses 40 parallel processes

---

### Step 4: Function Tokenization

Convert function source code into lists of token indices as the basis for semantic features.

**Step 4a: TPL Function Tokenization (must run before Repos to build the vocabulary)**
```bash
python src/Vector/build_origincode.py
```
- Dependencies: `src/pre/rawfun/`
- Outputs:
  - `src/Vector/origincode.pkl` — `hash → function source code`
  - `src/Vector/funtokens.pkl` — `hash → set of tokens`
  - `src/Vector/alloriginword.json` — global vocabulary `{token: idx}`
  - `src/Vector/funidx.pkl` — `hash → sorted list of token indices`

**Step 4b: Target Repository Function Tokenization (run separately for each project)**
```bash
python src/Vector/build_reposcode.py --project <repo_name>
```
- Dependencies: `src/pre/reposrawfun/<repo_name>.json`, `src/Vector/alloriginword.json` (must already exist)
- Outputs:
  - `src/Vector/repos_<repo_name>_funtokens.pkl`
  - `src/Vector/repos_funidx.pkl` — `hash → list of token indices` (new indices are assigned to out-of-vocabulary (OOV) tokens)

---

### Step 5: Construct Community Function Membership Lists

Identify which function hashes in each TPL community first originated from the TPL to which the community belongs. This information is used to select representative functions during subsequent vector merging.

```bash
python src/Vector/comfunlist.py
```
- Dependencies: `src/Vector/cpmap.json`, `src/Vector/hashglist.json`, `src/Vector/funinfo.json` (from `pre/build_funinfo.py`)
- Output: `src/Vector/belongfunlist.json` — `content hash → [list of function hashes]`

---

### Step 6: Community Token Vector Merging

Merge the token indices of all representative functions within each community into a community-level semantic vector.

**TPLs:**
```bash
python src/Vector/comcombine.py
```
- Dependencies: `src/Vector/funidx.pkl`, `src/Vector/belongfunlist.json`
- Output: `src/Vector/tplcomlcs.pkl` — `community hash → merged list of token indices`

**Repos:**
```bash
python src/Vector/reposcombine.py
```
- Dependencies: `src/Vector/repos_funidx.pkl`, `src/Vector/reposhashglist.json`
- Output: `src/Vector/reposcomlcs.pkl` — `repo:comidx → list of token indices`

---

## Script Reference

| Script | Purpose | Key Parameters |
|------|------|----------|
| `src/info.py` | Infomap community detection | `--mode tpl/repos`, `--project` |
| `fun.py` | TPL community hashing and node mapping | None |
| `reposfun.py` | Target repository community hashing and node mapping | None |
| `zSorce.py` | Community graph structural feature computation (13 metrics) | None |
| `build_origincode.py` | TPL function tokenization and vocabulary construction | None |
| `build_reposcode.py` | Function tokenization for an individual repository | `--project <repo>` |
| `comfunlist.py` | Community function membership list construction | None |
| `comcombine.py` | TPL community token vector merging | None |
| `reposcombine.py` | Target repository community token vector merging | None |
| `get_tokens.py` | Token extraction utility (called internally) | — |

---

## Summary of Outputs by Stage

| Output | Path |
|------|------|
| TPL community partitioning | `src/funcom/tplpkl/<tpl>/<tag>.pkl` |
| Target repository community partitioning | `src/funcom/repospkl/<repo>.pkl` |
| TPL community hash indexes | `src/Vector/cpdict.json`, `normdict.json`, `hashglist.json`, `cpmap.json`, `normmap.json` |
| TPL community subgraphs | `src/Vector/commutites.pkl` |
| Target repository community hash indexes | `src/Vector/reposnormdict.json`, `reposhashglist.json` |
| Target repository community subgraphs | `src/Vector/reposcommutites.pkl` |
| Graph structural features | `src/Vector/graph_features.csv` |
| TPL vocabulary | `src/Vector/alloriginword.json` |
| TPL token indices | `src/Vector/funidx.pkl` |
| Target repository token indices | `src/Vector/repos_funidx.pkl` |
| Community function membership | `src/Vector/belongfunlist.json` |
| TPL community vectors | `src/Vector/tplcomlcs.pkl` |
| Target repository community vectors | `src/Vector/reposcomlcs.pkl` |

---

## Complete Execution Example

```bash
# Step 1: Community detection
python src/info.py --mode tpl
python src/info.py --mode repos

# Step 2: Community hashing and node mapping
python src/Vector/ossfpfun.py
python src/Vector/reposossfpfun.py

# Step 3: Graph structural features
python src/Vector/zSorce.py

# Step 4: Function tokenization (build the TPL vocabulary first, then tokenize Repos)
python src/Vector/build_origincode.py
python src/Vector/build_reposcode.py --project <repo_name>

# Step 5: Community function membership (requires pre/funinfo.json)
python src/Vector/comfunlist.py

# Step 6: Community vector merging
python src/Vector/comcombine.py
python src/Vector/reposcombine.py
```
