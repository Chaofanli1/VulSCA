import json
import os
import subprocess
import re
import sys

sys.setrecursionlimit(1000)

# Resolve project root as the directory two levels above this script (project_root/src/pre/)
_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")

rawfun_dir = os.path.join(_src, "pre", "rawfun")
outputDir = os.path.join(_src, "pre", "time")


def collect_unique_files(tpl):
    """Collect all unique file paths across all version JSONs in rawfun/<tpl>/."""
    rawfun_tpl_dir = os.path.join(rawfun_dir, tpl)
    unique_files = set()
    for fname in os.listdir(rawfun_tpl_dir):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(rawfun_tpl_dir, fname)
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            print(f"Error reading {fpath}: {e}")
            continue
        for value in data.values():
            unique_files.add(value[0])  # value[0] = absolute file path
    print(f"{tpl}: {len(unique_files)} unique files")
    return unique_files


def get_file_timestamps(tpl, unique_files):
    """For each file path, get its last commit timestamp via git log."""
    tpl_repo_path = os.path.join(_src, "tpls", tpl)
    file_times = {}
    for path in unique_files:
        try:
            cmd = f"git log --follow --pretty=format:%at -- '{path}' | tail -1"
            result = subprocess.check_output(
                cmd, shell=True, cwd=tpl_repo_path
            ).decode().strip()
            timestamp_matches = re.findall(r'\b\d{9,10}\b', result)
            file_times[path] = int(timestamp_matches[0]) if timestamp_matches else 9717648461
        except Exception as e:
            print(f"Error getting time for {path}: {e}")
            file_times[path] = 9717648461
    return file_times


def process_tpl(tpl):
    out_path = os.path.join(outputDir, f"{tpl}.json")
    if os.path.exists(out_path):
        print(f"Skip {tpl} (already done)")
        return
    unique_files = collect_unique_files(tpl)
    if not unique_files:
        print(f"No files found for {tpl}")
        return
    file_times = get_file_timestamps(tpl, unique_files)
    os.makedirs(outputDir, exist_ok=True)
    with open(out_path, 'w') as f:
        json.dump(file_times, f, indent=4)
    print(f"Saved {len(file_times)} entries to {out_path}")


if __name__ == '__main__':
    tpls = [t for t in os.listdir(rawfun_dir) if os.path.isdir(os.path.join(rawfun_dir, t))]
    print(f"Found {len(tpls)} projects: {tpls}")
    for tpl in tpls:
        try:
            process_tpl(tpl)
        except Exception as e:
            print(f"Error processing {tpl}: {e}")
