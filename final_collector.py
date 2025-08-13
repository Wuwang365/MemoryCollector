from tools import *
from process import *
from trans_inode_file import *
import os
from trans_cache import save_hot_inode_log,transform_log,pull_log_to_local,drop_caches


harvest_count = 10

def harvest(activity,package,count):
    log_dir = f'log/{package_to_name[package]}'
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    clean_file_cache()
    clear_dmesg()
    clean_apps()
    pause(2)
    clean_file_cache()
    pause(2)
    open_app(activity)
    pause(2)
    drop_caches()
    pause(2)
    save_hot_inode_log()
    transform_log()
    pull_log_to_local(local_path="tmp.txt")
    process_log("tmp.txt",f"{log_dir}/log_{count}.json")
    # get_hot_pages_by_smap(package,f"{log_dir}/log_{count}.txt")
    close_app(package)
    
def merge_maps_log(name):
    name = package_to_name[name]
    log_dir = f'log/{name}'
    res_lines = []
    files = [f"{log_dir}/log_{i}.txt" for i in range(harvest_count)]
    for file in files:
        with open(file,"r") as f:
            lines = f.readlines()
            for line in lines:
                line = line.replace(" "," 0x")
                res_lines.append(line)
    res_lines = set(res_lines)
    res_lines = list(res_lines)
    
    with open(f"preload/{name}.txt","w") as f:
        for line in res_lines:
            f.write(line)
    
    
def merge_sort_log(name):
    log_dir = f'log/{name}'
    files = [f"{log_dir}/log_{i}.txt" for i in range(harvest_count)]
    merged_stats = parse_and_merge_memory_access_logs(files)
    save_sorted_results(merged_stats,f"merge/{name}.txt")

def trans_to_path(package):
    trans_inode(f"merge/{package}.txt",f"preload/{package}.txt")


if __name__ == '__main__':
    for i in range(harvest_count):
        activity_shuffle, package_shuffle = shuffle_two_arrays_in_sync(package_activity_list,package_list)
        for activity, package in zip(activity_shuffle,package_shuffle):
            harvest(activity,package,i)