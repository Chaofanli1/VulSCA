import os
import pickle
import queue
from concurrent.futures import ProcessPoolExecutor, as_completed
from tqdm import tqdm
from collections import Counter
import csv
import numpy as np
import json
import re
import argparse
import hashlib
import sys
import math
import time
import pandas as pd
with open("/home/sca/ctags/ossfp/originfuncode.json", 'r') as file:
    data = json.load(file)
def get_mi(func, loc):
    operators_pattern = r"\b\w+\b|::|&|\{|\}|\(|\)|,|="
    operands_pattern = r"\b(FUN\d+|VAR\d+)\b|[-+]?\d*\.\d+([eE][-+]?\d+)?|[-+]?\d+\.?|'\\.'|'.'|''|\"[^\"]*\""
    operators = re.findall(operators_pattern, func)
    operands = re.findall(operands_pattern, func)
    unique_operators = set(operators)
    unique_operands = set(operands)
    N1 = len(operators)
    N2 = len(operands)
    n1 = len(unique_operators)
    n2 = len(unique_operands)
    if n1 + n2 > 1:
        V = (N1 + N2) * (math.log2(n1 + n2))
    else:
        V = 1
    # V = (N1 + N2) * (math.log2(n1 + n2) if n1 + n2 != 0 else 1)
    decisions = sum(func.count(keyword) for keyword in ["if", "else", "while", "for", "case", "default", "&&", "||", "?"])
    VG = decisions + 1
    # try:
    raw_mi = 171 - 5.2 * math.log(V) - 0.23 * VG - 16.2 * math.log(loc)
    # except:
    #     print(V,VG,loc)
    mi = max(0, raw_mi)
    return mi
def process_chunk1(chunk):
    key=chunk
    comlist=data[key]
    comname={}
    for hashkey,func in comlist.items():
        lines=func.count("\n") + 1
        mi=get_mi(func,lines)

        comname[hashkey]=mi
    return comname

if __name__=='__main__':
    # fasecom=set()
    fasecom={}
    num_threads=50
    q = queue.Queue()
    allkey=list(data.keys())
    alllen=0
    for i in allkey:
        q.put(i) 
        alllen+=1
        # if  alllen==1000:break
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
    # with open("/home/sca/json/funmi.json", 'r') as file:
    #     fasecom = json.load(file)
    sorted_items = sorted(fasecom.items(), key=lambda item: item[1])
    sorted_fasecom = dict(sorted_items)


    with open("funmi.json", 'w') as f:
        json.dump(sorted_fasecom, f, indent=4)

                

