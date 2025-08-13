import subprocess
import time
import shlex
import os

package_activity_list = [
    'com.booking/com.booking.startup.HomeActivity',
    'com.tencent.ig/com.epicgames.ue4.SplashActivity',
    'com.adobe.psmobile/com.adobe.psmobile.SplashScreen',
    'com.twitter.android/com.twitter.android.StartActivity',
    'com.zhiliaoapp.musically/com.ss.android.ugc.aweme.splash.SplashActivity',
    'com.xingin.xhs/com.xingin.xhs.index.v2.IndexActivityV2',
    'com.lemon.lvoverseas/com.vega.main.MainActivity',
    'com.campmobile.snow/com.linecorp.b612.android.activity.ActivityCamera',
    'com.google.earth/com.google.android.apps.earth.flutter.EarthFlutterActivity',
    'com.roblox.client/com.roblox.client.startup.ActivitySplash',
    'com.tinder/com.tinder.launch.internal.activities.LoginActivity',
    "com.einnovation.temu/com.baogong.splash.activity.MainFrameActivity",
    "com.ubercab/com.ubercab.presidio.app.core.root.RootActivity"
]

package_list = [i.split('/')[0] for i in package_activity_list]

package_to_name = {
    'com.booking':'Booking',
    'com.tencent.ig':'PUBG',
    'com.adobe.psmobile':'Photoshop',
    'com.twitter.android':'Twitter',
    'com.zhiliaoapp.musically':'TikTok',
    'com.xingin.xhs':'RedNote',
    'com.lemon.lvoverseas':'Capcut',
    'com.campmobile.snow':'Snow',
    'com.google.earth':"GoogleEarth",
    'com.roblox.client':"Roblox",
    'com.tinder':"Tinder",
    "com.einnovation.temu":"Temu",
    'com.ubercab':"Uber"
}


def get_file_path_by_inode(inode: int, search_path: str = "/"):
    """
    通过inode查找文件路径并返回结果列表
    
    Args:
        inode (int): 要查找的inode号
        search_path (str): 搜索的起始路径，默认为/
    
    Returns:
        Optional[List[str]]: 找到的路径列表，如果出错返回None
    """
    try:
        # 安全构造命令
        excluded_dirs = ["/proc", "/sys", "/dev"]
        exclude_expr = " -o ".join([f"-path {d}" for d in excluded_dirs])
        adb_cmd = (
            f"su -c 'find {search_path} \\( {exclude_expr} \\) -prune -o "
            f"-inum {inode} -print 2>/dev/null'"
        )
        full_cmd = ['adb', 'shell', adb_cmd]
        
        print(f"执行命令: {' '.join(shlex.quote(arg) for arg in full_cmd)}")
        
        # 捕获命令输出
        result = subprocess.run(
            full_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        
        if result.returncode != 0:
            print(f"命令执行失败，错误: {result.stderr}")
            return None
        
        # 处理输出结果
        output = result.stdout.strip()
        if not output:
            print(f"未找到inode为 {inode} 的文件")
            return []
            
        # 按行分割结果，去除空行
        paths = [path for path in output.split('\n') if path]
        return paths
    
    except FileNotFoundError:
        print("错误: adb命令未找到，请确保adb在PATH中")
        return None
    except Exception as e:
        print(f"发生未知错误: {str(e)}")
        return None


def open_app(package_name,output_file=None):
    """
    打开指定的 Android 应用
    
    参数:
        package_name (str): 要打开的应用程序包名
        
    返回:
        bool: 操作是否成功
    """
    try:
        # 使用 am start 命令启动应用的主活动
        cmd = f"adb shell am start -W -n {package_name}"
        if output_file == None:
            subprocess.run(cmd, shell=True, check=True)
        elif output_file == subprocess.DEVNULL:
            subprocess.run(cmd, shell=True, check=True,stdout=subprocess.DEVNULL)
        else:
            with open(output_file,'a') as f:
                subprocess.run(cmd, shell=True, check=True, stdout=f)
        print(f"成功打开应用: {package_name}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"打开应用失败: {e}")
        return False
    except Exception as e:
        print(f"发生错误: {e}")
        return False


def start_fault_log():
    cmd = 'adb shell "su -c \'echo 1 > /proc/faultlog\'"'
    subprocess.run(cmd, shell=True, check=True)
    
def end_fault_log():
    cmd = 'adb shell "su -c \'echo 0 > /proc/faultlog\'"'
    subprocess.run(cmd, shell=True, check=True)

def export_fault_dmesg(name, patterns):
    """
    name: 输出文件名的前缀
    patterns: list[str]，需要匹配的关键字列表，例如 ["lxc_file", "lxc_debug"]
    """
    # 把关键词列表合成正则表达式 (lxc_file|lxc_debug)
    grep_pattern = "|".join(map(lambda x: x.replace('"', '\\"'), patterns))

    # adb + grep -E
    cmd = f'adb shell su -c "dmesg -c | grep -E \'{grep_pattern}\'"'
    with open(f'fault_log/{name}_fault.txt', 'w') as f:
        subprocess.run(cmd, shell=True, check=True, stdout=f)

def filter_log(path, filter):
    with open(f'{path}','r') as f:
        lines = f.readlines()
    lines = [i for i in lines if filter in i]
    with open(f'{path}','w') as f:
        f.writelines(lines)
        
def get_pid(package_name):
    """
    通过包名获取 PID（支持多进程场景）
    
    参数:
        package_name (str): 应用包名（如 "com.tencent.mm"）
    返回:
        list[int]: 所有 PID 的列表（可能为空）
    """
    try:
        # 执行 pidof 命令
        result = subprocess.run(
            ["adb", "shell", "pidof", package_name],
            capture_output=True,
            text=True,
            check=True
        )
        
        # 处理多 PID 情况（如 "6449 6477 6593"）
        pid_str = result.stdout.strip()
        if not pid_str:
            return []  # 无进程运行
        
        pids = [int(pid) for pid in pid_str.split() if pid.isdigit()]
        return pids if pids else []
        
    except subprocess.CalledProcessError:
        return []  # 命令执行失败（如应用未运行）
    except Exception as e:
        print(f"⚠️ 获取 PID 时发生错误: {e}")
        return []
    

def clear_dmesg():
    cmd = "adb shell su -c 'dmesg -C'"
    subprocess.run(cmd, shell=True, check=True)

def go_to_home_screen():
    """
    使用 ADB 命令让 Android 设备退回主界面
    """
    try:
        # 发送 HOME 键事件（KEYCODE_HOME = 3）
        cmd = "adb shell input keyevent KEYCODE_HOME"
        subprocess.run(cmd, shell=True, check=True, timeout=10)
        print("已退回主界面")
        return True
    except subprocess.CalledProcessError as e:
        print(f"执行失败: {e}")
        return False
    except subprocess.TimeoutExpired:
        print("命令执行超时")
        return False
    except Exception as e:
        print(f"发生未知错误: {e}")
        return False

def close_app(package_name):
    """
    关闭指定的 Android 应用
    
    参数:
        package_name (str): 要关闭的应用程序包名
        
    返回:
        bool: 操作是否成功
    """
    try:
        # 使用 am force-stop 命令强制停止应用
        cmd = f"adb shell am force-stop {package_name}"
        subprocess.run(cmd, shell=True, check=True)
        cmd = f"adb shell am force-stop com.android.chrome"
        subprocess.run(cmd, shell=True, check=True)
        if package_name=='com.ubercab':
            cmd = f"adb shell am force-stop {package_name}"
            subprocess.run(cmd, shell=True, check=True)
        # print(f"成功关闭应用: {package_name}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"关闭应用失败: {e}")
        return False
    except Exception as e:
        print(f"发生错误: {e}")
        return False

def clean_apps():
    for package in package_list:
        close_app(package)

def clean_log(filename):
    with open(filename,'w') as f:
        pass
    
def log_to_file(filename, data):
    with open(filename,'a') as f:
        f.write(data)
        
def summary_start_time(dir,dist):
    clean_log(f'{dir}/{dist}')
    time_list = []
    for package in package_list:
        with open(f'{dir}/{package}.txt','r') as f:
            lines = f.readlines()
        for line in lines:
            if "WaitTime" in line:
                time = line.split(" ")[-1].replace("\n","")
                name = package_to_name[package]
                data = f'{name}: {time} ms\n'
                log_to_file(f'{dir}/{dist}',data)
                time_list.append(int(time))
                break
    print(sum(time_list))

def pause(sec):
    time.sleep(sec)
    
def get_pid_maps(pid: int) -> list[str]:
    """
    读取指定 PID 的 /proc/[pid]/maps 内容
    
    参数:
        pid (int): 目标进程的 PID
    返回:
        list[str]: maps 文件的每一行（字符串列表），失败时返回空列表
    """
    try:
        # 构造 adb 命令读取 maps 文件
        adb_cmd = ["adb", "shell", f"su -c 'cat /proc/{pid}/maps'"]
        
        result = subprocess.run(
            adb_cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        maps_content = result.stdout.strip()
        if not maps_content:
            return []
        
        return maps_content.splitlines()
    
    except subprocess.CalledProcessError:
        print(f"⚠️ 获取 /proc/{pid}/maps 失败：进程不存在或无权限")
        return []
    except Exception as e:
        print(f"⚠️ 获取 maps 时发生错误: {e}")
        return []



def preload(package):
    name = package_to_name[package]
    cmd = f'adb shell "su -c \'data/local/tmp/read data/local/tmp/preload/{name}.txt \'"'
    subprocess.run(cmd, shell=True, check=True)

                

def clean_file_cache():
    cmd = 'adb shell "su -c \'sync && echo 3 > /proc/sys/vm/drop_caches\'"'
    for i in range(3):
        subprocess.run(cmd, shell=True, check=True)
        pause(2)
    
def push_preload_files():
    names = os.listdir("./log/")
    for name in names:
        if os.path.isdir(f"log/{name}"):
            cmd = f"adb push log/{name}/{name}_large.txt data/local/tmp/preload/"
            subprocess.run(cmd, shell=True, check=True)
            cmd = f"adb push log/{name}/{name}_small.txt data/local/tmp/preload/"
            subprocess.run(cmd, shell=True, check=True)

def filter_file_backed_pages(maps_lines: list[str]) -> list[str]:
    """
    过滤出 maps 中的文件页（file-backed pages）
    
    参数:
        maps_lines (list[str]): 来自 /proc/[pid]/maps 的原始行列表
    返回:
        list[str]: 仅包含文件页的 maps 行
    """
    file_backed = []
    for line in maps_lines:
        parts = line.strip().split()
        # maps 的最后一列是文件路径（如果有），我们认为路径存在且不是匿名标签时是文件页
        if len(parts) >= 6:
            path = parts[-1]
            if path[-1]!=']':  # 排除 [heap] [anon] 等标签
                if path[-1] != ')':
                # print(path[0])
                    file_backed.append(line)
    return file_backed

import re

def split_maps_lines(raw_maps: str) -> list[str]:
    """
    将未换行的 maps 内容修复为按行分隔的格式（每条映射一行）
    
    参数:
        raw_maps (str): 原始 maps 内容（未按行分隔）
    返回:
        list[str]: 修复后的每行一条的 maps 列表
    """
    # maps 每行开头是地址范围（形如 12ab3000-12abc000）
    pattern = re.compile(r'(?=[0-9a-f]{4,}-[0-9a-f]{4,})')
    lines = pattern.split(raw_maps)
    return [line.strip() for line in lines if line.strip()]

def extract_addr_offset_path(lines):
    new_lines = []
    for line in lines:
        bloks = line.split(" ")
        new_lines.append((bloks[0],bloks[2],bloks[-1]))
    return new_lines


def get_smaps(pid: int) -> list[str]:
    """
    获取指定 PID 的 /proc/[pid]/smaps 内容
    
    参数:
        pid (int): 目标进程的 PID
    返回:
        list[str]: smaps 文件的每一行（字符串列表），失败时返回空列表
    """
    try:
        # 构造 adb 命令
        cmd = ["adb", "shell", f"su -c 'cat /proc/{pid}/smaps'"]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        content = result.stdout.strip()
        return content.splitlines() if content else []
    
    except subprocess.CalledProcessError:
        print(f"⚠️ 获取 /proc/{pid}/smaps 失败（无权限或进程不存在）")
        return []
    except Exception as e:
        print(f"⚠️ 获取 smaps 时发生错误: {e}")
        return []
    
import ast
from pathlib import Path

def filter_resident_maps(tuple_file: str | Path,
                         smaps_file: str | Path) -> list[tuple]:
    """
    从 tuple_file 和 smaps_file 中筛选出已驻留内存的映射三元组。

    参数
    ----
    tuple_file : str | Path
        保存三元组(区间, 偏移, 路径) 的文本文件路径。
    smaps_file : str | Path
        进程 /proc/<pid>/smaps 输出结果的文本文件路径。

    返回
    ----
    list[tuple]
        所有已在内存中的三元组列表。
    """
    # ---------- 1. 读取三元组 ----------
    triples: list[tuple[str, str, str]] = []
    with open(tuple_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            triples.append(ast.literal_eval(line))

    # 便于 O(1) 查找：区间字符串 -> 对应三元组
    range_to_tuple = {t[0]: t for t in triples}

    # ---------- 2. 解析 smaps ----------
    resident = []
    current_range = None
    current_rss_kb = 0

    def flush():
        """在进入下一段前，把当前段写入结果（若符合条件）。"""
        if current_range and current_rss_kb > 0:
            tup = range_to_tuple.get(current_range)
            if tup:           # 只有三元组文件里出现过才算
                resident.append(tup)

    with open(smaps_file, "r", encoding="utf-8") as f:
        for line in f:
            # 判断是否是段头：形如 "02000000-22000000 ..."
            if "-" in line and line.split()[0].count("-") == 1:
                # 进入新段前 flush 旧段
                flush()
                # 更新当前段信息
                current_range = line.split()[0]
                current_rss_kb = 0
            elif line.startswith("Rss:"):
                # 读取 Rss 数值（单位 kB）
                try:
                    current_rss_kb = int(line.split()[1])
                except ValueError:
                    current_rss_kb = 0

        # 处理文件最后一段
        flush()

    return resident

def get_hot_pages_by_smap(package,dst):
    tmp_smaps_log = "tmp_smap.txt"
    tmp_maps_log = "tmp_map.txt"
    with open(tmp_smaps_log,"w") as f:
        pass
    with open(tmp_maps_log,"w") as f:
        pass
    pids = get_pid(package)
    for pid in pids:
        lines = get_pid_maps(pid)
        lines = filter_file_backed_pages(lines)
        map_lines = extract_addr_offset_path(lines)
        
        smap_lines = get_smaps(pid)
        
        with open(tmp_smaps_log,"a") as f:
            for line in smap_lines:
                f.write(f"{line}\n")
        
        with open(tmp_maps_log,'a') as f:
            for line in map_lines:
                f.write(f"{line}\n")
    lines = filter_resident_maps(tmp_maps_log,tmp_smaps_log)
    with open(dst,'w') as f:
        for line in lines:
            w_line = f"{line[2]} {line[1]}"
            f.write(f"{w_line}\n")
            
            
# 命令调用的示例
# excluded_dirs = ["/proc", "/sys", "/dev"]
#         exclude_expr = " -o ".join([f"-path {d}" for d in excluded_dirs])
#         adb_cmd = (
#             f"su -c 'find {search_path} \\( {exclude_expr} \\) -prune -o "
#             f"-inum {inode} -print 2>/dev/null'"
#         )
#         full_cmd = ['adb', 'shell', adb_cmd]
        
#         print(f"执行命令: {' '.join(shlex.quote(arg) for arg in full_cmd)}")
        
#         # 捕获命令输出
#         result = subprocess.run(
#             full_cmd,
#             stdout=subprocess.PIPE,
#             stderr=subprocess.PIPE,
#             check=False,
#             text=True,
#             encoding='utf-8',
#             errors='replace'
#         )
# 我需要实现以下几个函数
# 1、清除dmesg
# 2、获取dmesg | grep hot_inode  保存至/data/local/tmp/temp.txt
# 3、使用/data/local/tmp/trans 将log做转化， 例如 trans log.txt log_res.txt
# 4、将转化出的log结果拉到本地，命名为给定的路径名称

def parse_hot_inode_log_no_regex(line):
    """
    从一行日志中提取文件 size 和重写后的 path（不使用正则表达式）

    参数:
        line (str): hot_inode 日志行
    返回:
        (path: str, size: int)
    """
    size_str = "size="
    path_str = "path="

    size_start = line.find(size_str)
    path_start = line.find(path_str)

    if size_start == -1 or path_start == -1:
        return None, None

    size_start += len(size_str)
    size_end = line.find(" ", size_start)
    if size_end == -1 or size_end > path_start:
        size_end = path_start - 1  # 如果中间没有空格，说明直接连接

    size = int(line[size_start:size_end])

    path_raw = line[path_start + len(path_str):].strip()
    if path_raw.startswith("/media/0"):
        path = "/data" + path_raw
    else:
        path = path_raw
    
    path = path.split(" ")[-1]

    return path, size

import json

def save_json(data, filepath, ensure_ascii=False, indent=4):
    """
    将数据保存为 JSON 文件。

    参数:
        data (dict or list): 要保存的数据
        filepath (str): 保存的文件路径
        ensure_ascii (bool): 是否仅使用 ASCII 字符（默认为 False 支持中文）
        indent (int): 缩进空格数（默认为 4）
    """
    # os.makedirs(os.path.dirname(filepath), exist_ok=True)
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=ensure_ascii, indent=indent)
        print(f"JSON 文件已保存: {filepath}")
    except Exception as e:
        print(f"保存 JSON 失败: {e}")
        
import random

def shuffle_two_arrays_in_sync(a, b, seed=None):
    """
    同步打乱两个数组，使它们保持一一对应关系。

    参数:
        a (list): 第一个数组
        b (list): 第二个数组，长度必须与 a 相同
        seed (int): 随机种子，可选（设定后每次打乱结果一样）

    返回:
        (shuffled_a, shuffled_b): 打乱后的两个数组
    """
    if len(a) != len(b):
        raise ValueError("两个数组长度必须相同")

    if seed is not None:
        random.seed(seed)

    indices = list(range(len(a)))
    random.shuffle(indices)

    shuffled_a = [a[i] for i in indices]
    shuffled_b = [b[i] for i in indices]

    return shuffled_a, shuffled_b


def process_log(file='converted_hot_inode_log.txt',dist="test.json"):
    fileters = ['NO_MOUNT_FOR_DEV','dentry']
    res = {}
    with open(file,'r') as f:
        lines = f.readlines()    
    for line in lines:
        for filter in fileters:
            if filter in line:
                continue
        name,size = parse_hot_inode_log_no_regex(line)
        res[name] = size
    save_json(res,dist)



apps = []
for key in package_to_name.keys():
    apps.append(package_to_name[key])


import json
def count_files(app):
    tem = {}
    size = 0
    small_size = 0
    large_size = 0
    large_cnt = 0
    small_cnt = 0
    for i in range(10):
        with open(f'log/{app}/log_{i}.json','r') as f:
            tem_i = json.load(f)
        for key in tem_i.keys():
            if "relpath" in key:
                continue
            if key[0] != '/':
                continue
            if key in tem.keys():
                tem[key] += 1
            else:
                tem[key] = 1
    with open(f'log/{app}/log_{1}.json','r') as f:
        tem_1 = json.load(f)
    for key in tem.keys():
        if tem[key] == 10:
            size += tem_1[key]
            if tem_1[key] >1024*1024:
                large_size+=tem_1[key]
                large_cnt+=1
            else:
                small_size+=tem_1[key]
                small_cnt+=1
    print(f"{app} large size {large_size/1024/1024} large cnt {large_cnt} small size {small_size/1024/1024} small cnt {small_cnt}")
    save_json(tem,f'log/{app}/log_all.json')
    with open(f'log/{app}/{app}_large.txt','w') as f:
        pass
    with open(f'log/{app}/{app}small.txt','w') as f:
        pass
    f_large =  open(f'log/{app}/{app}_large.txt','a')
    f_small = open(f'log/{app}/{app}_small.txt','a')
    for key in tem.keys():
        if tem[key] != 10:
            continue
        if tem_1[key] > 1024*1024*4:
            f_large.write(f'{key}\n')
        else:
            f_small.write(f'{key}\n')

def merge_files():
    names = os.listdir("./log/")
    for name in names:
        if os.path.isdir(f"log/{name}"):
            with open(f"log/{name}/{name}_small.txt","r") as f:
                small_lines = f.readlines()
            with open(f"log/{name}/{name}_large.txt","r") as f:
                large_lines = f.readlines()
            
            lines = large_lines+small_lines
            with open(f"log/{name}/{name}.txt","w") as f:
                for line in lines:
                    f.write(line)
            cmd = f"adb push log/{name}/{name}.txt data/local/tmp/preload/"
            subprocess.run(cmd, shell=True, check=True)
            
        
            
if __name__=='__main__':
    # push_preload_files()
    # merge_files()
    for key in package_to_name:
        count_files(package_to_name[key])
    count_files("Gemma")
    count_files("QWEN")
    
        
        
        
        
        
        
        
        
        
        
                
                
            