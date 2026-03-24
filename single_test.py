from tree_sitter import Language, Parser
# from staticfg import CFGBuilder
import csv
from pyvis_test import CFG_print

Node_to_id = dict()
Neighbor_table = dict()

CPP_LANGUAGE = Language('my-languages.so','cpp')
GO_LANGUAGE = Language('my-languages.so', 'go')
JS_LANGUAGE = Language('my-languages.so', 'javascript')
PY_LANGUAGE = Language('my-languages.so', 'python')
Java_LANGUAGE = Language('my-languages.so', 'java')
Csharp_LANGUAGE = Language('my-languages.so', 'c_sharp')

parser_java = Parser()
parser_java.set_language(Java_LANGUAGE)
parser_python = Parser()
parser_python.set_language(PY_LANGUAGE)
parser_csharp = Parser()
parser_csharp.set_language(Csharp_LANGUAGE)

parser_cpp = Parser()
parser_cpp.set_language(CPP_LANGUAGE)
src_python = bytes("""
print(len(set([int(i) for i in input().split()])))
""", "utf8")

# 解析源代码

# 全局节点 ID 计数器
node_id_counter = 0
ast_list = []




src_C = bytes("""
#include <stdio.h>

int main()
{
	print("hello,world!");
	return 0;
}

""","utf8")
# 解析源代码
tree_python = parser_python.parse(src_python)
root_node = tree_python.root_node

# 全局节点 ID 计数器
node_id_counter = 0
ast_list = []


# 递归函数来提取 AST 并生成符合指定格式的 JSON 列表
def node_to_custom_dict(node):
    global node_id_counter
    node_dict = {"id": node_id_counter, "type": node.type.capitalize()}

    current_id = node_id_counter
    node_id_counter += 1

    # 处理叶子节点，存储值（如标识符和字符串）
    if node.child_count == 0:
        node_dict["value"] = node.text.decode("utf-8")
    else:
        # 对于非叶子节点，存储子节点 ID
        node_dict["children"] = []
        for child in node.children:
            node_dict["children"].append(node_id_counter)  # 存储子节点的 ID
            node_to_custom_dict(child)  # 递归处理子节点

    # 将节点添加到全局 ast_list 中
    ast_list.append(node_dict)




# 打印排序后的自定义 JSON 列表结果
import json

# print(json.dumps(ast_list, indent=4))




# 解析源代码
tree_CPP = parser_cpp.parse(src_C)
root_node_c = tree_CPP.root_node
# 提取 AST 并生成自定义 JSON 列表格式
node_to_custom_dict(root_node_c)


# 全局节点 ID 计数器
node_id_counter1 = 0
ast_list_t = []

# 要删除的特殊字符类型
remove_types = {
    '"', '+', '-', '*', '/', '=', '!', '@', '#', '￥', '%', '(', ')', '[', ']', '\n',
    '{', '}', '\\', '?', ':', ';', ',', '.', '<', '>', '~', '|', '&', '^', '*', '/',
    '$', '\n', '\t', '\a', '\b', '\v', '\f', '\r', '<<', '>>', '++', '--', '<=', '**',
    '&&','||', '>>>=', "...", '>>>', '::',
}

# 递归函数来提取 AST 并生成符合指定格式的 JSON 列表
def node_to_custom_dict_t(node):
    global node_id_counter1
    node_type = node.type.capitalize()

    # 如果节点类型在移除列表中，跳过这个节点
    if node_type in remove_types:
        return

    # 创建当前节点的字典
    node_dict = {"id": node_id_counter1, "type": node_type}
    current_id = node_id_counter1
    node_id_counter1 += 1

    # 处理叶子节点，存储值（如标识符和字符串）
    if node.child_count == 0:
        node_dict["value"] = node.text.decode("utf-8")
    else:
        # 对于非叶子节点，存储子节点 ID
        node_dict["children"] = []
        for child in node.children:
            # 递归处理子节点，如果子节点有效则添加到 children 列表
            child_dict = node_to_custom_dict_t(child)
            if child_dict:
                node_dict["children"].append(child_dict["id"])

    # 如果节点有有效子节点或是叶子节点，则返回这个节点
    if "children" not in node_dict or node_dict["children"]:
        # 将节点添加到全局 ast_list 中
        ast_list_t.append(node_dict)
        return node_dict
    else:
        return None

node_to_custom_dict_t(root_node_c)
c_AST = ast_list_t
# 全局节点 ID 计数器

node_id_counter1 = 0
ast_list_t = []

ast_list.sort(key=lambda x: x['id'])
# ast_list_t.sort(key=lambda x: x['id'])
# print(ast_list_t)
c_AST.sort(key=lambda x: x['id'])
print(ast_list)
print(c_AST)

#print(json.dumps(ast_list, indent=4))








'''

2024/10/9 以下为python测试代码部分

'''

# code = src_python.decode("utf8")
#
# #生成CFG
# father = dict()
# cfg_python = []
# number, CFG, father, states, jump_states = CFG_python(root_node, [-1], 0, father, cfg_python)
# CFG_print(father, CFG, code, true_number, "", "python", 0)
#
# tokens_index = tree_to_token_index(root_node)
# index_to_code = {}  # 一个字典，将tokens index（start, end) 映射为 idx和代码。
#
# #生成DFG
# code = code.split('\n')
# code_tokens = [index_to_code_token(x, code) for x in tokens_index]
#
# for idx, (index, code_temp) in enumerate(zip(tokens_index, code_tokens)):
#     index_to_code[index] = (idx, code_temp)
#
#
# DFG, _ = DFG_python(root_node,index_to_code,{})
# DFG = sorted(DFG, key=lambda x: x[1])
#
# indexs = set()
# for d in DFG:
#     if len(d[-1]) != 0:
#         indexs.add(d[1])
#     for x in d[-1]:
#         indexs.add(x)
# new_DFG = []
# for d in DFG:
#     if d[1] in indexs:
#         new_DFG.append(d)
# dfg = new_DFG
#
# dfg_edge_dict = dict()  # 存储了边类型到 边的映射。
# for d in dfg:
#     if d[2] not in dfg_edge_dict:
#         dfg_edge_dict[d[2]] = list()
#     for from_idx in d[4]:
#         # 将d[4]中的idx和d[1]组合成边
#         dfg_edge_dict[d[2]].append([from_idx, d[1]])
#
# # 将叶子节点的下标转为AST节点的下标。
#
# # 按照先序优先遍历root，获取
# index_to_ast_index = tree_variable_index_to_ast_index(root_node)
# # 打印节点的code，然后通过ast_index找到nodeList 找到code
#
# dfg_trans_edge = {}
# for key, value in dfg_edge_dict.items():
#     # 将dfg的下标转为ast node 的下标。
#     dfg_trans_edge[key] = [[index_to_ast_index[d1], index_to_ast_index[d2]] for d1, d2 in value]
#
# ast_list_t.sort(key=lambda x: x['id'])
# ast_list.sort(key=lambda x: x['id'])
# # print(ast_list_t)
# # c_AST.sort(key=lambda x: x['id'])
# # print(c_AST)
#
# print(DFG)
# print(ast_list_t)
# print(CFG)
