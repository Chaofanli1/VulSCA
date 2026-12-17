# VulSCA —— 基于函数社区的软件成分分析系统

VulSCA 通过对 C/C++ 项目的函数调用图进行社区检测，提取结构特征和语义特征，实现第三方库（TPL）在目标仓库（Repos）中的使用检测。

---

## 整体架构

```
src/
├── pre/        # 预处理：函数提取、调用图构建与规范化
├── Vector/     # 特征构建：社区检测、图特征、token 化、向量合并
├── SCA/        # 相似度计算：向量构建、GPU 比对、F1 评估
├── info.py     # 社区检测入口（Infomap，Vector 流水线第一步）
├── tpls/       # 第三方库源码（每个子目录为一个带 git tag 的库）
├── repos/      # 待检测目标仓库源码
├── doxygen/    # Doxygen 可执行文件、配置模板及 XML 输出
├── graph/      # 调用图文件（原始图与规范化图）
└── funcom/     # 社区划分结果（pkl 格式）
```

---

## 各模块说明

### `pre/` —— 预处理模块

从 TPL 和 Repos 源码中提取函数信息、构建函数调用图，并完成节点规范化。

主要步骤：
1. `xmltpl.py` / `xmlrepos.py` — 调用 Doxygen 生成 XML 调用图原始数据
2. `repy.py` / `reposrepy.py` — 使用 ctags 提取函数体，计算 MD5 hash
3. `threadinggraph.py` / `graph.py` — 解析 XML，构建 GraphML 格式调用图
4. `getfinaltpl.py` / `getfinalrepos.py` — 将节点 ID 替换为函数 hash，规范化调用图
5. `fortime.py` — 获取 TPL 各源文件的最早 git 提交时间戳
6. `build_funinfo.py` — 统计每个函数 hash 的来源 TPL 及出现次数

详见 [pre/README.md](pre/README.md)

---

### `Vector/` —— 特征向量构建模块

在规范化调用图的基础上，对每个函数社区提取双重特征（结构 + 语义）。

主要步骤：
1. `info.py` — Infomap 算法社区检测，将调用图节点聚类为功能社区
2. `ossfpfun.py` / `reposossfpfun.py` — 社区子图哈希化，建立映射索引
3. `zSorce.py` — 计算每个社区的 13 项图结构指标（密度、连通性等）
4. `build_origincode.py` — TPL 函数 token 化，构建全局词表
5. `build_reposcode.py` — 单个 Repo 函数 token 化（使用 TPL 词表）
6. `comfunlist.py` — 建立社区与代表性函数 hash 的归属关系
7. `comcombine.py` / `reposcombine.py` — 合并社区内函数 token，生成社区级语义向量

详见 [Vector/README.md](Vector/README.md)

---

### `SCA/` —— 相似度计算与评估模块

将特征向量打包后，在 GPU 上执行大规模相似度计算，输出 TPL-Repos 社区匹配结果并评估精度。

主要步骤：
1. `prepare_vectors.py` — 合并语义向量与结构特征，Z-score 归一化，保存为 `.npz`
2. `run_sca.py` — CUDA 核函数并行计算余弦相似度 + Jaccard 相似度，筛选高相似对
3. `F1.py` — 与 ground truth 对比，计算不同阈值下的 Precision / Recall / F1

详见 [SCA/README.md](SCA/README.md)

---

## 完整运行流程

```
[源码]
  │
  ▼
pre/xmltpl.py & xmlrepos.py          # 生成 Doxygen XML
  │
  ▼
pre/repy.py & reposrepy.py           # 提取函数体（ctags）
  │
  ▼
pre/threadinggraph.py                # 构建调用图（GraphML）
  │
  ▼
pre/getfinaltpl.py & getfinalrepos.py # 调用图节点规范化
  │
  ▼
pre/fortime.py → pre/build_funinfo.py # 函数时间戳 & 来源信息
  │
  ▼
info.py --mode tpl/repos             # Infomap 社区检测
  │
  ▼
Vector/ossfpfun.py & reposossfpfun.py # 社区哈希映射
  │
  ▼
Vector/zSorce.py                     # 图结构特征（13指标）
  │
  ▼
Vector/build_origincode.py           # TPL token 化 + 词表
Vector/build_reposcode.py            # Repos token 化
  │
  ▼
Vector/comfunlist.py                 # 社区函数归属
  │
  ▼
Vector/comcombine.py & reposcombine.py # 社区向量合并
  │
  ▼
SCA/prepare_vectors.py               # 构建最终特征向量（.npz）
  │
  ▼
SCA/run_sca.py                       # GPU 相似度计算
  │
  ▼
SCA/F1.py                            # 评估 F1
```

---

## 关键数据流

| 数据 | 格式 | 生产者 | 消费者 |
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

## 环境安装

### 1. Python 环境（conda）

```bash
conda env create -f src/environment.yml
conda activate VulSCA
```

`src/environment.yml` 中记录了完整依赖，核心包版本如下：

| 包 | 版本 |
|----|------|
| Python | 3.9.7 |
| networkx | 2.6.3 |
| numba | 0.54.1 |
| llvmlite | 0.37.0 |
| numpy | 1.20.3 |
| pandas | 1.3.4 |
| scipy | 1.7.1 |
| tqdm | 4.62.3 |
| infomap | 最新版 |

> `run_sca.py` 使用 `numba.cuda` 进行 GPU 加速，需要 CUDA 环境。若无 GPU，该步骤无法运行。

---

### 2. Doxygen

将 Doxygen 可执行文件放到 `src/doxygen/doxygen`，并确保有执行权限：

```bash
chmod +x src/doxygen/doxygen
```

---

### 3. ctags

本项目使用 **Exuberant Ctags**，版本信息：

```
Exuberant Ctags 5.9~svn20110310, Copyright (C) 1996-2009 Darren Hiebert
  Addresses: <dhiebert@users.sourceforge.net>, http://ctags.sourceforge.net
  Optional compiled features: +wildcards, +regex
```

Ubuntu/Debian 安装：

```bash
sudo apt-get install exuberant-ctags
```

验证版本：

```bash
ctags --version
```

> 注意：不要安装 Universal Ctags（`u-ctags`），其参数格式与 Exuberant Ctags 不同，会导致函数提取失败。