from tools import *




def clean_file(path):
    with open(path,'w') as f:
        pass

def append_to_file(path,line):
    with open(path,'a') as f:
        f.write(line)





def trans_inode(merge_result,preload_result):
    inode_to_path = {}
    with open(merge_result,'r') as f:
        lines = f.readlines()
    clean_file(preload_result)
        
    for line in lines:
        inode, offset, times = line.split(" ")
        inode = int(inode)
        times = int(times.replace("\n",""))
        if times > 100:
            if inode in inode_to_path.keys():
                paths = inode_to_path[inode]
            else:
                paths = get_file_path_by_inode(inode,"/")
                if paths == None or len(paths) == 0:
                    continue
                inode_to_path[inode] = paths
            for path in paths:
                write_line = f"{path} {offset}\n"
                append_to_file(preload_result,write_line)
        
    