import subprocess
import shlex
import os
import time

def run_adb_shell(command, su=True):
    if su:
        command = f"su -c \"{command}\""
    full_cmd = ["adb", "shell", command]
    print("执行:", " ".join(shlex.quote(c) for c in full_cmd))
    return subprocess.run(full_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

def clear_dmesg():
    for i in range(3):
        time.sleep(1)
        print(">> 清除 dmesg...")
        run_adb_shell("dmesg -C")

def drop_caches():
    print(">> 执行 drop_caches...")
    run_adb_shell("echo 4 > /proc/sys/vm/drop_caches")

def save_hot_inode_log():
    print(">> 保存 hot_inode 到 temp.txt...")
    run_adb_shell("dmesg | grep hot_inode > /data/local/tmp/temp.txt")

def transform_log(input_path="/data/local/tmp/temp.txt", output_path="/data/local/tmp/log_res.txt"):
    print(">> 执行 trans 进行日志转化...")
    run_adb_shell(f"/data/local/tmp/trans {input_path} {output_path}")

def pull_log_to_local(device_path="/data/local/tmp/log_res.txt", local_path="log_output.txt"):
    print(f">> 从设备拉取日志到本地: {local_path}")
    result = subprocess.run(["adb", "pull", device_path, local_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        print("拉取失败:", result.stderr)
    else:
        print("拉取成功")

def full_pipeline(local_save_path):
    clear_dmesg()
    drop_caches()
    save_hot_inode_log()
    transform_log()
    pull_log_to_local(local_path=local_save_path)

# 示例调用
if __name__ == "__main__":
    local_filename = "converted_hot_inode_log.txt"  # 修改为你希望的本地保存文件名
    full_pipeline(local_filename)
