import os
import subprocess
import argparse

# Resolve project root as the directory two levels above this script (project_root/src/pre/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))

root_path = os.path.join(_project_root, "src")
doxygenpath = os.path.join(root_path, "doxygen", "doxygen")  ## doxygen path
repos_path = os.path.join(root_path, "repos")  ##target repos path
raw_files_path = os.path.join(root_path, "doxygen", "hreposxml")  ##call graph information path
conf_files_path = os.path.join(root_path, "doxygen", "reposconf")  ##call graph conf path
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
    result = subprocess.run(["git", "tag"], cwd=repo_path, capture_output=True, text=True)
    tags = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return tags

def ensure_directory(path):
    """Ensures a directory exists."""
    if not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)

def get_base_conf():
    with open(os.path.join(root_path, "doxygen", "base.conf"), "r") as fr:
        base_conf = fr.read()
    return base_conf

def checkout_repo_to_tag(repo_path, tag):
    """Checkout a git repository to a specific tag."""

    with change_directory(repo_path):
        if tag!='master':
            result = subprocess.run(["git", "checkout", "-f", tag])
            if result.returncode != 0:
                os.system(f'echo "{0}">> {repo}:{tag}:change.txt')
                return 0
    return 1

def generate_docs(conf_file_path, repo_path):
    """Generate documentation using Doxygen."""
    try:
        subprocess.run([doxygenpath, conf_file_path], cwd=repo_path, check=False)
    except Exception as e:
        print(e)

def generate_conf(repo, base_conf):
    project_str = f'''PROJECT_NAME           = "{repo}"\nOUTPUT_DIRECTORY       = {raw_files_path}/{repo}\nINPUT                  = {repos_path}/{repo}\nFILE_PATTERNS         = *.cpp *.cc *.c *.h *.hh *.hpp\n'''

    with open(f"{conf_files_path}/{repo}.conf", "w") as fw:
        fw.write(project_str)
        fw.write(base_conf)



if __name__ == "__main__":
    repo=args.project
    base_conf = get_base_conf()
    processed=[]
    print(len(processed))
    ensure_directory(f"{raw_files_path}/{repo}")
    ensure_directory(f"{conf_files_path}")
    generate_conf(repo, base_conf)
    repo_path = f"{repos_path}/{repo}"
    conf_file_path = f"{conf_files_path}/{repo}.conf"

    try:
        generate_docs(conf_file_path, repo_path)
    except Exception as e:
        print(e)



            
