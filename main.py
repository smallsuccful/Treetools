import os
import random
from itertools import product


def read_files_in_directory(directory):
    file_content_dict = {}

    # 遍历目录及其子目录中的所有文件
    for root, dirs, files in os.walk(directory):
        for file in files:
            # 检查文件是否是txt文件
            if file.endswith('.txt'):
                file_path = os.path.join(root, file)
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.readlines()
                    content = [line.strip() for line in content]  # 去掉每行的换行符

                # 格式化文件路径为文件名并将路径分隔符替换为"-"
                relative_path = os.path.relpath(file_path, directory)
                formatted_path = relative_path.replace(os.sep, '-')

                # 将文件内容保存到字典中
                file_content_dict[formatted_path] = content

    return file_content_dict


def generate_pairs(d, num_clone_samples=500, num_non_clone_samples=1):
    clone_pairs = []
    non_clone_pairs = []

    data = d['AtCoder']
    # 提取所有组
    python_groups = list(data['python'].keys())
    java_groups = list(data['java'].keys())

    # 生成克隆对
    for python_group in python_groups:
        if python_group in java_groups:
            python_files = data['python'][python_group]
            java_files = data['java'][python_group]

            # 生成所有可能的克隆对
            all_clone_combinations = list(product(python_files, java_files))
            # 随机采样
            sampled_clone_pairs = random.sample(all_clone_combinations,
                                                min(num_clone_samples, len(all_clone_combinations)))
            clone_pairs.extend(sampled_clone_pairs)

    # 生成非克隆对
    for python_group in python_groups:
        for java_group in java_groups:
            if python_group != java_group:
                python_files = data['python'][python_group]
                java_files = data['java'][java_group]

                # 生成所有可能的非克隆对
                all_non_clone_combinations = list(product(python_files, java_files))
                # 随机采样
                sampled_non_clone_pairs = random.sample(all_non_clone_combinations,
                                                        min(num_non_clone_samples, len(all_non_clone_combinations)))
                non_clone_pairs.extend(sampled_non_clone_pairs)

    return clone_pairs, non_clone_pairs


def categorize_files_by_group(python_directory, java_directory):
    python_contents = read_files_in_directory(python_directory)
    java_contents = read_files_in_directory(java_directory)

    file_contents = {}
    for file, content in python_contents.items():
        group = file.split('-')[1]
        if group not in file_contents:
            file_contents[group] = {'python': {}, 'java': {}}
        file_contents[group]['python'][file] = content

    for file, content in java_contents.items():
        group = file.split('-')[1]
        if group not in file_contents:
            file_contents[group] = {'python': {}, 'java': {}}
        file_contents[group]['java'][file] = content

    return file_contents


# 文件路径
python_directory = r'E:/Code/RUBHUS/CloneDetectionSrc/AtP'
java_directory = r'E:/Code/RUBHUS/CloneDetectionSrc/AtJ'

# 分类文件内容
file_contents = categorize_files_by_group(python_directory, java_directory)

# 生成克隆对和非克隆对
clone_pairs, non_clone_pairs = generate_pairs(file_contents)

# # 采样并排序
# clone_pairs, non_clone_pairs = sample_and_sort_pairs(clone_pairs, non_clone_pairs, 15000, 60000)

# 打印结果
print("Clone Pairs:", len(clone_pairs))
print("Non-Clone Pairs:", len(non_clone_pairs))

# 保存到文件
with open(r'E:/Code/RUBHUS/CloneDetectionSrc/ClonePairs_test_4.txt', 'w', encoding='utf-8') as f:
    for pair in clone_pairs:
        str_tup = ','.join(str(x) for x in pair)
        f.write(str_tup + '\n')

with open(r'E:/Code/RUBHUS/CloneDetectionSrc/nonClonePairs_test_4.txt', 'w', encoding='utf-8') as f:
    for pair in non_clone_pairs:
        str_tup = ','.join(str(x) for x in pair)
        f.write(str_tup + '\n')
