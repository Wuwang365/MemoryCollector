import os
import subprocess
from tools import *


clean_log("exp/wo_preload.txt")
clean_log("exp/preload.txt")

for package,activity in zip(package_list,package_activity_list):

    clean_apps()
    clean_file_cache()
    pause(2)
    clean_apps()
    pause(1)
    preload(package)
    pause(2)
    open_app(activity,"exp/preload.txt")

    clean_apps()
    clean_file_cache()
    pause(2)
    clean_apps()
    pause(1)
    open_app(activity,"exp/wo_preload.txt")

    
    
filter_log("exp/wo_preload.txt","WaitTime")
filter_log("exp/preload.txt","WaitTime")
