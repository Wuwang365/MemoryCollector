from tools import *

for i in range(10):
    clean_apps()
    pause(2)
    clean_file_cache()
    pause(2)
    clear_dmesg()
    open_app('com.tencent.ig/com.epicgames.ue4.SplashActivity')
    pause(2)
    export_fault_dmesg(f"log/log_{i}.txt")
    filter_log(f"log/log_{i}.txt","lxc_file")
    # filter_log(f"log_{i}.txt","aoapp.musically")
    