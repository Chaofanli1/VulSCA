"""
Build funinfo.json: for each function hash, record
  [count_of_projects, earliest_timestamp]
where count_of_projects = number of distinct TPL projects the function appears in,
and earliest_timestamp = the minimum file timestamp across all those projects.

Output: src/pre/funinfo.json
"""
import json
import os

_script_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_src = os.path.join(_project_root, "src")

rawfun_dir = os.path.join(_src, "pre", "rawfun")
time_dir = os.path.join(_src, "pre", "time")
output_path = os.path.join(_src, "pre", "funinfo.json")

DEFAULT_TIMESTAMP = 9717648461


def load_time(tpl):
    time_path = os.path.join(time_dir, f"{tpl}.json")
    if not os.path.exists(time_path):
        return {}
    with open(time_path, 'r') as f:
        return json.load(f)


if __name__ == '__main__':
    # hash -> {projects: set of tpl names, min_time: int}
    fun_data = {}

    tpls = [t for t in os.listdir(rawfun_dir) if os.path.isdir(os.path.join(rawfun_dir, t))]
    print(f"Found {len(tpls)} projects")

    for tpl in tpls:
        time_map = load_time(tpl)
        if not time_map:
            print(f"No time data for {tpl}, skipping")
            continue

        rawfun_tpl_dir = os.path.join(rawfun_dir, tpl)
        seen_hashes = set()  # deduplicate within same tpl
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
                func_hash = value[3]
                if func_hash in seen_hashes:
                    continue
                seen_hashes.add(func_hash)

                file_path = value[0]
                timestamp = time_map.get(file_path, DEFAULT_TIMESTAMP)

                if func_hash not in fun_data:
                    fun_data[func_hash] = {"projects": set(), "min_time": timestamp, "min_tpl": tpl}
                fun_data[func_hash]["projects"].add(tpl)
                if timestamp < fun_data[func_hash]["min_time"]:
                    fun_data[func_hash]["min_time"] = timestamp
                    fun_data[func_hash]["min_tpl"] = tpl

        print(f"Processed {tpl}: {len(seen_hashes)} unique functions")

    # serialize: {hash: [count, earliest_tpl]}
    result = {h: [len(v["projects"]), v["min_tpl"]] for h, v in fun_data.items()}

    with open(output_path, 'w') as f:
        json.dump(result, f, indent=4)
    print(f"Saved {len(result)} entries to {output_path}")
