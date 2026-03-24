import argparse
import sys

sys.path.append(r'E:\Tools\tree_parser')
from tree_sitter import Language, Parser
# from staticfg import CFGBuilder
import os
import copy
from DFG import DFG_python, DFG_java, DFG_CPP, DFG_c
from CFG import CFG_python, CFG_java, CFG_c, CFG_cpp
from utils import (remove_comments_and_docstrings, tree_to_token_index, index_to_code_token,
                   tree_variable_index_to_ast_index, tree_to_node_list, tree_to_leave_list)
from tqdm import tqdm
import json

# 定义映射字典
lang_to_dfg_func = {
    "python": DFG_python,
    "java": DFG_java,
    "cpp": DFG_CPP,
    "c":DFG_c
}
lang_to_cfg_func = {
    "python": CFG_python,
    "java": CFG_java,
    "c":CFG_c,
    "cpp":CFG_cpp
}
def extract_data_flow(code, root_node, lang):
    code = code.split('\n')
    tokens_index = tree_to_token_index(root_node)  # [(start, end) for leaves nodes] 只获取了叶子节点的。
    code_tokens = [index_to_code_token(x, code) for x in tokens_index]  # [string code of (start, end)]

    index_to_code = {}  # 一个字典，将tokens index（start, end) 映射为 idx和代码。
    for idx, (index, code_temp) in enumerate(zip(tokens_index, code_tokens)):
        index_to_code[index] = (idx, code_temp)  # index_to_code = dict((start,end):(叶子节点的index, 代码))
    try:
        if lang in lang_to_dfg_func:
            DFG, _ = lang_to_dfg_func[lang](root_node, index_to_code, {})
        else:
            # 处理默认情况或报错
            raise ValueError(f"Unsupported language: {lang}")
    except:
        DFG = []
    DFG = sorted(DFG, key=lambda x: x[1])
    # DFG: (code, idx, "edgeType", [codes],[idxs])

    indexs = set()
    for d in DFG:
        if len(d[-1]) != 0:
            indexs.add(d[1])
        for x in d[-1]:
            indexs.add(x)
    new_DFG = []
    for d in DFG:
        if d[1] in indexs:
            new_DFG.append(d)
    dfg = new_DFG

    # 上部分代码提取出了dfg，但是dfg的下标是变量的顺序，
    # 下面的代码将变量下标映射为AST中节点的下标。

    dfg_edge_dict = dict()  # 存储了边类型到 边的映射。
    for d in dfg:
        if d[2] not in dfg_edge_dict:
            dfg_edge_dict[d[2]] = list()
        for from_idx in d[4]:
            # 将d[4]中的idx和d[1]组合成边
            dfg_edge_dict[d[2]].append([from_idx, d[1]])

    # 按照先序优先遍历root，获取
    index_to_ast_index = tree_variable_index_to_ast_index(root_node)
    # 打印节点的code，然后通过ast_index找到nodeList 找到code

    dfg_trans_edge = {}
    for key, value in dfg_edge_dict.items():
        # 将dfg的下标转为ast node 的下标。
        dfg_trans_edge[key] = [[index_to_ast_index[d1], index_to_ast_index[d2]] for d1, d2 in value]

    comesFrom = dfg_trans_edge.get("comesFrom", None)
    computedFrom = dfg_trans_edge.get("computedFrom", None)
    # 构建父子关系 (parent -> child)
    edges = []
    if computedFrom:
        for pair in computedFrom:
            parent, child = pair
            edges.append([parent, child])

    # 将 comesFrom 中的每对关系转化为 parent -> child
    if comesFrom:
        for pair in comesFrom:
            parent, child = pair
            edges.append([parent, child])

    # 将 edges 中的元组转换为列表
    edges = [list(pair) for pair in edges]


    return edges

def extract_ast_flow(root_node):
    # 获取AST边
    # 获取所有的AST NOde，获取ASTnode到下标的map。
    # 然后添加节点到子节点的边
    ast_edge = []

    # 获取父节点的下标，然后添加父节点到子节点的边的连接。
    # 使用一个父节点的stack

    traversal_stack = [root_node]
    traversal_index_stack = [None]
    count = -1
    while traversal_stack:
        count += 1
        cur_node = traversal_stack.pop()
        cur_node_parent_index = traversal_index_stack.pop()
        if cur_node_parent_index != None:
            ast_edge.append([cur_node_parent_index, count])

        if (len(cur_node.children) == 0 or cur_node.type == 'string') and cur_node.type != 'comment':
            # 叶子节点，没有子节点了。
            continue
        else:
            traversal_index_stack.extend([count] * len(cur_node.children))
            traversal_stack.extend(cur_node.children[::-1])  # 倒序入栈，保证先序遍历。
    return ast_edge

def extract_ncs_flow(root_node):
    # 获取ncs边
    # 获取所有的AST Node，按照先序深度优先遍历，然后连接各个节点
    # 然后添加节点到子节点的边
    node_list = tree_to_node_list(root_node)
    # 先序深度优先遍历感觉像。
    # 所以NCS就是各个节点顺序连接。
    pre_node_range = range(len(node_list) - 1)
    next_node_range = range(1, len(node_list))
    ncs_edge = [list(pair) for pair in zip(pre_node_range, next_node_range)]

    return ncs_edge

def extract_cfg_flow(code, root_node,lang):
    code = code.split('\n')
    tokens_index = tree_to_token_index(root_node)
    code_tokens = [index_to_code_token(x, code) for x in tokens_index]

    index_to_code = {}
    for idx, (index, code) in enumerate(zip(tokens_index, code_tokens)):
        index_to_code[index] = (idx, code)

    instructions_code = {}
    for idx, (index, code) in enumerate(zip(tokens_index, code_tokens)):
        if index[0][0] not in instructions_code:
            instructions_code[index[0][0]] = [(idx, code)]
        else:
            instructions_code[index[0][0]] += [(idx, code)]
    if lang in lang_to_cfg_func:
        graph = lang_to_cfg_func[lang](root_node, index_to_code, instructions_code, {})
    else:
        # 处理默认情况或报错
        raise ValueError(f"Unsupported language: {lang}")

    index_to_ast_index = tree_variable_index_to_ast_index(root_node)

    edges = []
    for key in range(len(graph)):
        # 确保有足够的数据（至少 5 个元素）
        if len(graph[key]) > 4:
            next_nodes = graph[key][4]
            for next_value in next_nodes:  # 对应的下一步指令
                edges.append([index_to_ast_index[key], index_to_ast_index[next_value]])
        else:
            print(f"警告：key {key} 对应的数据长度不足: {graph[key]}")


    # # 遍历字典进行转换
    # for key, value in index_to_ast_index.items():
    #     for next_value in graph[key][4]:  # 对应的下一步指令
    #         edges.append([value, next_value])
    #
    # # 打印转换后的结果

    return edges


class tool:
    @classmethod
    def default_args(cls):
        parser = argparse.ArgumentParser(description="----")
        parser.add_argument('--language', type=str, default='python', help='代码编写语言，如:python,c_sharp,java,cpp等')
        parser.add_argument('--dir_or_file', type=int, default=0,
                            help='0 表示对某个代码文件进行解析，1 表示对工程文件中所有代码文件进行解析')  # 0 file,1 dir
        parser.add_argument('--load_code_file', type=str, default="test1.py", help='代码文件路径')
        parser.add_argument('--limit', type=int, default=0,
                            help='0 代码的节点数量大于600，1 代码的节点数量小于600')
        parser.add_argument('--load_code_dir', type=str, default='code', help='工程文件夹路径')

        parser.add_argument('--usage_example', type=str,
                            help='python tools.py --language cpp  --limit 0 --dir_or_file 1 --load_code_dir src/CodeNet or '
                                 'python tools.py --language c  --limit 0 --dir_or_file 0 --load_code_file 1.c')
        return parser

    def language(self):
        # 显示当前解析的语言类型
        print("--current language:", self.args.language)
        return self.args.language

    def get_source_code(self):
        print("--current source code:")
        tree = self.code_parser.parse(self.code.encode('utf-8'))
        root_node = tree.root_node
        print(root_node.text)

    def load_code(self):
        """
            加载代码，获取root_node
        """
        with open(self.args.load_code_file, 'r', encoding='utf-8', errors='ignore') as file:
            self.code = file.read()

    def __init__(self, args):
        self.args = args
        self.now_language = Language('my-languages.so', self.args.language)

        self.code_parser = Parser()
        self.code_parser.set_language(self.now_language)

        self.code = b""

        self.language_to_extension = {'python': 'py', 'c_sharp': 'cs', 'cpp': 'cpp', "c": "c", 'java': 'java',
                                      'go': 'go'}
        self.file_extension = self.language_to_extension[self.args.language]



dirPath = []


# 从目录下获得所需源码文件的路径
def numberOfCode(path, extension):
    for dir in os.listdir(path):
        child_dir = path + '/' + dir
        if os.path.isdir(child_dir):
            numberOfCode(child_dir, extension)
        else:
            if child_dir[-len(extension):] == extension:
                dirPath.append(child_dir)
    return dirPath




if __name__ == '__main__':
    cc_cls = tool
    parser = cc_cls.default_args()
    args = parser.parse_args()
    cc = cc_cls(args)

    if cc.args.dir_or_file:

        if os.path.isdir(cc.args.load_code_dir):
            ast_list = []
            file_list = []
            file_number = 1
            language_to_extension = {'python': 'res/python-ast',
                                     'c': 'res/c-ast',
                                     'cpp': 'res/cpp-ast',
                                     'java': 'res/java-ast',
                                     'go': 'res/go-ast', }
            numberOfCode(cc.args.load_code_dir, cc.file_extension)
            i = 0
            with tqdm(total=len(dirPath[:200000]), desc="Writing files") as pbar:
                with open(language_to_extension[cc.args.language] + ".txt", 'w', encoding='utf-8') as file:
                    for path in dirPath[:200000]:
                        with open(path, 'r', encoding='utf-8', errors='ignore') as file1:
                            code = file1.read()
                        try:
                            code = remove_comments_and_docstrings(code, cc.args.language)
                        except:
                            pass
                        limit = cc.args.limit

                        tree = cc.code_parser.parse(code.encode('utf-8'))
                        root_node = tree.root_node
                        node_list = tree_to_node_list(root_node)





                        if limit:
                            if len(node_list) > 600:
                                continue
                        else:
                            if len(node_list) < 600 or len(node_list) > 2000:
                                continue

                        # extract data flow
                        dfg_edge = extract_data_flow(code, root_node, cc.args.language)
                        cfg_edge = extract_cfg_flow(code, root_node, cc.args.language)
                        ast_edge = extract_ast_flow(root_node)
                        ncs_edge = extract_ncs_flow(root_node)

                        node_types = [{"id": idx, "type": node.type} for idx, node in enumerate(node_list)]

                        if not ast_edge or not cfg_edge or not dfg_edge:
                            continue
                        temp = {"astEdges": ast_edge, "cfgEdges": cfg_edge, "dfgEdges": dfg_edge, "ncsEdges": ncs_edge,
                                "nodeList": node_types}


                        # if not ast_edge or not dfg_edge or not cfg_edge:
                        #     continue

                        # temp = {"astEdges": ast_edge, "cfgEdges": cfg_edge, "dfgEdges": dfg_edge, "ncsEdges": ncs_edge,
                        #         "nodeList": node_types}
                        # -------------------

                        file_list.append(temp)
                        file.write(path + '\n')



                        # 更新进度条
                        pbar.update(1)
            with open(language_to_extension[cc.args.language] + ".json", 'w', encoding='utf-8') as file1:
                for item in file_list:
                    json.dump(item, file1, ensure_ascii=False)
                    file1.write('\n')  # 每个对象后换行
            print(f"数据已保存完毕")
        else:
            print("error!")
    else:

        cc.load_code()
        try:
            code = remove_comments_and_docstrings(cc.code, cc.args.language)
        except:
            pass

        tree = cc.code_parser.parse(code.encode('utf-8'))
        root_node = tree.root_node
        node_list = tree_to_node_list(root_node)






        dfg_edge = extract_data_flow(code, root_node, cc.args.language)
        cfg_edge = extract_cfg_flow(code, root_node,  cc.args.language)
        ast_edge = extract_ast_flow(root_node)
        ncs_edge = extract_ncs_flow(root_node)
        for i in node_list:
            print(i)

        print(cfg_edge)
        print("------------------")
        print(dfg_edge)




        # temp = {"astEdges": ast_edge, "cfgEdges": cfg_dege, "dfgEdges": dfg_edge, "ncsEdges": ncs_edge,
        #         "nodeList": node_list}


        '''
            测试
            edge in zip(["ast", "ncs", "comesFrom", "computedFrom"]
        '''




