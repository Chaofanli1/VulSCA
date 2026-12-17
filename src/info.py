import networkx as nx
import time
import os
import queue
import json
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import pickle
import infomap

# Resolve project root as the directory one level above this script (project_root/src/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, ".."))
_src = os.path.join(_project_root, "src")

parser = argparse.ArgumentParser()
parser.add_argument('--mode', choices=['tpl', 'repos'], default='repos', help='Processing mode: tpl or repos')
parser.add_argument('--project', default=None, help='Process a specific project only')
args = parser.parse_args()
def infocom(graphml_file,output_folder,output_file):
    try:
        print(graphml_file)
        graph = nx.read_graphml(graphml_file)
        isolated_nodes = list(nx.isolates(graph))

        graph.remove_nodes_from(isolated_nodes)
        node_mapping = {node: i for i, node in enumerate(graph.nodes())}

        graph = nx.relabel_nodes(graph, node_mapping, copy=True)

        im = infomap.Infomap(two_level=True, seed=123,directed=False,flow_model="undirected",silent=True) # 使用关键字参数
        # Add nodes and links
        for node in graph.nodes():
            im.add_node(node)

        for source, target in graph.edges():
            im.add_link(source, target)

        # Run Infomap
        im.run()

        # print(f"Found {im.num_top_modules} modules with codelength: {im.codelength}")

        communities = {}
        for node in im.nodes:
            module_id = node.module_id
            if module_id not in communities:
                communities[module_id] = []

            # 反向查找原始节点名称
            original_node_name = list(node_mapping.keys())[list(node_mapping.values()).index(node.node_id)]
            communities[module_id].append(original_node_name) # 添加原始节点名称
        os.makedirs(output_folder, exist_ok=True)
        with open(output_file, 'wb') as f:
            pickle.dump(communities, f)
    except FileNotFoundError:
        print(f"Error: File '{graphml_file}' not found.")
    except Exception as e:
        print(f"An error occurred: {e},{graphml_file}")



def process_chunk1(chunk):
    for item in chunk:
        tpl=item
        file_path=os.path.join(_src, "graph", "final_repos", tpl, f"{tpl}.graphml")
        output_folder=os.path.join(_src, "funcom", "repospkl", tpl)
        output_file=os.path.join(_src, "funcom", "repospkl", f"{tpl}.pkl")
        try:
            infocom(file_path,output_folder,output_file)
            return None
        except Exception as e:
            return e

def process_chunk(chunk):
    for item in chunk:
        tpl,tag=item
        file_path=os.path.join(_src, "graph", "final_tpls", tpl, tag, f"{tpl}:{tag}.graphml")
        output_folder=os.path.join(_src, "funcom", "tplpkl", tpl)
        output_file=os.path.join(_src, "funcom", "tplpkl", tpl, f"{tag}.pkl")
        try:
            infocom(file_path,output_folder,output_file)
            return None
        except Exception as e:
            return e
def tpls():
    processed=set()
    processed_graph=os.path.join(_src, "funcom", "tplpkl")
    toprocess_graph=os.path.join(_src, "graph", "final_tpls")

    if os.path.exists(processed_graph):
        for tpl in os.listdir(processed_graph):
            for name in os.listdir(os.path.join(processed_graph, tpl)):
                tag=name.replace(".pkl","")
                processed.add((tpl,tag))

    toprocess=[]
    for tpl in os.listdir(toprocess_graph):
        if args.project and tpl != args.project:
            continue
        for tag in os.listdir(os.path.join(toprocess_graph, tpl)):
            if (tpl,tag) in processed:continue
            toprocess.append((tpl,tag))

    print(len(toprocess))

    num_threads = 30
    q = queue.Queue()
    for item in toprocess:
        q.put(item)

    with tqdm(total=q.qsize(), desc="Processing chunks") as pbar:
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = []
            while not q.empty():
                item = q.get()
                future = executor.submit(process_chunk, [item])
                futures.append(future)
            for future in futures:
                future.result()
                pbar.update(1)

def repos():
    processed=set()
    processed_graph=os.path.join(_src, "funcom", "repospkl")
    toprocess_graph=os.path.join(_src, "graph", "final_repos")

    if os.path.exists(processed_graph):
        for tpl in os.listdir(processed_graph):
            tag=tpl.replace(".pkl","")
            processed.add(tag)

    toprocess=[]
    for tpl in os.listdir(toprocess_graph):
        if args.project and tpl != args.project:
            continue
        if tpl in processed:continue
        toprocess.append(tpl)

    print(len(toprocess),len(processed))
    num_threads = 40
    q = queue.Queue()
    for item in toprocess:
        q.put(item)

    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        while not q.empty():
            item = q.get()
            executor.submit(process_chunk1, [item])
    
if __name__ == "__main__":
    T1=time.time()
    if args.mode == 'tpl':
        tpls()
    else:
        repos()
    T2=time.time()
    print(T2-T1)
