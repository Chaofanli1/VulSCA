"""
Step 1: Build and save TPL/Repos feature vectors for SCA comparison.

Loads:
  - src/Vector/fasecomsetinfo.csv   — communities to remove
  - src/Vector/graph_features.csv  — graph structure features
  - src/Vector/normdict.json        — TPL community -> norm hash
  - src/Vector/reposnormdict.json   — Repos community -> norm hash
  - src/Vector/tplcomlcs.pkl        — TPL community token lists
  - src/Vector/reposcomlcs.pkl      — Repos community token lists

Outputs:
  - src/SCA/tpl_vectors.npz    — A1, A2, A_indices, headA
  - src/SCA/repos_vectors.npz  — B1, B2, B_indices, headB
"""
import numpy as np
import csv
import json
import os
import pickle
import time
import pandas as pd

# Resolve project root as the directory two levels above this script (project_root/src/SCA/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
_vector = os.path.join(_src, "Vector")
_sca = _script_dir


def calculate_zscore(tplZ, reposZ):
    df = pd.DataFrame(tplZ)
    mstd = {}
    for i, col in enumerate(df.columns[1:], start=1):
        mstd[i] = [df[col].mean(), df[col].std()]
    for i, col in enumerate(df.columns[1:], start=1):
        df[col] = (df[col] - mstd[i][0]) / mstd[i][1]
    df1 = pd.DataFrame(reposZ)
    for i, col in enumerate(df1.columns[1:], start=1):
        df1[col] = (df1[col] - mstd[i][0]) / mstd[i][1]
    tdict = {row[0]: list(row[1:]) for row in df.values.tolist()}
    rdict = {row[0]: list(row[1:]) for row in df1.values.tolist()}
    return tdict, rdict


if __name__ == "__main__":
    start_time = time.time()
    rm = set()
    allemmap = dict()

    # Step 1: load removed communities
    with open(os.path.join(_vector, 'fasecomsetinfo.csv'), 'r', newline='') as csvfile:
        csvreader = csv.reader(csvfile)
        next(csvreader)
        for row in csvreader:
            if float(row[4]) >= 0.5:
                rm.add(row[0])

    # Step 2: load graph structure features
    with open(os.path.join(_vector, 'graph_features.csv'), 'r', newline='') as csvfile:
        csvreader = csv.reader(csvfile)
        for row in csvreader:
            try:
                allemmap[row[0]] = [float(v) for v in row[1:]]
            except:
                print(f"Skip: {row[0]}")

    # Step 3: load community -> norm hash mappings
    with open(os.path.join(_vector, 'normdict.json'), 'r') as f:
        tplgmap = json.load(f)
    with open(os.path.join(_vector, 'reposnormdict.json'), 'r') as f:
        reposgmap = json.load(f)

    # Step 4: load community token lists
    with open(os.path.join(_vector, 'tplcomlcs.pkl'), 'rb') as f:
        json1 = pickle.load(f)
    with open(os.path.join(_vector, 'reposcomlcs.pkl'), 'rb') as f:
        json2 = pickle.load(f)

    # Step 5: filter degenerate communities, build Z-score input lists
    faseg = {"b0eb5511b34cfe5f860d7c6aa2339d8c", "0aabe760178cda48ab9851e0ea3e49a9"}

    tplZ = []
    for key, value_list in json1.items():
        if key in rm:
            continue
        hashkey = tplgmap[key]
        if hashkey in faseg:
            rm.add(key)
            continue
        Zlist = list(allemmap[hashkey])
        Zlist.insert(0, key)
        tplZ.append(Zlist)

    reposZ = []
    for key, value_list in json2.items():
        if key in rm:
            continue
        hashkey = reposgmap[key]
        if hashkey in faseg:
            rm.add(key)
            continue
        Zlist = list(allemmap[hashkey])
        Zlist.insert(0, key)
        reposZ.append(Zlist)

    # Step 6: compute Z-scores using TPL distribution as baseline
    print("Computing Z-scores...")
    t0 = time.time()
    tplZdict, reposdict = calculate_zscore(tplZ, reposZ)
    print(f"Z-score done in {time.time() - t0:.2f}s")

    # Step 7: build and save TPL vectors
    headA, A1, A2, A_indices = [], [], [], [0]
    for key, value_list in json1.items():
        if key in rm:
            continue
        A1.extend(value_list)
        A_indices.append(len(value_list) + A_indices[-1])
        A2.append(tplZdict[key])
        headA.append(key)

    np.savez(os.path.join(_sca, 'tpl_vectors.npz'),
             A1=np.array(A1, dtype=np.int32),
             A2=np.array(A2, dtype=np.float16),
             A_indices=np.array(A_indices, dtype=np.int32),
             headA=np.array(headA))
    print(f"TPL: {len(headA)} communities -> tpl_vectors.npz")

    # Step 8: build and save Repos vectors
    headB, B1, B2, B_indices = [], [], [], [0]
    for key, value_list in json2.items():
        if key in rm:
            continue
        B1.extend(value_list)
        B_indices.append(len(value_list) + B_indices[-1])
        B2.append(reposdict[key])
        headB.append(key)

    np.savez(os.path.join(_sca, 'repos_vectors.npz'),
             B1=np.array(B1, dtype=np.int32),
             B2=np.array(B2, dtype=np.float16),
             B_indices=np.array(B_indices, dtype=np.int32),
             headB=np.array(headB))
    print(f"Repos: {len(headB)} communities -> repos_vectors.npz")

    print(f"Total time: {time.time() - start_time:.2f}s")
