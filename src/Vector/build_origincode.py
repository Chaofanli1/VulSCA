"""
Build origincode.pkl and funidx.pkl for TPL (third-party libraries).

Steps:
  1. Traverse all rawfun/{tpl}/{version}.json, collect hash -> funccode
  2. Tokenize all functions -> funtokens.pkl
  3. Build word_to_idx from all tokens -> alloriginword.json
  4. Convert token lists to idx lists -> funidx.pkl
"""
import os
import json
import pickle
import queue
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from tqdm import tqdm

_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
_vector = os.path.join(_src, "Vector")

sys.path.insert(0, _vector)
from get_tokens import create_tokens

rawfun_dir = os.path.join(_src, "pre", "rawfun")
origincode_path = os.path.join(_vector, "origincode.pkl")
funtokens_path = os.path.join(_vector, "funtokens.pkl")
word_to_idx_path = os.path.join(_vector, "alloriginword.json")
funidx_path = os.path.join(_vector, "funidx.pkl")


def build_origincode():
    """Step 1: collect all unique hash->funccode from all tpl rawfun."""
    origincode = {}
    duplicate = 0
    total = 0
    for tpl in os.listdir(rawfun_dir):
        tpl_path = os.path.join(rawfun_dir, tpl)
        if not os.path.isdir(tpl_path):
            continue
        for version_file in os.listdir(tpl_path):
            if not version_file.endswith(".json"):
                continue
            filepath = os.path.join(tpl_path, version_file)
            try:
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
            except Exception as e:
                print(f"Error reading {filepath}: {e}")
    print(f"Total: {total}, Unique: {len(origincode)}, Duplicates skipped: {duplicate}")
    with open(origincode_path, 'wb') as f:
        pickle.dump(origincode, f)
    print(f"Saved origincode to {origincode_path}")
    return origincode


def _tokenize(item):
    key, code = item
    tokens = list(set(create_tokens(code)))
    return {key: tokens}


def build_funtokens(origincode):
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
    with open(funtokens_path, 'wb') as f:
        pickle.dump(funtokens, f)
    print(f"Saved funtokens to {funtokens_path}")
    return funtokens


def build_word_to_idx(funtokens):
    """Step 3: build vocab from all tokens."""
    vocab = set()
    for tokens in funtokens.values():
        vocab.update(tokens)
    vocab = sorted(vocab)
    word_to_idx = {word: idx for idx, word in enumerate(vocab)}
    with open(word_to_idx_path, 'w', encoding='utf-8') as f:
        json.dump(word_to_idx, f, indent=4)
    print(f"Vocab size: {len(word_to_idx)}, saved to {word_to_idx_path}")
    return word_to_idx


def build_funidx(funtokens, word_to_idx):
    """Step 4: convert token lists to idx lists."""
    oov_counter = len(word_to_idx)
    oov_map = {}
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
    with open(funidx_path, 'wb') as f:
        pickle.dump(funidx, f)
    print(f"funidx size: {len(funidx)}, OOV tokens: {len(oov_map)}, saved to {funidx_path}")


if __name__ == '__main__':
    origincode = build_origincode()
    funtokens = build_funtokens(origincode)
    word_to_idx = build_word_to_idx(funtokens)
    build_funidx(funtokens, word_to_idx)
