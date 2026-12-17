"""
Step 2: Run SCA similarity comparison using prebuilt vectors.

Loads:
  - src/SCA/tpl_vectors.npz    — A1, A2, A_indices, headA
  - src/SCA/repos_vectors.npz  — B1, B2, B_indices, headB

Outputs:
  - src/SCA/results.npz  — names (tpl/repo community pairs), cosjaccard scores
"""
from numba import cuda
import numpy as np
import math
import os
import sys
import time

# Resolve project root as the directory two levels above this script (project_root/src/SCA/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
_sca = _script_dir


@cuda.jit
def compute_similarity_kernel(A1, A_indices, A2, B1, B_indices, B2, result_coords, result_values, count):
    row, col = cuda.grid(2)
    if row >= A2.shape[0] or col >= B2.shape[0]:
        return

    dot_product = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for n in range(A2.shape[1]):
        dot_product += A2[row, n] * B2[col, n]
        norm_a += A2[row, n] ** 2
        norm_b += B2[col, n] ** 2

    if norm_a > 0 and norm_b > 0:
        cosine_similarity = dot_product / (math.sqrt(norm_a) * math.sqrt(norm_b))
    else:
        cosine_similarity = 0.0

    if cosine_similarity >= 0.5:
        a_start = A_indices[row]
        a_end = A_indices[row + 1]
        b_start = B_indices[col]
        b_end = B_indices[col + 1]

        i = a_start
        j = b_start
        intersection = 0
        while i < a_end and j < b_end:
            if A1[i] == B1[j]:
                intersection += 1
                i += 1
                j += 1
            elif A1[i] < B1[j]:
                i += 1
            else:
                j += 1

        union = (a_end - a_start) + (b_end - b_start)
        jaccard_similarity = 2 * intersection / union if union > 0 else 0.0
        final = (cosine_similarity + jaccard_similarity) / 2

        if final >= 0.88:
            idx = cuda.atomic.add(count, 0, 1)
            if idx < result_coords.shape[0]:
                result_coords[idx, 0] = row
                result_coords[idx, 1] = col
                result_values[idx] = final


def run_gpu(A1, A_indices, A2, B1, B_indices, B2):
    maxpars = 200000000
    A1_g = cuda.to_device(A1)
    B1_g = cuda.to_device(B1)
    A2_g = cuda.to_device(A2)
    B2_g = cuda.to_device(B2)
    A_indices_g = cuda.to_device(A_indices)
    B_indices_g = cuda.to_device(B_indices)

    result_coords = np.zeros((maxpars, 2), dtype=np.uint32)
    result_values = np.zeros((maxpars, 1), dtype=np.float32)
    count = np.zeros(1, dtype=np.int32)

    result_coords_g = cuda.to_device(result_coords)
    result_values_g = cuda.to_device(result_values)
    count_g = cuda.to_device(count)

    threadsperblock = (32, 32)
    blockspergrid_x = math.ceil(A2.shape[0] / threadsperblock[0])
    blockspergrid_y = math.ceil(B2.shape[0] / threadsperblock[1])

    compute_similarity_kernel[(blockspergrid_x, blockspergrid_y), threadsperblock](
        A1_g, A_indices_g, A2_g, B1_g, B_indices_g, B2_g,
        result_coords_g, result_values_g, count_g)

    count_host = count_g.copy_to_host()
    result_coords_host = result_coords_g.copy_to_host()[:count_host[0]]
    result_values_host = result_values_g.copy_to_host()[:count_host[0]]
    print(f"Similar pairs found: {count_host[0]}")
    return result_coords_host, result_values_host


if __name__ == "__main__":
    # Load TPL vectors
    tpl = np.load(os.path.join(_sca, 'tpl_vectors.npz'), allow_pickle=True)
    A1 = tpl['A1']
    A2 = tpl['A2']
    A_indices = tpl['A_indices']
    headA = tpl['headA']

    # Load Repos vectors
    repos = np.load(os.path.join(_sca, 'repos_vectors.npz'), allow_pickle=True)
    B1 = repos['B1']
    B2 = repos['B2']
    B_indices = repos['B_indices']
    headB = repos['headB']

    print(f"TPL: {len(headA)} communities, A2: {A2.shape}")
    print(f"Repos: {len(headB)} communities, B2: {B2.shape}")
    print(f"Memory — A2: {sys.getsizeof(A2)/(1024*1024):.1f}MB, B2: {sys.getsizeof(B2)/(1024*1024):.1f}MB")

    t0 = time.time()
    index, cos = run_gpu(A1, A_indices, A2, B1, B_indices, B2)
    print(f"GPU done in {time.time() - t0:.2f}s")

    result1 = headA[index[:, 0]]
    result2 = headB[index[:, 1]]
    results = np.array([result1, result2])

    out_path = os.path.join(_sca, 'results.npz')
    np.savez(out_path, names=results, cosjaccard=cos)
    print(f"Saved {len(index)} results to {out_path}")
