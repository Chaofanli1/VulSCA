# Vector —— 特征向量构建模块

本模块在 `pre` 模块的产物基础上，完成社区检测、图结构特征计算、函数 token 化，最终为每个函数社区生成由语义特征（token 向量）和结构特征（图指标）组成的双重特征向量，供 SCA 相似度计算使用。

> 注意：社区检测脚本 `info.py` 位于 `src/` 目录，但逻辑上属于本模块流水线的第一步。

---

## 前置依赖

执行本模块前，需确保 `pre` 模块流水线已完成以下产物：

- `src/pre/rawfun/<tpl>/<tag>.json` — TPL 函数体
- `src/pre/reposrawfun/<repo>.json` — Repos 函数体
- `src/pre/funinfo.json` — 全局函数信息表
- `src/graph/final_tpls/<tpl>/<tag>/<tpl>:<tag>.graphml` — TPL 规范化调用图
- `src/graph/final_repos/<repo>/<repo>.graphml` — Repos 规范化调用图

---

## 完整执行顺序

### 第一步：社区检测（Infomap）

对规范化调用图使用 Infomap 算法进行社区划分，将图中节点聚类为若干功能社区。

```bash
# TPL 全量
python src/info.py --mode tpl

# TPL 单个项目
python src/info.py --mode tpl --project <tpl_name>

# Repos 全量
python src/info.py --mode repos

# Repos 单个项目
python src/info.py --mode repos --project <repo_name>
```

- 依赖：`src/graph/final_tpls/`（TPL）、`src/graph/final_repos/`（Repos）
- TPL 输出：`src/funcom/tplpkl/<tpl>/<tag>.pkl`，格式：`{module_id: [节点列表]}`
- Repos 输出：`src/funcom/repospkl/<repo>.pkl`
- 自动跳过已处理项目

---

### 第二步：社区哈希与节点映射

将每个社区的子图结构哈希化，建立社区 ID 与图哈希的映射索引。

**TPL：**
```bash
python src/Vector/fun.py
```
- 依赖：`src/graph/final_tpls/`、`src/funcom/tplpkl/`
- 输出：
  - `src/Vector/cpdict.json` — `tpl:tag:comidx` → 内容哈希（保留节点名）
  - `src/Vector/normdict.json` — `tpl:tag:comidx` → 归一化哈希（节点序号化）
  - `src/Vector/hashglist.json` — 内容哈希 → 节点列表
  - `src/Vector/cpmap.json` — 内容哈希 → 社区 ID 列表（去重聚合）
  - `src/Vector/normmap.json` — 归一化哈希 → 社区 ID 列表
  - `src/Vector/commutites.pkl` — 归一化哈希 → NetworkX 子图对象

**Repos：**
```bash
python src/Vector/reposfun.py
```
- 依赖：`src/graph/final_repos/`、`src/funcom/repospkl/`
- 输出：
  - `src/Vector/reposnormdict.json` — `repo:comidx` → 归一化哈希
  - `src/Vector/reposhashglist.json` — `repo:comidx` → 节点列表
  - `src/Vector/reposcommutites.pkl` — 归一化哈希 → NetworkX 子图对象

---

### 第三步：图结构特征计算

计算每个社区子图的 13 项结构指标，作为结构特征向量（Z-score 归一化后使用）。

```bash
python src/Vector/zSorce.py
```
- 依赖：`src/Vector/commutites.pkl`、`src/Vector/reposcommutites.pkl`
- 输出：`src/Vector/graph_features.csv`
- 列：`hash, nodes, edges, degree_avg, density, eccentricity_avg, transitivity, bridge_number, algebraic_connectivity, reciprocity, radius, diameter, strongly_connected_components_number, weakly_connected_components_number`
- 说明：先处理 TPL 社区，再补充 Repos 社区；自动跳过 CSV 中已有记录；40 进程并行

---

### 第四步：函数 token 化

将函数源码转换为 token 索引列表，作为语义特征的基础。

**步骤 4a：TPL 函数 token 化（需先于 Repos 运行以建立词表）**
```bash
python src/Vector/build_origincode.py
```
- 依赖：`src/pre/rawfun/`
- 输出：
  - `src/Vector/origincode.pkl` — `hash → 函数源码`
  - `src/Vector/funtokens.pkl` — `hash → token 集合`
  - `src/Vector/alloriginword.json` — 全局词表 `{token: idx}`
  - `src/Vector/funidx.pkl` — `hash → 排序后的 token idx 列表`

**步骤 4b：Repos 函数 token 化（每个项目单独运行）**
```bash
python src/Vector/build_reposcode.py --project <repo_name>
```
- 依赖：`src/pre/reposrawfun/<repo_name>.json`、`src/Vector/alloriginword.json`（必须已存在）
- 输出：
  - `src/Vector/repos_<repo_name>_funtokens.pkl`
  - `src/Vector/repos_funidx.pkl` — `hash → token idx 列表`（OOV 词汇追加编号）

---

### 第五步：构建社区函数归属列表

确定每个 TPL 社区中哪些函数 hash 最早来自该社区所属的 TPL，用于后续向量合并时筛选代表性函数。

```bash
python src/Vector/comfunlist.py
```
- 依赖：`src/Vector/cpmap.json`、`src/Vector/hashglist.json`、`src/Vector/funinfo.json`（来自 `pre/build_funinfo.py`）
- 输出：`src/Vector/belongfunlist.json` — `内容哈希 → [函数hash列表]`

---

### 第六步：社区 token 向量合并

将社区内所有代表性函数的 token idx 合并为社区级语义向量。

**TPL：**
```bash
python src/Vector/comcombine.py
```
- 依赖：`src/Vector/funidx.pkl`、`src/Vector/belongfunlist.json`
- 输出：`src/Vector/tplcomlcs.pkl` — `社区哈希 → 合并后的 token idx 列表`

**Repos：**
```bash
python src/Vector/reposcombine.py
```
- 依赖：`src/Vector/repos_funidx.pkl`、`src/Vector/reposhashglist.json`
- 输出：`src/Vector/reposcomlcs.pkl` — `repo:comidx → token idx 列表`

---

## 各脚本说明

| 脚本 | 用途 | 关键参数 |
|------|------|----------|
| `src/info.py` | Infomap 社区检测 | `--mode tpl/repos`, `--project` |
| `fun.py` | TPL 社区哈希与节点映射 | 无 |
| `reposfun.py` | Repos 社区哈希与节点映射 | 无 |
| `zSorce.py` | 社区图结构特征计算（13指标） | 无 |
| `build_origincode.py` | TPL 函数 token 化 + 词表构建 | 无 |
| `build_reposcode.py` | 单个 Repo 函数 token 化 | `--project <repo>` |
| `comfunlist.py` | 构建社区函数归属列表 | 无 |
| `comcombine.py` | TPL 社区 token 向量合并 | 无 |
| `reposcombine.py` | Repos 社区 token 向量合并 | 无 |
| `get_tokens.py` | token 提取工具（内部调用） | — |

---

## 各阶段产物汇总

| 产物 | 路径 |
|------|------|
| TPL 社区划分 | `src/funcom/tplpkl/<tpl>/<tag>.pkl` |
| Repos 社区划分 | `src/funcom/repospkl/<repo>.pkl` |
| TPL 社区哈希索引 | `src/Vector/cpdict.json`, `normdict.json`, `hashglist.json`, `cpmap.json`, `normmap.json` |
| TPL 社区子图 | `src/Vector/commutites.pkl` |
| Repos 社区哈希索引 | `src/Vector/reposnormdict.json`, `reposhashglist.json` |
| Repos 社区子图 | `src/Vector/reposcommutites.pkl` |
| 图结构特征 | `src/Vector/graph_features.csv` |
| TPL 词表 | `src/Vector/alloriginword.json` |
| TPL token 索引 | `src/Vector/funidx.pkl` |
| Repos token 索引 | `src/Vector/repos_funidx.pkl` |
| 社区函数归属 | `src/Vector/belongfunlist.json` |
| TPL 社区向量 | `src/Vector/tplcomlcs.pkl` |
| Repos 社区向量 | `src/Vector/reposcomlcs.pkl` |

---

## 完整执行示例

```bash
# 第一步：社区检测
python src/info.py --mode tpl
python src/info.py --mode repos

# 第二步：社区哈希与节点映射
python src/Vector/ossfpfun.py
python src/Vector/reposossfpfun.py

# 第三步：图结构特征
python src/Vector/zSorce.py

# 第四步：函数 token 化（先 TPL 建词表，再 Repos）
python src/Vector/build_origincode.py
python src/Vector/build_reposcode.py --project <repo_name>

# 第五步：社区函数归属（依赖 pre/funinfo.json）
python src/Vector/comfunlist.py

# 第六步：社区向量合并
python src/Vector/comcombine.py
python src/Vector/reposcombine.py
```
