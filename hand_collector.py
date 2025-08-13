from tools import *
from process import *
from trans_inode_file import *
import os
from trans_cache import save_hot_inode_log,transform_log,pull_log_to_local,drop_caches


def hand_harvest(name, count):
    log_dir = f'log/{name}'
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    clean_file_cache()
    clear_dmesg()
    # clean_apps()
    pause(2)
    clean_file_cache()
    open_app("com.google.aiedge.gallery/com.google.ai.edge.gallery.MainActivity")
    input("Press Enter to continue...")
    drop_caches()
    pause(2)
    save_hot_inode_log()
    transform_log()
    pull_log_to_local(local_path="tmp.txt")
    process_log("tmp.txt",f"{log_dir}/log_{count}.json")
    close_app("com.google.aiedge.gallery")
    # get_hot_pages_by_smap(package,f"{log_dir}/log_{count}.txt")


# com.google.aiedge.gallery

if __name__ == '__main__':
    # hand_clear()
    for i in range(10):
        # Gemma和QWEN
        hand_harvest("QWEN", i)
    