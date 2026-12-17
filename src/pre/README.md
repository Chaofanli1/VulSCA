# pre —— 预处理模块

本模块负责从第三方库（TPL）和目标仓库（repos）的源代码中，提取函数信息、构建函数调用图，并完成节点规范化，为后续社区检测和特征向量构建提供输入。

---

## 目录结构前提

执行前确保以下目录存在并已准备好源码：

```
src/
├── tpls/           # TPL 源码，每个子目录为一个带 git tag 的库
├── repos/          # 待检测仓库源码，每个子目录为一个项目
├── doxygen/
│   ├── doxygen     # Doxygen 可执行文件（需有执行权限）
│   └── base.conf   # Doxygen 基础配置模板
```

---

## 完整执行顺序

### 第一阶段：生成 Doxygen XML（调用图原始数据）

**TPL（有版本标签）：**
```bash
python src/pre/xmltpl.py --project <tpl_name>
```
- 输入：`src/tpls/<tpl_name>/`（git 仓库，含多个 tag）
- 输出：`src/doxygen/hxml/<tpl_name>/<tag>/xml/`
- 说明：自动遍历所有 git tag，逐版本 checkout 并调用 Doxygen 生成 XML

**Repos（无版本标签）：**
```bash
python src/pre/xmlrepos.py --project <repo_name>
```
- 输入：`src/repos/<repo_name>/`
- 输出：`src/doxygen/hreposxml/<repo_name>/xml/`
- 说明：对整个仓库直接运行 Doxygen，无需遍历 tag

---

### 第二阶段：提取函数体（rawfun）

依赖第一阶段产出的 `hxml/` 目录（用于确定版本列表），通过 ctags 从源代码提取函数体。

**TPL：**
```bash
python src/pre/repy.py --project <tpl_name>
```
- 依赖：`src/tpls/<tpl_name>/`（git 仓库）、`src/doxygen/hxml/<tpl_name>/`（版本目录）
- 输出：`src/pre/rawfun/<tpl_name>/<tag>.json`
- 格式：`{函数签名: [文件路径, [起始行, 结束行], 函数代码, md5_hash]}`
- 说明：逐版本 checkout，运行 ctags，解析函数签名、提取函数体、去注释、计算 MD5；自动跳过已处理版本

**Repos：**
```bash
python src/pre/reposrepy.py --project <repo_name>
```
- 依赖：`src/repos/<repo_name>/`
- 输出：`src/pre/reposrawfun/<repo_name>.json`

---

### 第三阶段：构建函数调用图（GraphML）

解析 Doxygen XML，提取函数间调用关系，构建有向调用图。

可单独处理一个项目：
```bash
# TPL 单个版本
python src/pre/graph.py --project <tpl_name> --version <tag>

# Repos 单个项目（version 留空）
python src/pre/graph.py --project <repo_name> --version ""
```

或批量并行处理（推荐，12 线程，自动跳过已处理项）：
```bash
python src/pre/threadinggraph.py --mode tpl                        # 全量 TPL
python src/pre/threadinggraph.py --mode tpl --project <tpl_name>   # 单个 TPL
python src/pre/threadinggraph.py --mode repos                      # 全量 Repos
python src/pre/threadinggraph.py --mode repos --project <repo_name>
```
- TPL 输出：`src/graph/tpls/<tpl_name>/<tag>/<tpl_name>:<tag>.graphml`
- Repos 输出：`src/graph/repos/<repo_name>/<repo_name>.graphml`

---

### 第四阶段：调用图节点规范化（final graph）

将 Doxygen 内部节点 ID 替换为函数 MD5 hash，生成可跨版本比对的规范化图。

**TPL（批量，自动跳过已处理）：**
```bash
python src/pre/getfinaltpl.py
```
- 依赖：`src/graph/tpls/`、`src/pre/rawfun/`
- 输出：`src/graph/final_tpls/<tpl_name>/<tag>/<tpl_name>:<tag>.graphml`

**Repos（批量，自动跳过已处理）：**
```bash
python src/pre/getfinalrepos.py
```
- 依赖：`src/graph/repos/`、`src/pre/reposrawfun/`
- 输出：`src/graph/final_repos/<repo_name>/<repo_name>.graphml`

---

### 第五阶段：提取文件时间戳（仅 TPL）

```bash
python src/pre/fortime.py
```
- 依赖：`src/pre/rawfun/`（各 TPL 函数信息）、`src/tpls/<tpl>/`（git 仓库，用于 `git log`）
- 输出：`src/pre/time/<tpl_name>.json`，格式：`{文件路径: unix_timestamp}`
- 说明：遍历所有 TPL，通过 `git log --follow` 获取每个源文件最早提交时间戳；自动跳过已处理项目

---

### 第六阶段：构建全局函数信息表

```bash
python src/pre/build_funinfo.py
```
- 依赖：`src/pre/rawfun/`、`src/pre/time/`
- 输出：`src/pre/funinfo.json`
- 格式：`{md5_hash: [出现项目数, 最早来源TPL名]}`
- 说明：统计每个函数 hash 在多少个 TPL 中出现，记录最早来源，供后续特征构建使用

---

## 各阶段产物汇总

| 阶段 | 产物路径 |
|------|---------|
| Doxygen XML（TPL） | `src/doxygen/hxml/<tpl>/<tag>/xml/` |
| Doxygen XML（Repos） | `src/doxygen/hreposxml/<repo>/xml/` |
| 函数体（TPL） | `src/pre/rawfun/<tpl>/<tag>.json` |
| 函数体（Repos） | `src/pre/reposrawfun/<repo>.json` |
| 调用图（TPL） | `src/graph/tpls/<tpl>/<tag>/<tpl>:<tag>.graphml` |
| 调用图（Repos） | `src/graph/repos/<repo>/<repo>.graphml` |
| 规范化图（TPL） | `src/graph/final_tpls/<tpl>/<tag>/<tpl>:<tag>.graphml` |
| 规范化图（Repos） | `src/graph/final_repos/<repo>/<repo>.graphml` |
| 文件时间戳（TPL） | `src/pre/time/<tpl>.json` |
| 全局函数信息表 | `src/pre/funinfo.json` |

---

## 各脚本说明

| 脚本 | 用途 | 关键参数 |
|------|------|----------|
| `xmltpl.py` | 生成 TPL Doxygen XML，逐版本遍历 | `--project <tpl>` |
| `xmlrepos.py` | 生成 Repos Doxygen XML | `--project <repo>` |
| `repy.py` | TPL 函数体提取（ctags） | `--project <tpl>` |
| `reposrepy.py` | Repos 函数体提取（ctags） | `--project <repo>` |
| `graph.py` | 构建单个调用图 | `--project`, `--version` |
| `threadinggraph.py` | 批量并行构建调用图（12线程） | `--mode tpl/repos`, `--project` |
| `getfinaltpl.py` | TPL 调用图节点规范化（并行） | 无 |
| `getfinalrepos.py` | Repos 调用图节点规范化（并行） | 无 |
| `fortime.py` | 提取 TPL 文件最早提交时间戳 | 无 |
| `build_funinfo.py` | 构建全局函数信息表 | 无 |
| `clean_gadget.py` | 代码清洗工具（repy/reposrepy 内部调用） | — |

---

## 依赖

- `doxygen`：可执行文件放在 `src/doxygen/doxygen`，配置模板为 `src/doxygen/base.conf`
- `ctags`：系统需安装 Universal Ctags（支持 `--fields=+n+S`）
- Python 包：`networkx`, `tqdm`

---

## 完整执行示例

以 TPL `abseil-cpp` 和 Repo `bimg` 为例：

```bash
# TPL 处理链路
python src/pre/xmltpl.py --project abseil-cpp
python src/pre/repy.py --project abseil-cpp
python src/pre/threadinggraph.py --mode tpl --project abseil-cpp
python src/pre/getfinaltpl.py

# Repos 处理链路
python src/pre/xmlrepos.py --project bimg
python src/pre/reposrepy.py --project bimg
python src/pre/threadinggraph.py --mode repos --project bimg
python src/pre/getfinalrepos.py

# 时间戳与函数信息表（全量，一次性运行）
python src/pre/fortime.py
python src/pre/build_funinfo.py
```
