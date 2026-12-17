import csv
import json
import networkx as nx
import os
import queue
from concurrent.futures import ProcessPoolExecutor, as_completed
from tqdm import tqdm
import pickle

# Resolve project root as the directory two levels above this script (project_root/src/Vector/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
_vector = os.path.join(_src, "Vector")

graph_features_path = os.path.join(_vector, "graph_features.csv")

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

    metrics["strongly_connected_components_number"] = nx.number_strongly_connected_components(graph)
    metrics["weakly_connected_components_number"] = nx.number_weakly_connected_components(graph)

    undirected_graph = graph.to_undirected()

    if nx.is_connected(undirected_graph):
        metrics["radius"] = nx.radius(undirected_graph)
        metrics["diameter"] = nx.diameter(undirected_graph)
    else:
        metrics["radius"] = sum(nx.radius(undirected_graph.subgraph(c)) for c in nx.connected_components(undirected_graph))
        metrics["diameter"] = sum(nx.diameter(undirected_graph.subgraph(c)) for c in nx.connected_components(undirected_graph))
        metrics["eccentricity"] = {} 
        for component in nx.connected_components(undirected_graph):
            subgraph = undirected_graph.subgraph(component)

    return metrics
def process_chunk(chunk, communities):
    head=['nodes','egdes','degree_avg','density','eccentricity_avg','transitivity','bridge_number','algebraic_connectivity','reciprocity',"radius","diameter","strongly_connected_components_number","weakly_connected_components_number"]
    item=chunk
    try:
        graph = communities[item]
        metrics = calculate_digraph_metrics(graph)
        result=[item]
        for a in head:
            result.append(metrics[a])
        return result
    except Exception as e:
        print(e,item)
    return None

def run(communities):
    num_threads=40
    q = queue.Queue()
    pro=set()
    keyset=set(communities.keys())

    if os.path.exists(graph_features_path):
        with open(graph_features_path, 'r', newline='') as csvfile:
            csvreader = csv.reader(csvfile)
            for row in csvreader:
                pro.add(row[0])
    else:
        open(graph_features_path, 'w').close()

    for i in keyset:
        if i in pro: continue
        q.put(i)
    total_tasks = q.qsize()
    print(f"Communities: {len(communities)}, To process: {total_tasks}")

    with tqdm(total=total_tasks) as pbar:
        with ProcessPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(process_chunk, q.get(), communities) for _ in range(total_tasks)]
            for future in as_completed(futures):
                try:
                    result = future.result()
                    if result:
                        with open(graph_features_path, 'a', newline='') as f:
                            writer = csv.writer(f)
                            writer.writerow(result)
                except Exception as e:
                    print(f"Error getting result: {e}")
                pbar.update(1)

if __name__=='__main__':
    # Step 1: tpl
    print("=== Processing TPL communities ===")
    with open(os.path.join(_vector, "commutites.pkl"), 'rb') as f:
        tpl_communities = pickle.load(f)
    run(tpl_communities)

    # Step 2: repos (supplement missing hashes)
    print("=== Processing Repos communities ===")
    with open(os.path.join(_vector, "reposcommutites.pkl"), 'rb') as f:
        repos_communities = pickle.load(f)
    run(repos_communities)



                

