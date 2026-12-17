import os
import pickle
import queue
from concurrent.futures import ProcessPoolExecutor, as_completed
from tqdm import tqdm
from collections import Counter
import csv
import numpy as np
import json
import networkx as nx

# Resolve project root as the directory two levels above this script (project_root/src/Vector/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
_vector = os.path.join(_src, "Vector")

with open(os.path.join(_vector, "funidx.pkl"), 'rb') as file:
    funtokens = pickle.load(file)
with open(os.path.join(_vector, "belongfunlist.json"), 'r') as file:
    funset = json.load(file)


def process_chunk(chunk):
    key=chunk
    tokenlist=funset[key]
    tokenlist=set(tokenlist)
    jlist=set()
    for word in tokenlist:
        # if word in set1:continue
        if word not in funtokens:continue
        jlist.update(set(funtokens[word]))
    jlist=list(jlist)
    jlist.sort()
    return {key:jlist}

if __name__=='__main__':
    fasecom={}
    num_threads=50
    allkey=list(funset.keys())
    q = queue.Queue()
    for i in allkey:
        q.put(i)  
    total_tasks = q.qsize()
    print(f"Total tasks: {total_tasks}")
    alllen=0
    with tqdm(total=total_tasks) as pbar:
        with ProcessPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(process_chunk, q.get()) for _ in range(total_tasks)]
            for future in as_completed(futures):
                try:
                    result = future.result()
                    fasecom.update(result)

                except Exception as e:
                    print(f"Error getting result: {e}")
                pbar.update(1)
    print(len(fasecom))
    # with open(os.path.join(_vector, 'tplcomlcs.json'), 'wb') as f:
    #     json.dump(fasecom, f, indent=4)
    for a,b in fasecom.items():
        print(a,b)
    with open(os.path.join(_vector, 'tplcomlcs.pkl'), 'wb') as f:
        pickle.dump(fasecom, f)

                

