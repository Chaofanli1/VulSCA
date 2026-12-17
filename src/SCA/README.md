# SCA —— 相似度计算与评估模块

本模块读取 `Vector` 模块生成的社区特征向量，在 GPU 上执行大规模相似度计算，输出 TPL 社区与 Repos 社区之间的匹配结果，并与 ground truth 对比评估 F1 指标。

---

## 前置依赖

执行本模块前，需确保 `Vector` 模块流水线已完成以下产物：

- `src/Vector/tplcomlcs.pkl` — TPL 社区语义向量（token idx 列表）
- `src/Vector/reposcomlcs.pkl` — Repos 社区语义向量
- `src/Vector/graph_features.csv` — 社区图结构特征
- `src/Vector/normdict.json` — TPL 社区 → 归一化哈希
- `src/Vector/reposnormdict.json` — Repos 社区 → 归一化哈希
- `src/Vector/fasecomsetinfo.csv` — 需过滤的退化社区列表

---

## 完整执行顺序

### 第一步：构建最终特征向量

将语义向量和图结构特征合并，对结构特征做 Z-score 归一化，保存为 `.npz` 格式供 GPU 计算使用。

```bash
python src/SCA/prepare_vectors.py
```

**内部执行流程：**
1. 读取 `fasecomsetinfo.csv`，过滤频率 ≥ 0.5 的退化社区
2. 读取 `graph_features.csv`，加载各社区的 13 项图结构指标
3. 读取 `normdict.json` / `reposnormdict.json`，获取社区到结构哈希的映射
4. 读取 `tplcomlcs.pkl` / `reposcomlcs.pkl`，获取社区语义向量
5. 以 TPL 分布为基准对结构特征做 Z-score 归一化
6. 构建并保存 TPL 向量：`A1`（token 列表展开）、`A2`（结构特征矩阵）、`A_indices`（分段索引）、`headA`（社区名）
7. 构建并保存 Repos 向量：同上，字段前缀为 B

**输出：**
- `src/SCA/tpl_vectors.npz` — 字段：`A1, A2, A_indices, headA`
- `src/SCA/repos_vectors.npz` — 字段：`B1, B2, B_indices, headB`

---

### 第二步：GPU 相似度计算

使用 CUDA 核函数并行计算所有 TPL 社区与 Repos 社区之间的相似度，筛选高相似对。

```bash
python src/SCA/run_sca.py
```

**相似度计算逻辑（CUDA kernel）：**
1. 对每对社区 (A_i, B_j)，先计算结构特征的**余弦相似度**
2. 若余弦相似度 ≥ 0.5，再计算语义向量的**Jaccard 相似度**（token idx 集合交并比）
3. 最终得分 = (cosine + jaccard) / 2
4. 筛选条件：jaccard > 0.7 且最终得分 ≥ 0.9

**输出：**
- `src/SCA/results.npz` — 字段：`names`（匹配对名称，shape `[2, N]`）、`cosjaccard`（得分）

**硬件要求：** 需要 CUDA GPU，依赖 `numba.cuda`

---

### 第三步：评估 F1 指标

将检测结果与 ground truth 对比，计算不同阈值下的 Precision、Recall、F1。

```bash
python src/SCA/F1.py
```

- 读取 `src/SCA/results.npz` 中的匹配结果
- 读取 ground truth CSV（`GT.CSV`、`GTdlc.csv`）中的真实 TPL 使用关系
- 在 jaccard 阈值 0.60～1.00（步长 0.01）下分别统计 TP/FP/FN
- 输出：`result/infosca.csv`，列：`jaccard, F1_score, Precision, Recall, result, reldp, TP`

> 注意：`F1.py` 中的路径目前为绝对路径，使用前需按实际环境修改 ground truth 文件路径和结果输出路径。

---

## 各脚本说明

| 脚本 | 用途 | 依赖 | 输出 |
|------|------|------|------|
| `prepare_vectors.py` | 构建最终特征向量，Z-score 归一化 | `tplcomlcs.pkl`, `reposcomlcs.pkl`, `graph_features.csv`, `normdict.json` | `tpl_vectors.npz`, `repos_vectors.npz` |
| `run_sca.py` | GPU 并行余弦+Jaccard 相似度计算 | `tpl_vectors.npz`, `repos_vectors.npz` | `results.npz` |
| `F1.py` | 评估 Precision / Recall / F1 | `results.npz`, ground truth CSV | `result/infosca.csv` |
| `newjcos.py` | 相似度计算辅助工具 | — | — |

---

## 向量格式说明

`tpl_vectors.npz` / `repos_vectors.npz` 中包含：

| 字段 | 类型 | 含义 |
|------|------|------|
| `A1` / `B1` | `int32` 数组 | 所有社区 token idx 的连续展开 |
| `A2` / `B2` | `float16` 矩阵 | 各社区图结构特征（Z-score 归一化后），shape `[N, 13]` |
| `A_indices` / `B_indices` | `int32` 数组 | 每个社区在 A1/B1 中的分段起止索引，长度 N+1 |
| `headA` / `headB` | 字符串数组 | 各社区名称，如 `abseil-cpp:20211102.0:3` |

---

## 完整执行示例

```bash
# 第一步：构建向量
python src/SCA/prepare_vectors.py

# 第二步：GPU 相似度计算
python src/SCA/run_sca.py

# 第三步：评估 F1（修改脚本内路径后运行）
python src/SCA/F1.py
```
