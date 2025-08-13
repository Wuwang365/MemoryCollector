from tools import *



clean_apps()
for package,activity in zip(package_list,package_activity_list):
    
    name = package_to_name[package]
    
    clear_dmesg()
    clean_file_cache()
    pause(2)
    start_fault_log()
    open_app(activity)
    end_fault_log()
    close_app(package)
    pause(2)
    export_fault_dmesg(name,["lxc_file",package])