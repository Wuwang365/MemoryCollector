from tools import *
import time

clean_log(f'exp/filecache.txt')

for package,activity in zip(package_list,package_activity_list):
    clean_apps()
    clean_file_cache()
    open_app(activity)
    time.sleep(5)
    close_app(package)
    time.sleep(3)
    open_app(activity,f'exp/filecache.txt')
    time.sleep(3)
    close_app(package)
filter_log(f'exp/filecache.txt',"Wait")