import os
import subprocess
import argparse

# Resolve project root as the directory two levels above this script (project_root/src/pre/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))

root_path = os.path.join(_project_root, "src")
doxygenpath = os.path.join(root_path, "doxygen", "doxygen")  ## doxygen path
repos_path = os.path.join(root_path, "tpls")  ##target repos path
raw_files_path = os.path.join(root_path, "doxygen", "hxml")  ##call graph information path
conf_files_path = os.path.join(root_path, "doxygen", "conf")  ##call graph conf path

parser = argparse.ArgumentParser()
parser.add_argument('--project') 
args = parser.parse_args() 
class change_directory:
    """Context manager for changing directory."""
    def __init__(self, path):
        self.path = path
        self.saved_path = None

    def __enter__(self):
        self.saved_path = os.getcwd()
        os.chdir(self.path)

    def __exit__(self, exc_type, exc_val, exc_tb):
        os.chdir(self.saved_path)


def get_tags(repo_path):
    os.chdir(repo_path)
    
    command = "git tag"
    result = os.popen(command)
    tags = []
    for line in result.readlines():
        tags.append(line.strip())
    
    os.chdir(root_path)
    return tags

def ensure_directory(path):
    """Ensures a directory exists."""
    if not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)

def get_base_conf():
    with open(os.path.join(root_path, "doxygen", "base.conf"), "r") as fr:
        base_conf = fr.read()
    return base_conf

def checkout_repo_to_tag(repo_path, tag, directory):
    """Checkout a git repository to a specific tag."""
    if tag != 'master':
        result = subprocess.run(["git", "checkout", "-f", tag], cwd=repo_path)
        if result.returncode != 0:
            return 0
    return 1

def generate_docs(conf_file_path, repo_path):
    """Generate documentation using Doxygen."""
    try:
        command = f"{doxygenpath} {conf_file_path}"
        subprocess.run(command, shell=True, cwd=repo_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except Exception as e:
        print(e)

def generate_conf(repo, tag, base_conf):
    project_str = f'''PROJECT_NAME           = "{repo}::{tag}"\nOUTPUT_DIRECTORY       = {raw_files_path}/{repo}/{tag}\nINPUT                  = {repos_path}/{repo}\nFILE_PATTERNS          = *.cpp *.cc *.c *.h *.hh *.hpp\n'''
    with open(f"{conf_files_path}/{repo}/{tag}.conf", "w") as fw:
        fw.write(project_str)
        fw.write(base_conf)



if __name__ == "__main__":
    repo=args.project
    base_conf = get_base_conf()
    c=0
    processed=[]

    ensure_directory(f"{raw_files_path}/{repo}")
    ensure_directory(f"{conf_files_path}/{repo}")
    repo_path = f"{repos_path}/{repo}"
    tags = subprocess.getoutput(f"git -C {repo_path} tag").splitlines()

    if len(tags)==0 or len(tags)==1:
        if len(tags)==0:tag="master"
        else:tag=tags[0].replace("/","-")
        print(tag)
        conf_file_path = f"{conf_files_path}/{repo}/{tag}.conf"
        xml_file_path = f"{raw_files_path}/{repo}/{tag}/xml"
        generate_conf(repo, tag, base_conf)
        try:
            generate_docs(conf_file_path, repo_path)
        except Exception as e:
            print(e)

    else:
        for tag in tags:
            tag=tag.replace("/","-")
            print(tag)

            conf_file_path = f"{conf_files_path}/{repo}/{tag}.conf"
            xml_file_path = f"{raw_files_path}/{repo}/{tag}/xml"
            generate_conf(repo, tag, base_conf)
            try:
                if not os.path.isdir(xml_file_path):
                    result = checkout_repo_to_tag(repo_path, tag, repo_path)
                    if result == 0:
                        continue
                    print("yes")
                    generate_docs(conf_file_path, repo_path)

            except Exception as e:
                continue


            
