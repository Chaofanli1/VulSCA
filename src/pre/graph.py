import xml.etree.ElementTree as ET
import networkx as nx
import os
import argparse
import re
import xml.sax.saxutils
import subprocess

# Resolve project root as the directory two levels above this script (project_root/src/pre/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")

parser = argparse.ArgumentParser() 
parser.add_argument('--project') 
parser.add_argument('--version') 
args = parser.parse_args() 
def escape_xml_special_characters(xml_line):
    start_tag_idx = xml_line.find('>') + 1
    end_tag_idx = xml_line.rfind('<')
    tag_content = xml_line[start_tag_idx:end_tag_idx]
    escaped_content = xml.sax.saxutils.escape(tag_content)
    escaped_line = xml_line[:start_tag_idx] + escaped_content + xml_line[end_tag_idx:]
    
    return escaped_line
def process_string(input_string):
    if '&' in input_string:
        amp_index = input_string.index('&')
        comma_index = input_string.find(';', amp_index)     
        if comma_index != -1:
            input_string = input_string[:amp_index-1] +"& "+ input_string[comma_index + 1:]
        print(input_string)
    return input_string

def getrelation(name,xmlfoder,Graph):
    tree=None
    xmlpath=xmlfoder+"/xml/"+name+".xml"
    try:
        tree = ET.parse(xmlpath)
    except Exception as e:
        if str(e).startswith("mismatched tag"):
            match = re.match(r'.*line (\d+), column (\d+)', str(e))
            if match:
                line_number = int(match.group(1))-1
                column_number = match.group(2)
                with open(xmlpath, 'r') as file:
                    lines = file.readlines()
                escaped_line = escape_xml_special_characters(lines[line_number])
                lines[line_number] = escaped_line

                with open(xmlpath, 'w') as file:
                    file.writelines(lines)
                tree = ET.parse(xmlpath)
        elif str(e).startswith("not well-formed"):
            try:
                tree = ET.parse(xmlpath, parser=ET.XMLParser(encoding="iso-8859-1"))
            except Exception as e:
                match = re.match(r'.*line (\d+), column (\d+)', str(e))
                line_number = int(match.group(1))-1
                column_number = match.group(2)
                try:
                    with open(xmlpath, 'r') as file:
                        lines = file.readlines()
                except UnicodeDecodeError as e:
                    with open(xmlpath, 'r',encoding="iso-8859-1") as file:
                        lines = file.readlines()

                escaped_line = escape_xml_special_characters(lines[line_number])
                with open(xmlpath, 'w') as file:
                    file.writelines(lines)
                try:
                    tree = ET.parse(xmlpath)   
                except Exception as e:
                    match = re.match(r'.*line (\d+), column (\d+)', str(e))
                    line_number = int(match.group(1))-1
                    with open(xmlpath, 'r') as file:
                        lines = file.readlines()
                    del lines[line_number]

                    with open(xmlpath, 'w') as file:
                        for line in lines:
                            file.write(line)
                    try:
                        tree = ET.parse(xmlpath)   
                    except:  
                        tree=None
                        print(xmlpath)
        else:
            print(e)
    if tree ==None:
        return None
    root = tree.getroot()[0]
    sectiondefs = root.findall(".//sectiondef")
    for sectiondef in sectiondefs:
        sectiondef_kind = sectiondef.get("kind")
        if sectiondef_kind in ["var", "typedef", "define"]:
            continue  
        function_members = sectiondef.findall(".//memberdef[@kind='function']")
        for member in function_members:
            if member.find(".//qualifiedname") is not None:
                funname=member.find(".//qualifiedname").text
            else:
                funname=member.find(".//name").text
            argsstring=None
            canshu=None
            argsstring=member.find(".//argsstring").text
            if argsstring:
                canshu=argsstring
                canshu=funname+"::"+canshu
            localtion = member.find(".//location")
            if localtion is None:
                where=""
            else:
                if localtion.get('bodyfile') is not None:
                    try:
                        where=localtion.get('bodyfile')+","+localtion.get("bodystart")
                    except Exception as e:
                        print(e)
                        where=localtion.get('bodyfile')+","+localtion.get("line")
                else:
                    where=localtion.get('file')+","+localtion.get("line")
            callerfun=member.get("id")
            references = member.findall(".//references")
            for ref_tag in references:
                refid = ref_tag.get("refid")
                if Graph.has_node(refid):
                    if callerfun==refid:continue
                    Graph.add_edge(callerfun, refid)
            if canshu==None:continue
            attributes = {'location': where,"name":canshu}
            Graph.add_node(callerfun, **attributes)

def getgraph(xmlfoder,tpl,tag):

    graphpath=os.path.join(_src, "graph", "tpls")  # graph Storage Path
    cfiledic=set()
    indexpath=xmlfoder+"/xml/index.xml"

    try:
        tree = ET.parse(indexpath)
    except Exception as e:
        print(tpl,tag)
        return None

    root = tree.getroot()
    G = nx.DiGraph()

    compounds = root.findall('compound')
    for compound in compounds:
        refid = compound.attrib.get('refid')
        name = compound.find('name').text
        members = compound.findall('member')
        for member in members:
            member_refid = member.attrib.get('refid')
            member_kind = member.attrib.get('kind')
            if member_kind=="function":
                cfiledic.add(refid)
                G.add_node(member_refid)
    for name in cfiledic:
        getrelation(name,xmlfoder,G)
    num_nodes = G.number_of_nodes()
    finalpath=f"{graphpath}/{tpl}/{tag}/"
    if not os.path.isdir(finalpath):
        os.makedirs(finalpath, exist_ok=True)
    nx.write_graphml(G,f"{finalpath}/{tpl}:{tag}.graphml")

def getgraphrepos(xmlfoder,tpl):

    graphpath=os.path.join(_src, "graph", "repos")  # graph Storage Path
    cfiledic=set()
    indexpath=xmlfoder+"/xml/index.xml"
    tree = ET.parse(indexpath)
    root = tree.getroot()
    G = nx.DiGraph()
    compounds = root.findall('compound')
    for compound in compounds:
        refid = compound.attrib.get('refid')
        name = compound.find('name').text
        members = compound.findall('member')
        for member in members:
            member_refid = member.attrib.get('refid')
            member_kind = member.attrib.get('kind')
            if member_kind=="function":
                cfiledic.add(refid)
                G.add_node(member_refid)

    for name in cfiledic:
        getrelation(name,xmlfoder,G)
    num_nodes = G.number_of_nodes()
    finalpath=f"{graphpath}/{tpl}/"
    if not os.path.isdir(finalpath):
        os.makedirs(finalpath, exist_ok=True)
    nx.write_graphml(G,finalpath+f"{tpl}.graphml")
    print(num_nodes)

if __name__ == '__main__':
    tpl=args.project
    tag=args.version
    if tag=="":
        xmlfoderpath=os.path.join(_src, "doxygen", "hreposxml")
        index=f"{xmlfoderpath}/{tpl}"
        getgraphrepos(index,tpl)
    else:
        xmlfoderpath=os.path.join(_src, "doxygen", "hxml")
        index=f"{xmlfoderpath}/{tpl}/{tag}"
        getgraph(index,tpl,tag)
        