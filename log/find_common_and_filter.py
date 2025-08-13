import os

def collect_txt_files(root_dir, suffix):
    txt_paths = []
    for dirpath, _, filenames in os.walk(root_dir):
        for f in filenames:
            if f.endswith(suffix):
                txt_paths.append(os.path.join(dirpath, f))
    return txt_paths

def read_txt_as_set(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = {line.strip() for line in f if line.strip()}
    return lines

def write_txt(file_path, lines):
    with open(file_path, 'w', encoding='utf-8') as f:
        for line in sorted(lines):
            f.write(f"{line}\n")

def process_group(root_folder, suffix, label, result_dict):
    txt_files = collect_txt_files(root_folder, suffix)

    if not txt_files:
        print(f"No {suffix} files found.")
        return

    print(f"[{label.upper()}] Found {len(txt_files)} {suffix} files.")

    common_set = read_txt_as_set(txt_files[0])
    for path in txt_files[1:]:
        current_set = read_txt_as_set(path)
        common_set &= current_set

    # 保存到共享结果字典
    result_dict[label] = sorted(common_set)

    # 从原始文件中移除公共项
    for path in txt_files:
        original_set = read_txt_as_set(path)
        filtered_set = original_set - common_set
        write_txt(path, filtered_set)
        print(f"[{label.upper()}] Updated: {path}")

def write_common_file(output_path, result_dict):
    with open(output_path, 'w', encoding='utf-8') as f:
        for label, entries in result_dict.items():
            f.write(f"# COMMON ENTRIES FROM {label.upper()} FILES:\n")
            for line in entries:
                f.write(line + "\n")
            f.write("\n")

def main():
    root_folder = "./log"  # 修改为你的目录路径
    common_output_file = os.path.join(root_folder, "common.txt")

    result = {}
    process_group(root_folder, "_small.txt", "small", result)
    process_group(root_folder, "_large.txt", "large", result)

    if result:
        write_common_file(common_output_file, result)
        print(f"\n✅ Combined common entries written to: {common_output_file}")
    else:
        print("No common entries found to write.")

if __name__ == "__main__":
    main()
