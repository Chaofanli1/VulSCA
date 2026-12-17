"""
Build origincode and funidx for a specific repos project.

Steps:
  1. Read reposrawfun/{project}.json, collect hash -> funccode
  2. Tokenize all functions -> repos_{project}_funtokens.pkl
  3. Convert token lists to idx using alloriginword.json,
     OOV tokens get idx = len(word_to_idx) + N (incrementally assigned)
  4. Save idx result -> repos_{project}_funidx.pkl

Usage:
    python src/Vector/build_reposcode.py --project bimg
"""
import os
import json
import pickle
import queue
import sys
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from tqdm import tqdm

_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
_vector = os.path.join(_src, "Vector")

sys.path.insert(0, _vector)
from get_tokens import create_tokens

reposrawfun_dir = os.path.join(_src, "pre", "reposrawfun")
word_to_idx_path = os.path.join(_vector, "alloriginword.json")

parser = argparse.ArgumentParser()
parser.add_argument('--project', required=True, help='Target repo project name')
args = parser.parse_args()


def build_repos_origincode(project):
    """Step 1: collect hash -> funccode from reposrawfun/{project}.json"""
    filepath = os.path.join(reposrawfun_dir, f"{project}.json")
    if not os.path.exists(filepath):
        print(f"Error: {filepath} not found.")
        sys.exit(1)

    origincode = {}
    duplicate = 0
    total = 0
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    for value in data.values():
        total += 1
        func_code = value[2]
        func_hash = value[3]
        if func_hash not in origincode:
            origincode[func_hash] = func_code
        else:
            duplicate += 1

    print(f"Total: {total}, Unique: {len(origincode)}, Duplicates skipped: {duplicate}")
    return origincode


def _tokenize(item):
    key, code = item
    tokens = list(set(create_tokens(code)))
    return {key: tokens}


def build_repos_funtokens(origincode, project):
    """Step 2: tokenize all functions."""
    num_threads = 50
    q = queue.Queue()
    for key, code in origincode.items():
        q.put((key, code))
    total_tasks = q.qsize()
    print(f"Tokenizing {total_tasks} functions...")

    funtokens = {}
    with tqdm(total=total_tasks) as pbar:
        with ProcessPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(_tokenize, q.get()) for _ in range(total_tasks)]
            for future in as_completed(futures):
                try:
                    result = future.result()
                    if result:
                        funtokens.update(result)
                except Exception as e:
                    print(f"Error: {e}")
                pbar.update(1)

    out_path = os.path.join(_vector, f"repos_{project}_funtokens.pkl")
    with open(out_path, 'wb') as f:
        pickle.dump(funtokens, f)
    print(f"Saved funtokens to {out_path}")
    return funtokens


def build_repos_funidx(funtokens, project):
    """Step 3: convert token lists to idx using alloriginword.json.
    OOV tokens are assigned incrementally starting from len(word_to_idx)+1.
    """
    if not os.path.exists(word_to_idx_path):
        print(f"Error: {word_to_idx_path} not found. Run build_origincode.py first.")
        sys.exit(1)

    with open(word_to_idx_path, 'r', encoding='utf-8') as f:
        word_to_idx = json.load(f)

    base_idx = len(word_to_idx)
    oov_map = {}
    oov_counter = base_idx + 1
    funidx = {}

    for key, tokens in funtokens.items():
        indices = []
        for word in tokens:
            if word in word_to_idx:
                indices.append(word_to_idx[word])
            else:
                if word not in oov_map:
                    oov_map[word] = oov_counter
                    oov_counter += 1
                indices.append(oov_map[word])
        indices.sort()
        funidx[key] = indices

    out_path = os.path.join(_vector, f"repos_funidx.pkl")
    with open(out_path, 'wb') as f:
        pickle.dump(funidx, f)
    # with open("alltplfuns.json", 'w') as f:
    #     json.dump(funidx, f, indent=4)
    print(f"funidx size: {len(funidx)}, OOV tokens: {len(oov_map)}, saved to {out_path}")


if __name__ == '__main__':
    project = args.project
    origincode = build_repos_origincode(project)
    funtokens = build_repos_funtokens(origincode, project)
    build_repos_funidx(funtokens, project)
