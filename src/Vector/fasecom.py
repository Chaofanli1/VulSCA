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

loucp = {}
with open(os.path.join(_vector, 'cpdict.json'), 'r') as file:
    loucp = json.load(file)
print(len(loucp))

with open(os.path.join(_vector, 'belongfunlist.json'), 'r') as file:
    partdata = json.load(file)

with open(os.path.join(_vector, 'hashglist.json'), 'r') as file:
    alldata = json.load(file)
com={}
for a in partdata.keys():
    hashkey=loucp[a]
    flist=alldata[hashkey]
    com[a]=flist
alldata=com
def process_chunk(chunk):
    key=chunk
    alllist=len(list(com[key]))
    partlist=len(list(partdata[key]))
    if alllist==0:return None
    if alllist!=partlist:
        sub=alllist-partlist
        allper=sub/alllist
        partper=sub/partlist
        result=[key,alllist,partlist,sub,allper,partper]

        return result
    return None


if __name__=='__main__':
    # fasecom=set()
    fasecom=[]
    num_threads=50
    allkey=list(partdata.keys())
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
                    # fasecom.update(result)
                    if result:
                        fasecom.append(result)

                except Exception as e:
                    print(f"Error getting result: {e}")
                pbar.update(1)
    print(len(fasecom))
    # proed=set()
    # for a in fasecom:
    #     proed.add(a[0])
    with open(os.path.join(_vector, "fasecomsetinfo.csv"), 'w', newline='') as f:

        writer = csv.writer(f)
        writer.writerow(["comname","alllen","removedlen","sub","allper","sub/rm"])
        for a in fasecom:
                    writer.writerow(a)


                

