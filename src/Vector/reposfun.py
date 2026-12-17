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
import time

# Resolve project root as the directory two levels above this script (project_root/src/Vector/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
_vector = os.path.join(_src, "Vector")

def calculate_digraph_metrics(graph):
    metrics = {}
    metrics['nodes'] = graph.number_of_nodes()
    metrics['egdes'] = graph.number_of_edges()
    metrics['density'] = nx.density(graph)
    metrics['reciprocity'] = nx.reciprocity(graph)
    undirected_graph = graph.to_undirected()
    metrics['algebraic_connectivity'] = nx.algebraic_connectivity(undirected_graph, normalized=False)
    metrics['bridge_number'] = len(list(nx.bridges(undirected_graph)))
    metrics['transitivity'] = nx.transitivity(graph)
    average_degree = sum(dict(undirected_graph.degree()).values()) / len(undirected_graph)
    metrics['degree_avg']=average_degree
    eccentricity_values = []
    for component in nx.strongly_connected_components(graph):
        subgraph = graph.subgraph(component)
        eccentricity = nx.eccentricity(subgraph)
        eccentricity_values.extend(eccentricity.values())
    metrics['eccentricity_avg'] = sum(eccentricity_values) / len(eccentricity_values)
def calculate_hash(graph):
    sorted_nodes = sorted(graph.nodes())
    sorted_edges = sorted(graph.edges())
    graph_string = str(sorted_nodes) + str(sorted_edges)
    return hashlib.md5(graph_string.encode()).hexdigest()
def process_chunk(chunk):
    repo=chunk
    file_path=os.path.join(_src, "graph", "final_repos", repo, f"{repo}.graphml")
    G = nx.read_graphml(file_path)
    with open(os.path.join(_src, "funcom", "repospkl", f"{repo}.pkl"), 'rb') as f:
        communities = pickle.load(f)
    normdict={}
    cpdict={}
    hashglist={}
    normz={}
    for conut, community in communities.items():
        comidx=conut-1
        rkey=repo+":"+str(comidx)
        subgraph = nx.subgraph(G, community)
        node_mapping = {node: node.split(':')[-1] for node in subgraph.nodes()}
        replaced_subgraph1 = nx.relabel_nodes(subgraph, node_mapping)
        hashglist[rkey]=list(replaced_subgraph1.nodes())
        node_mapping = {node: idx + 1 for idx, node in enumerate(subgraph.nodes())}
        replaced_subgraph = nx.relabel_nodes(subgraph, node_mapping)
        hash_value_2 = calculate_hash(replaced_subgraph)
        normz[hash_value_2]=replaced_subgraph
        normdict[rkey]=hash_value_2

    return normdict,hashglist,normz
if __name__=='__main__':
    cpdict={}
    num_threads=50
    q = queue.Queue()
    num_threads=50
    normdict={}
    allkey=set()
    hashglist={}
    zScore={}
    for tpl in os.listdir(os.path.join(_src, "funcom", "repospkl")):
            tag=tpl.replace(".pkl","")
            allkey.add(tag)
    for i in allkey:
        q.put(i)  
    total_tasks = q.qsize()
    print(f"Total tasks: {total_tasks}")
    alllen=0
    T1=time.time()
    with tqdm(total=total_tasks) as pbar:
        with ProcessPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(process_chunk, q.get()) for _ in range(total_tasks)]
            for future in as_completed(futures):
                try:
                    pnormdict,phashglist,pzScore = future.result()
                    if pnormdict:
                        normdict.update(pnormdict)
                        hashglist.update(phashglist)
                        zScore.update(pzScore)
                except Exception as e:
                    print(f"Error getting result: {e}")
                pbar.update(1)
    T2=time.time()
    print(T2-T1)
    # print(len(cpdict),len(normdict))

    # print(len(hashglist),len(zScore))
    with open(os.path.join(_vector, "reposnormdict.json"), 'w') as f:
        json.dump(normdict, f, indent=4)
    with open(os.path.join(_vector, "reposhashglist.json"), 'w') as f:
        json.dump(hashglist, f, indent=4)
    with open(os.path.join(_vector, "reposcommutites.pkl"), 'wb') as f:
        pickle.dump(zScore, f)
