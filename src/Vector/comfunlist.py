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

# 获得每个com自身的funlist
loucp = {}
with open(os.path.join(_vector, 'cpmap.json'), 'r') as file:
    loucp = json.load(file)
with open(os.path.join(_vector, 'hashglist.json'), 'r') as file:
    funset = json.load(file)
# prermmaD2.json: function hash -> TPL belonging info (migrated from old server)
with open(os.path.join(_vector, 'funinfo.json'), 'r') as file:
    belong = json.load(file)
print(len(belong))
def process_chunk1(chunk):
    key=chunk
    comlist=loucp[key]
    comname={}
    for a in comlist:
        tpl,tag,com=a.split(":")
        if tpl not in comname:
            comname[tpl]=a
    comfunbelong={}
    funlist=funset[key]
    flist=[]
    for hashnum in funlist:
        if hashnum not in belong:continue
        belongtpl=belong[hashnum][1]
        if belongtpl in comname:
            tpltagcom=comname[belongtpl]
            if tpltagcom in comfunbelong:
                comfunbelong[tpltagcom].append(hashnum)
            else:
                comfunbelong[tpltagcom]=[hashnum]

    return comfunbelong

if __name__ == '__main__':
    fasecom = {}
    num_threads = 50
    q = queue.Queue()
    allkey = list(loucp.keys())
    alllen = 0
    for i in allkey:
        q.put(i)
        alllen += 1
        # if alllen == 1000: break
    total_tasks = q.qsize()
    print(f"Total tasks: {total_tasks}")
    with tqdm(total=total_tasks) as pbar:
        with ProcessPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(process_chunk1, q.get()) for _ in range(total_tasks)]
            for future in as_completed(futures):
                try:
                    result = future.result()
                    if result:
                        fasecom.update(result)
                except Exception as e:
                    print(f"Error getting result: {e}")
                pbar.update(1)
    print(len(fasecom))
    with open(os.path.join(_vector, "belongfunlist.json"), 'w') as f:
        json.dump(fasecom, f, indent=4)

                

