
import json
import os
import subprocess
import re
import argparse
import hashlib
import sys
import math

import networkx as nx
import csv
sys.setrecursionlimit(1000)

parser = argparse.ArgumentParser() ## 新建参数解释器对象
parser.add_argument('--project') ## 添加参数
parser.add_argument('--version') ## 添加参数
args = parser.parse_args() ### 参数赋值，也可以通过终端赋值

rootDir = "/home/sca"
output = os.path.join(rootDir, 'output')
funcDir = os.path.join(rootDir, 'funcDir')
projectDir = "/home/sca/data/tpls/"
# outputDir = "/home/sca/data/longcodehash/noheadtpl/"
outputDir = "/home/sca/ctags/time/"

def read_and_print_graphml(file_path,tpl,tag):
    with open(file_path, 'r') as f:
        json_data = json.load(f)
    processed_graph = f"/home/sca/data/time/{tpl}/{tag}.json"
    processedtime=dict()
    toprocessfile=set()
    timedict=dict()
    try:
        if os.path.exists(processed_graph):
            with open(processed_graph, 'r') as f:
                processedtime = json.load(f)
        for key , value in json_data.items():
            toprocessfile.add(value[0])
        for path in toprocessfile:
            if path in processedtime:
                timedict[path]=processedtime[path][-1]
            else:
                try:
                    cmd = f"git log --follow --pretty=format:%at -- '{path}' | tail -1"
                    last_commit_time = subprocess.check_output(cmd, shell=True).decode().strip()
                    last_commit_time=int(last_commit_time)
                    # last_commit_time =  int(subprocess.check_output(['git', 'log', '--follow', '--pretty=format:%at', '--', path, '|', 'tail', '-1']).decode().strip())
                    # last_commit_time = int(subprocess.check_output(['git', 'log', '-1', '--format=%at', '--', path]).decode().strip())
                except Exception as e:
                    last_commit_time=9717648461
                    print(e)
                timedict[path]=last_commit_time
    except Exception as e:
        print(e)
    return timedict

def tpls(): 
    tpl=args.project
    processed=[]
    # processed_graph=f"/home/sca/data/longcodehash/noheadtpl/{tpl}"
    processed_graph=f"/home/sca/ctags/time/{tpl}"
    if os.path.exists(processed_graph):
        for b in os.listdir(processed_graph):
            name=b.replace(".json","")
            processed.append(name)


    project_path = projectDir + tpl
    try:
        os.chdir(project_path)
        f=tpl=args.project
        # with open("/home/sca/data/tag.json", 'r') as file:
        #     data = json.load(file)
        versions = os.listdir(f"/home/sca/ctags/rawfun/{f}")
        # tag_count = len(versions)
        # versions = os.listdir(f"/home/sca/data/fungraph/newtpl/{f}")
        # versions=data[tpl]


        tag_count = len(os.listdir(f"/home/sca/data/doxygen/hxml/{f}"))
        if tag_count > 1 :
            for versionname in versions:
                version=versionname.replace(".json","")
                if version in processed:continue
                os.chdir(project_path)
                result = subprocess.run(["git", "checkout", "-f", version], stdout=subprocess.DEVNULL)

                if result.returncode != 0:
                    # os.system(f'echo "checkout {f}::{version}">> /home/sca/lackfun/tagerror.log')
                    tag_count -= 1
                    continue

                output_file = "/home/sca/ctags/time/" + tpl + "/" + version + ".json"
                # file_path = f"/home/sca/data/fungraph/newtpl/{tpl}/{version}/{tpl}:{version}.graphml"
                file_path = f"/home/sca/ctags/rawfun/{tpl}/{version}.json"
                file_func_map=read_and_print_graphml(file_path,tpl,version)
                if file_func_map:
                    os.makedirs(outputDir + tpl, exist_ok=True)
                    fw = open(output_file, 'w+')
                    fw.write(json.dumps(file_func_map, indent=4))
                    fw.flush()
                else:print("None")
        else:
            version=tag=versions[0].replace(".json","")
            # tag=version="master"
            # file_path = f"/home/sca/data/fungraph/newtpl/{tpl}/{tag}/{tpl}:{tag}.graphml"
            file_path = f"/home/sca/ctags/rawfun/{tpl}/{version}.json"
            file_func_map=read_and_print_graphml(file_path,tpl,tag)
            output_file = "/home/sca/ctags/time/" + tpl + "/" + version + ".json"
            if file_func_map:
                os.makedirs(outputDir + args.project, exist_ok=True)
                fw = open(output_file, 'w+')
                fw.write(json.dumps(file_func_map, indent=4))
                fw.flush()
            else:
                print(f,tag)
    except Exception as e:print(f"no in {e}")
if __name__ == '__main__':
    tpls()

