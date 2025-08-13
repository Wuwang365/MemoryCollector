from sort_preload_by_access import sort_preload
from tools import *


def sort_files():
    for package in package_to_name.keys():
        name = package_to_name[package]
        
        src = f"log/{name}/{name}_large.txt"
        preload = f"fault_log/{name}_fault.txt"
        dst = f"log/{name}/{name}_large.txt"

        sort_preload(access_log=preload, preload_list=src,out_path=dst,csv_path=None,inode_map_file=None,build_inode_map=True,save_inode_map_to=None)

if __name__=='__main__':
    sort_files()