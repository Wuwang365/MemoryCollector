import re
from collections import defaultdict
import glob

def parse_and_merge_memory_access_logs(log_files):
    """
    解析并合并多个内存访问日志文件，返回按inode和offset分层的访问统计字典
    
    参数:
        log_files (str or list): 可以是单个文件路径、文件列表或通配符模式
        
    返回:
        dict: 合并后的嵌套字典结构 {inode: {offset: count}}
    """
    result = defaultdict(lambda: defaultdict(int))
    pattern = re.compile(r'.*inode=(?P<inode>\d+)\s+offset=(?P<offset>0x[0-9a-fA-F]+)')
    
    if isinstance(log_files, str):
        file_list = glob.glob(log_files) if ('*' in log_files or '?' in log_files) else [log_files]
    else:
        file_list = log_files
    
    for file_path in file_list:
        try:
            with open(file_path, 'r') as file:
                for line in file:
                    if not line.strip():
                        continue
                    match = pattern.search(line)
                    if match:
                        inode = match.group('inode')
                        offset = match.group('offset')
                        result[inode][offset] += 1
        except FileNotFoundError:
            print(f"警告: 文件 {file_path} 未找到，已跳过")
        except Exception as e:
            print(f"警告: 解析文件 {file_path} 时出错: {e}，已跳过")
    
    return {inode: dict(offsets) for inode, offsets in result.items()}

def save_sorted_results(stats_dict, output_file="high_freq.txt"):
    """
    将统计结果按访问次数排序并保存到文件
    
    参数:
        stats_dict (dict): 统计字典 {inode: {offset: count}}
        output_file (str): 输出文件名
    """
    # 将嵌套字典转换为扁平列表 [(inode, offset, count), ...]
    flat_list = []
    for inode, offsets in stats_dict.items():
        for offset, count in offsets.items():
            flat_list.append((inode, offset, count))
    
    # 按访问次数降序排序
    sorted_list = sorted(flat_list, key=lambda x: x[2], reverse=True)
    
    # 写入文件
    with open(output_file, 'w') as f:
        for item in sorted_list:
            f.write(f"{item[0]} {item[1]} {item[2]}\n")

# 使用示例
if __name__ == "__main__":
    # 指定日志文件(可以是单个文件、列表或通配符)
    files = [f"log/log_{i}.txt" for i in range(100)]
    
    # 解析并合并日志
    merged_stats = parse_and_merge_memory_access_logs(files)
    
    # 保存排序结果
    save_sorted_results(merged_stats)
    
    print(f"结果已保存到 high_freq.txt，共 {len(merged_stats)} 个inode的统计信息")