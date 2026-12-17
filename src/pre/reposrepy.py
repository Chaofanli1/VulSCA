import json
import os
import subprocess
import re
import argparse
import hashlib
import sys
import math
import time

# Resolve project root as the directory two levels above this script (project_root/src/pre/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")

parser = argparse.ArgumentParser()
parser.add_argument('--project')
parser.add_argument('--version')
args = parser.parse_args()
from clean_gadget import clean_gadget
def find_function_end_line(file_name, start_line):
    encodings = ['utf-8', 'latin-1','ascii', 'utf-16', 'cp1252']
    lines = None
    finalcode = None

    for encoding in encodings:
        try:
            with open(file_name, 'r', encoding=encoding) as file:
                lines = file.readlines()
            finalcode = encoding
            break
        except UnicodeDecodeError:
            lines = None
            continue

    if lines is None:
        return None

    brace_count = 0
    in_single_quote = False
    in_double_quote = False
    in_single_line_comment = False
    in_multi_line_comment = False
    change=0
    for i in range(start_line - 1, len(lines)):
        line = lines[i]
        j = 0
        
        while j < len(line):
            char = line[j]

            if in_single_line_comment:
                if char == '\n':
                    in_single_line_comment = False
                j += 1
                continue

            if in_multi_line_comment:
                if char == '*' and j + 1 < len(line) and line[j + 1] == '/':
                    in_multi_line_comment = False
                    j += 2
                else:
                    j += 1
                continue

            if in_single_quote:
                if char == "'" and (j == 0 or line[j - 1] != '\\'):
                    in_single_quote = False
                j += 1
                continue

            if in_double_quote:
                if char == '"' and (j == 0 or line[j - 1] != '\\'):
                    in_double_quote = False
                j += 1
                continue
            if char == '/' and j + 1 < len(line):
                if line[j + 1] == '/':
                    in_single_line_comment = True
                    j += 2
                    continue
                elif line[j + 1] == '*':
                    in_multi_line_comment = True
                    j += 2
                    continue
            if char == "'":
                in_single_quote = True
                j += 1
                continue

            if char == '"':
                in_double_quote = True
                j += 1
                continue
            if char == '{':
                brace_count += 1
                change=1
            elif char == '}':
                brace_count -= 1
                change=1

            j += 1

        if brace_count == 0 and change==1:
            return i + 1, finalcode

    return None

def remove_comments(code):
    in_comment_block = False
    lines_without_comments = []
    for line in code:
        line_without_comments = ""
        i = 0
        while i < len(line):
            if not in_comment_block and i + 1 < len(line) and line[i:i+2] == "//":
                break  
            elif not in_comment_block and i + 1 < len(line) and line[i:i+2] == "/*":
                in_comment_block = True
                i += 1
            elif in_comment_block and i + 1 < len(line) and line[i:i+2] == "*/":
                in_comment_block = False
                i += 1
            elif not in_comment_block:
                line_without_comments += line[i]
            i += 1
        if not in_comment_block and line_without_comments.strip():
            cleaned_line = re.sub(r'\s+', ' ', line_without_comments.strip())
            lines_without_comments.append(cleaned_line)

    return lines_without_comments



def parse_ctags_file(tags_file_path):
    tags = []
    encodings = ['utf-8', 'latin-1','ascii', 'utf-16', 'cp1252']
    tencode=""
    for encoding in encodings:
        try:
            with open(tags_file_path, 'r', encoding=encoding) as file:
                lines = file.readlines()
            tencode=encoding
            lines=None
            break
        except UnicodeDecodeError:
            continue
    with open(tags_file_path, 'r', encoding=tencode) as file:
        for line in file:
            if line.startswith('!'):
                continue
            
            parts = line.split('\t')
            
            tag_name = parts[0]
            file_name = parts[1]
            result = []
            found_line = False
            line_number=None
            extra=None
            canshu=None
            for opart in parts:
                part=opart.strip()
                if part.startswith("line:"):
                    line_number=part.replace("line:","")
                if part.startswith('class:'):
                    extra=part.replace("class:","")
                if part.startswith('namespace:'):
                    extra=part.replace("namespace:","")
                if part.startswith('struct:'):
                    extra=part.replace("struct:","")
                if part.startswith("signature:"):
                    canshu  = part.replace("signature:","")
            if extra==None and line_number==None and canshu==None:continue
            if  extra:
                if canshu:
                    key=extra +"::"+tag_name.replace(" ","")+"::"+canshu
                else:
                    key=extra +"::"+tag_name.replace(" ","")
            else:
                if canshu:
                    key=tag_name.replace(" ","")+"::"+canshu
                else:
                    key=tag_name.replace(" ","")
            tags.append({
                'file_name': file_name,
                'line_number': int(line_number),
                'key':key

            })

    return tags

def find_function_end_linenorm(file_name, start_line):
    encodings = ['utf-8', 'latin-1','ascii', 'utf-16', 'cp1252']
    finalcode=""
    for encoding in encodings:
        try:
            with open(file_name, 'r', encoding=encoding) as file:
                lines = file.readlines()
            finalcode=encoding
            break
        except UnicodeDecodeError:
            lines=None
            continue
    if lines==None:
        return None
    brace_count = 0
    num=0
    for i in range(start_line - 1, len(lines)):
        line = lines[i]
        brace_count += line.count('{')
        num+=line.count('{')
        brace_count -= line.count('}')
        
        if brace_count == 0 and num !=0:
            return i + 1,finalcode

    return None
def remove_content_between_if_endif(text):
  pattern = r"#if.*?#endif\s*"
  return re.sub(pattern, "", text, flags=re.DOTALL)

def read_specific_lines(file_path, start_line, end_line,encodeing):
        with open(file_path, 'r',encoding=encodeing) as file:
            lines = file.readlines()

            start_line = max(1, start_line)  
            end_line = min(end_line, len(lines))  

            selected_lines = lines[start_line - 1:end_line]
            ossfphash=""
            originfuncode="\n".join(selected_lines)
            ossfphash=hashlib.md5(originfuncode.encode()).hexdigest()
            selected_lines=remove_comments(selected_lines)

            return selected_lines,ossfphash,originfuncode
def print_tags_with_end_lines(tags,tpl,version):
    os.chdir(os.path.join(_src, "repos", tpl))
    tpldict=dict()
    for tag in tags:
            result= find_function_end_line(tag['file_name'], tag['line_number'])
            if result:
                end_line, encoding = result 
            else:
                result=find_function_end_linenorm(tag['file_name'], tag['line_number'])
                if result:
                    end_line, encoding = result 
                else:continue
            filepath=tag['file_name']
            funcode,ossfphash,ossfpcode=read_specific_lines(filepath,tag['line_number'],end_line,encoding)
            if funcode:
                namekey=tag["key"]
                valuelist=[filepath,[tag['line_number'],end_line]]
                originfuncode="\n".join(funcode)
                result = remove_content_between_if_endif(originfuncode)
                result=result.replace("\n\n","\n")
                originfun=result.replace("\n","")

                newhash=hashlib.md5(originfun.encode()).hexdigest()
                valuelist.append(result)
                valuelist.append(newhash)
                valuelist.append(ossfphash)

                tpldict[namekey]=valuelist
    if tpldict:
        os.makedirs(os.path.join(_src, "pre", "reposrawfun"), exist_ok=True)
        with open(os.path.join(_src, "pre", "reposrawfun", f"{tpl}.json"), 'w', encoding='utf-8') as json_file:
            json.dump(tpldict, json_file, ensure_ascii=False, indent=2)

def gettags(tpl,version):
    tags_output_path = os.path.join(_src, "pre", tpl)
    repos_src_path = os.path.join(_src, "repos", tpl)
    command = [
        "ctags",
        "--fields=+n+S",
        "--c-kinds=f",
        "-R",
        "--sort=yes",
        "--languages=C,C++",
        "--exclude=*.py",
        "--exclude=*.hh",
        "--exclude=*.hpp",
        "--exclude=*.h",
        "-f",
        tags_output_path,
        repos_src_path
    ]
    try:
        subprocess.run(command, check=True)
        print(f"Tags file generated successfully at {tags_output_path}")
        return tags_output_path
    except subprocess.CalledProcessError as e:
        print(f"Error while generating tags file: {e}")
        return None

def repos():
    tpl=args.project
    version=""
    tags_file_path = gettags(tpl,version)
    tags = parse_ctags_file(tags_file_path)
    print_tags_with_end_lines(tags,tpl,version)
    os.remove(tags_file_path)
if __name__ == '__main__':
    repos()
