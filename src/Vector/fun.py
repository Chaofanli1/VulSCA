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
import hashlib

# Resolve project root as the directory two levels above this script (project_root/src/Vector/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
_vector = os.path.join(_src, "Vector")


def calculate_hash(graph):
    sorted_nodes = sorted(graph.nodes())
    sorted_edges = sorted(graph.edges())

    graph_string = str(sorted_nodes) + str(sorted_edges)

    return hashlib.md5(graph_string.encode()).hexdigest()
def process_chunk(chunk):
    repo,tag=chunk
    try:
        file_path=os.path.join(_src, "graph", "final_tpls", repo, tag, f"{repo}:{tag}.graphml")
        G = nx.read_graphml(file_path)

        with open(os.path.join(_src, "funcom", "tplpkl", repo, f"{tag}.pkl"), 'rb') as f:
            communities = pickle.load(f)
        normdict={}
        cpdict={}
        hashglist={}
        normz={}
        
        # for comidx, community in enumerate(communities):
        for conut, community in communities.items():
            comidx=conut-1
            tvc=f"{repo}:{tag}:{comidx}"
            subgraph = nx.subgraph(G, community)
            node_mapping = {node: node.split(':')[-1] for node in subgraph.nodes()}
            replaced_subgraph1 = nx.relabel_nodes(subgraph, node_mapping)
            hash_value_1 = calculate_hash(replaced_subgraph1)
            cpdict[tvc]=hash_value_1
            hashglist[hash_value_1]=list(replaced_subgraph1.nodes())
            node_mapping = {node: idx + 1 for idx, node in enumerate(subgraph.nodes())}
            replaced_subgraph = nx.relabel_nodes(subgraph, node_mapping)
            hash_value_2 = calculate_hash(replaced_subgraph)
            normz[hash_value_2]=replaced_subgraph
            normdict[tvc]=hash_value_2
        return normdict,cpdict,hashglist,normz

    except Exception as e:
        print(e,repo,tag)
def main():
    cpdict={}
    num_threads=50
    q = queue.Queue()
    num_threads=50
    normdict={}
    allkey=set()
    hashglist={}
    zScore={}
    for tpl in os.listdir(os.path.join(_src, "funcom", "tplpkl")):
        for name in os.listdir(os.path.join(_src, "funcom", "tplpkl", tpl)):
            tag=name.replace(".pkl","")
            allkey.add((tpl,tag))
    for i in allkey:
        q.put(i)  
    total_tasks = q.qsize()
    print(f"Total tasks: {total_tasks}")
    alllen=0
    processed=set()
    with tqdm(total=total_tasks) as pbar:
        with ProcessPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(process_chunk, q.get()) for _ in range(total_tasks)]
            for future in as_completed(futures):
                try:
                    pnormdict,pcpdict,phashglist,pzScore = future.result()
                    if pnormdict:
                        normdict.update(pnormdict)
                        hashglist.update(phashglist)
                        cpdict.update(pcpdict)
                        zScore.update(pzScore)
                        # processed.update(set(zScore.keys()))
                except Exception as e:
                    print(f"Error getting result: {e}")
                pbar.update(1)




    with open(os.path.join(_vector, "cpdict.json"), 'w') as f:
        json.dump(cpdict, f, indent=4)
    with open(os.path.join(_vector, "normdict.json"), 'w') as f:
        json.dump(normdict, f, indent=4)
    with open(os.path.join(_vector, "hashglist.json"), 'w') as f:
        json.dump(hashglist, f, indent=4)
    with open(os.path.join(_vector, "commutites.pkl"), 'wb') as f:
        pickle.dump(zScore, f)
    with open(os.path.join(_vector, "cpdict.json"), "r") as fr:
        cpdict = json.load(fr)

    with open(os.path.join(_vector, "normdict.json"), "r") as fr:
        normdict = json.load(fr)

    cpset=set(cpdict.values())
    normset=set(normdict.values())

    cpmap={}
    for name,cphash in cpdict.items():
        if  cphash not in  cpmap:
            cpmap[cphash]=[name]
        else:
            cpmap[cphash].append(name)
    sorted_dict = {key: sorted(value) for key, value in cpmap.items()}

    with open(os.path.join(_vector, "cpmap.json"), 'w') as f:
        json.dump(sorted_dict, f, indent=4)
    cpmap={}
    for name,cphash in normdict.items():
        if  cphash not in  cpmap:
            cpmap[cphash]=[name]
        else:
            cpmap[cphash].append(name)
    sorted_dict = {key: sorted(value) for key, value in cpmap.items()}
    
    with open(os.path.join(_vector, "normmap.json"), 'w') as f:
        json.dump(sorted_dict, f, indent=4)

if __name__=='__main__':
    main()
