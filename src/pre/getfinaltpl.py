import networkx as nx
import os
import threading
import subprocess
import threading
import queue
import time
import json
import pickle

from concurrent.futures import ThreadPoolExecutor

# Resolve project root as the directory two levels above this script (project_root/src/pre/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")
def process_chunk(chunk):
    for item in chunk:
        tpl,version=item
        try:
            newgraph(tpl,version)
        except Exception as e:
            print(e)

def newgraph(tpl,version):
    try:
        graph = nx.read_graphml(os.path.join(_src, "graph", "tpls", tpl, version, f"{tpl}:{version}.graphml"))
    except Exception as e:
        print(e)
        return None
    with open(os.path.join(_src, "pre", "rawfun", tpl, f"{version}.json"), 'r') as f:
        json_data = json.load(f)
    # json_keys = set(json_data.keys())
    keydict=dict()
    linesdict=dict()
    nosigkeydict=dict()
    nosigkeytoremove=set()
    namedict=dict()
    namesigdict=dict()
    pathnamedict=dict()
    pathnamesigdict=dict()
    
    nametoremove=set()
    namesigtoremove=set()
    pathnametoremove=set()
    pathnamesigtoremove=set()
    blockdict=dict()
    for key,vaklku in json_data.items():
        newname=vaklku[0].replace(os.path.join(_src, "tpls", tpl)+"/","")+"::"+vaklku[3]
        linesnum=vaklku[0].replace(os.path.join(_src, "tpls", tpl)+"/","")+","+str(vaklku[1][0])
        linesdict[linesnum]=newname
        keydict[key]=newname
        blockdict[key.replace(" ","")]=newname
        if "::(" in key:
            parts1 = key.rsplit('::(', 1)
            fname = parts1[0].rsplit('::', 1)[-1]
            fsig="("+parts1[1].replace(" ","")
            if parts1[0] in nosigkeydict:
                nosigkeytoremove.add(parts1[0])
            else:
                nosigkeydict[parts1[0]]=newname
        else:
            fname=key.split("::")[-1]
            fsig=""

        if fsig!="":
            name=fname
            namesig=fname+"::"+fsig
            pathname=vaklku[0].replace(os.path.join(_src, "tpls", tpl)+"/","")+"::"+fname
            pathnamesig=vaklku[0].replace(os.path.join(_src, "tpls", tpl)+"/","")+"::"+fname+"::"+fsig
            # if key=="TEST_F::(EXPECT_PRED5Test, FunctionOnBuiltInTypeFailure)":
            #     print(pathfunsigname)
        else:
            name=fname
            namesig=name
            pathname=vaklku[0].replace(os.path.join(_src, "tpls", tpl)+"/","")+"::"+fname
            pathnamesig=pathname
##name 
        if name in namedict:
            nametoremove.add(name)
        else:
            namedict[name]=newname
##name sig 
        if namesig in namesigdict:##path fun 
            namesigtoremove.add(namesig)
        else:
            namesigdict[namesig]=newname
##path name 
        if pathname in pathnamedict:
            pathnametoremove.add(pathname)
        else:
            pathnamedict[pathname]=newname
##path name sig 
        if pathnamesig in pathnamesigdict:##path fun sig
            pathnamesigtoremove.add(pathnamesig)
        else:
            pathnamesigdict[pathnamesig]=newname
    # for remove in [nametoremove,namesigtoremove,pathnametoremove,pathfunsigtoremove]:
    for names in nametoremove:
        del namedict[names]
    for names in namesigtoremove:
        del namesigdict[names]
    for names in pathnametoremove:
        del pathnamedict[names]
    for names in pathnamesigtoremove:
        del pathnamesigdict[names]
    for names in nosigkeytoremove:
        del nosigkeydict[names]
    new_graph = nx.DiGraph()

    # 记录符合条件的节点id和对应的key
    node_id_to_key = {}

    # 记录没有被加入新图的节点
    excluded_nodes = set()
    a=b=0
    for node_id, node_data in graph.nodes(data=True):
        node_name = node_data.get('name')
        if node_name:
            linepart=node_data.get('location')
            if not linepart :
                linepart="-----1"
            if linepart in linesdict:
                node_id_to_key[node_id] = linesdict[linepart]
                # a=a+1
                continue
            namekey=node_name
            noblock=namekey.replace(" ","")
            if noblock in blockdict:
                node_id_to_key[node_id] = blockdict[noblock]
                continue
            namepath = node_data.get('location')
            if not namepath :
                namepath="-----1"
            if "::(" in noblock:
                namepart=noblock.rsplit('::(', 1)
                graphname=namepart[0].rsplit('::', 1)[-1]
                graphsig="("+namepart[1]
            else:
                graphname=noblock.rsplit('::', 1)[0]
                graphsig=""
            if graphname in namedict:
                node_id_to_key[node_id] = namedict[graphname]
                continue
            if graphsig !="":
                gnamesig=graphname+"::"+graphsig
                if gnamesig in namesigdict:
                    node_id_to_key[node_id] = namesigdict[gnamesig]
                    continue
                gpathnamesig=namepath+"::"+graphname+"::"+graphsig
                if gpathnamesig in pathnamesigdict:
                    node_id_to_key[node_id] = pathnamesigdict[gpathnamesig]
                    continue
            gpathname=namepath+"::"+graphname
            if gpathname in pathnamedict:
                node_id_to_key[node_id] = pathnamedict[gpathname]
                continue
            # except Exception as e:
            #     print(e)
            #     print(node_id)
            #     print(f'/home/sca/ctags/tpl/{tpl}/{version}/{tpl}:{version}.graphml')

   
    old_to_new_mapping = {}
    nodenum=set()
    new_node_set = set()
    # 遍历节点ID与key的映射关系
    for node_id, key in node_id_to_key.items():
        nodenum.add(key)
        if key not in new_node_set:
            new_node_set.add(key)
        old_to_new_mapping[node_id] = key

    for new_node in new_node_set:
        loactionpath,originhashs=new_node.split("::")
        new_graph.add_node(new_node, originhash=originhashs,location=loactionpath)
        # loactionpath,normhashs,originhashs=new_node.split("::")
        # new_graph.add_node(new_node, normhash=normhashs,originhash=originhashs,location=loactionpath)
    for old_node in graph.nodes():
        if old_node in old_to_new_mapping:
            new_node = old_to_new_mapping[old_node]
            for pred in graph.predecessors(old_node):
                new_pred = old_to_new_mapping.get(pred, pred)
                if new_pred in new_graph and new_node in new_graph and new_pred != new_node:
                    new_graph.add_edge(new_pred, new_node, **graph.get_edge_data(pred, old_node))
            for succ in graph.successors(old_node):
                new_succ = old_to_new_mapping.get(succ, succ)
                if new_succ in new_graph and new_node in new_graph and new_succ != new_node:
                    new_graph.add_edge(new_node, new_succ, **graph.get_edge_data(old_node, succ))



    # isolated_nodes = [node for node in new_graph.nodes() if new_graph.in_degree(node) == 0 and new_graph.out_degree(node) == 0]
    # new_graph.remove_nodes_from(isolated_nodes)

    os.makedirs(os.path.join(_src, "graph", "final_tpls", tpl, version), exist_ok=True)
    nx.write_graphml(new_graph, os.path.join(_src, "graph", "final_tpls", tpl, version, f"{tpl}:{version}.graphml"))
def tpls():
    processed=set()
    toprocess=set()
    processed_graph=os.path.join(_src, "graph", "final_tpls")
    toprocess_graph=os.path.join(_src, "pre", "rawfun")
    for tpl in os.listdir(processed_graph):
        for tag in os.listdir(os.path.join(processed_graph, tpl)):
            processed.add((tpl,tag))
    for tpl in os.listdir(toprocess_graph):
        for tag in os.listdir(os.path.join(toprocess_graph, tpl)):
            name=tag.replace(".json","")
            if (tpl,name) in processed:
                continue
            toprocess.add((tpl,name))
    num_threads = 2
    for a in toprocess:
        print(a)
    print(len(toprocess),len(processed))
    q = queue.Queue()
    for item in toprocess:
        q.put(item)
    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        while not q.empty():
            item = q.get()
            executor.submit(process_chunk, [item])

if __name__ == '__main__':
    tpls()
    # newgraph("googlemock","release-1.7.0")
