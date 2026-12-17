import os
import threading
import subprocess
import queue
import time
import json
import argparse
from concurrent.futures import ThreadPoolExecutor

# Resolve project root as the directory two levels above this script (project_root/src/pre/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
_graph_script = os.path.join(_script_dir, "graph.py")

parser = argparse.ArgumentParser()
parser.add_argument('--mode', choices=['tpl', 'repos'], default='tpl', help='Processing mode: tpl or repos')
parser.add_argument('--project', default=None, help='Process a specific project only')
args = parser.parse_args()

def process_chunk_tpl(chunk):
    for item in chunk:
        tpl, tag = item
        print(tpl, tag)
        result = subprocess.run(["python3", _graph_script, "--project=" + tpl, "--version=" + tag])
        if result.returncode != 0:
            print(f"Error: {tpl}:{tag}")

def process_chunk_repos(chunk):
    for item in chunk:
        tpl = item
        print(tpl)
        result = subprocess.run(["python3", _graph_script, "--project=" + tpl, "--version="])
        if result.returncode != 0:
            print(f"Error: {tpl}")

def tpls():
    processed = set()
    toprocess = set()
    processed_graph = os.path.join(_src, "graph", "tpls")
    toprocess_graph = os.path.join(_src, "doxygen", "hxml")

    for tpl in os.listdir(processed_graph):
        if args.project and tpl != args.project:
            continue
        tagpath = os.path.join(processed_graph, tpl)
        for tag in os.listdir(tagpath):
            processed.add((tpl, tag))

    for tpl in os.listdir(toprocess_graph):
        if args.project and tpl != args.project:
            continue
        tagpath = os.path.join(toprocess_graph, tpl)
        for tag in os.listdir(tagpath):
            if (tpl, tag) not in processed:
                toprocess.add((tpl, tag))

    print(f"To process: {len(toprocess)}, Already processed: {len(processed)}")

    num_threads = 12
    q = queue.Queue()
    for item in toprocess:
        q.put(item)

    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        while not q.empty():
            item = q.get()
            executor.submit(process_chunk_tpl, [item])

def repos():
    processed = set()
    toprocess = set()
    processed_graph = os.path.join(_src, "graph", "repos")
    toprocess_graph = os.path.join(_src, "doxygen", "hreposxml")

    for tpl in os.listdir(processed_graph):
        if args.project and tpl != args.project:
            continue
        processed.add(tpl)

    for tpl in os.listdir(toprocess_graph):
        if args.project and tpl != args.project:
            continue
        if tpl not in processed:
            toprocess.add(tpl)

    print(f"To process: {len(toprocess)}, Already processed: {len(processed)}")

    num_threads = 12
    q = queue.Queue()
    for item in toprocess:
        q.put(item)

    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        while not q.empty():
            item = q.get()
            executor.submit(process_chunk_repos, [item])

if __name__ == '__main__':
    if args.mode == 'tpl':
        tpls()
    else:
        repos()
