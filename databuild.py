import json
import torch
import pickle
from torch_geometric.data import Data
from pandas import DataFrame
import numpy as np
import copy
from tree_sitter import Language, Parser
from tqdm import tqdm

remove_types = {
    '"', '+', '-', '*', '/', '=', '!', '@', '#', '￥', '%', '(', ')', '[', ']', '\n',
    '{', '}', '\\', '?', ':', ';', ',', '.', '<', '>', '~', '|', '&', '^', '*', '/',
    '$', '\t', '\a', '\b', '\v', '\f', '\r', '<<', '>>', '++', '--', '+=', '^=', '<=',
    '!=', '<<=', '>>=', '<>', '//=', '*=', '>=', '|=', '%=', '==', '/=', '-=', '**', '->', '//',
    '&=', '__future__', '::', '...', '||', '&&', '>>>=', '>>>', '#include', '()', "'"
}

CTypeofStatements = ['Abstract_pointer_declarator', 'Conditional_expression', 'Binary_expression', 'Default',
                     'Preproc_ifdef', 'Enumerator', 'If', 'Escape_sequence', 'Enum', 'Delete_expression',
                     'Field_initializer_list', 'Template_function', 'Preproc_params', 'True', 'Sizeof_expression',
                     'Static', '#ifdef', 'Placeholder_type_specifier', 'Abstract_function_declarator',
                     'Storage_class_specifier', 'Reference_declarator', 'Expression_statement', 'Unary_expression',
                     '#endif', 'If_statement', 'Template_declaration', 'Concatenated_string', 'For_statement',
                     'Type_parameter_declaration', 'Argument_list', 'Literal_suffix', 'Field_initializer', 'Operator',
                     'Operator_name', 'Pointer_expression', 'Using_declaration', 'Class', 'New_declarator',
                     'Initializer_list', '#ifndef', 'Return_statement', 'Type_descriptor', 'Declaration_list',
                     'Type_identifier', 'Template_argument_list', 'Compound_statement', 'User_defined_literal',
                     'Function_definition', 'Auto', 'Enum_specifier', 'False', 'Delete', 'New_expression',
                     'Case_statement', 'Qualified_identifier', 'Public', '#else', 'Call_expression',
                     'Continue_statement', 'Namespace_definition', 'Do', 'Field_designator',
                     'Namespace', 'Inline', 'Preproc_include', 'Parenthesized_expression',
                     'Optional_parameter_declaration',
                     'For', 'Signed', '#define', 'Register', 'Long', 'Template_method', 'Null',
                     'Parenthesized_declarator', 'Lambda_capture_specifier', 'Switch', 'Do_statement',
                     'Field_declaration',
                     'Assignment_expression', 'Error', 'While', 'Cast_expression', 'Const', 'Switch_statement',
                     'Continue', 'Preproc_call',
                     'Field_identifier', 'Goto_statement', 'Declaration', 'Short', 'Update_expression', 'Using',
                     'Break_statement', 'Case', 'For_range_loop', 'Enumerator_list', 'Comma_expression',
                     'Pointer_declarator', 'Goto',
                     'Sized_type_specifier', 'Subscript_expression', 'Struct', 'Struct_specifier', 'Translation_unit',
                     'Preproc_function_def',
                     'Class_specifier', 'Access_specifier', 'Array_declarator', 'Preproc_arg', 'Init_declarator',
                     'Parameter_declaration', 'Template',
                     'Preproc_else', 'Typename', 'Else', 'Field_expression', 'Primitive_type', 'While_statement',
                     'Preproc_if', 'New', 'Template_type',
                     'Return', 'Condition_clause', 'This', '#if', 'Type_definition', 'Number_literal', 'Sizeof',
                     'Initializer_pair', 'Labeled_statement', 'Parameter_list',
                     'Char_literal', 'Template_parameter_list', 'Try', 'Compound_literal_expression', 'Break',
                     'Preproc_directive', 'Field_declaration_list', 'Preproc_def',
                     'Typedef', 'Unsigned', 'Statement_identifier', 'Namespace_identifier', 'Type_qualifier',
                     'Lambda_expression', 'String_literal', 'System_lib_string',
                     'Function_declarator', 'Identifier', 'Comment', 'Abstract_array_declarator']
maxLength = len(CTypeofStatements)

'''
    以下3个为处理ast的相关函数

'''
used_ids = set()  # 用于存储已使用的 ID
node_id_counter1 = 0  # 初始化 ID 计数器
ast_list_t = []  # 用于存储 AST 列表


def node_to_custom_dict(node):
    global node_id_counter1
    node_type = node.type.capitalize()
    # 如果节点类型在移除列表中，跳过这个节点
    if node_type in remove_types:
        return

    # 创建当前节点的字典
    while node_id_counter1 in used_ids:  # 找到下一个未使用的 ID
        node_id_counter1 += 1

    node_dict = {"id": node_id_counter1, "type": node_type}
    current_id = node_id_counter1
    used_ids.add(current_id)  # 添加当前 ID 到已使用集合

    # 处理叶子节点，存储值（如标识符和字符串）
    if node.child_count == 0:
        node_dict["value"] = node.text.decode("utf-8")
        ast_list_t.append(node_dict)
        return node_dict

    # 对于非叶子节点，存储子节点 ID
    node_dict["children"] = []
    for child in node.children:
        # 递归处理子节点，如果子节点有效则添加到 children 列表
        child_dict = node_to_custom_dict(child)
        if child_dict:
            node_dict["children"].append(child_dict["id"])

    # 只添加有效的节点
    if node_dict["children"] or "value" in node_dict:
        ast_list_t.append(node_dict)
        return node_dict
    else:
        return None


def create_ast_json(ast_root):
    node_to_custom_dict(ast_root)
    ast_list = copy.deepcopy(ast_list_t)

    ast_list_t.clear()
    global node_id_counter1
    node_id_counter1 = 0
    return ast_list


def renumber_ids(ast_list):
    id_mapping = {node["id"]: idx for idx, node in enumerate(ast_list)}  # 创建 ID 到新 ID 的映射
    for new_id, node in enumerate(ast_list):
        node["id"] = new_id
        # 更新子节点的 ID
        if "children" in node:
            node["children"] = [id_mapping[child_id] for child_id in node["children"]]


def flatten_list(nested_list):
    """递归展平嵌套列表"""
    flat_list = []
    for item in nested_list:
        if isinstance(item, list):
            flat_list.extend(flatten_list(item))
        else:
            flat_list.append(item)
    return flat_list


'''
    ont-hotencoding
'''


def oneHotEncoder(jsonArrayConverted, langType="cpp"):
    encodeMatrix = np.zeros((len(jsonArrayConverted), maxLength), dtype='int32')
    num_nodes = len(jsonArrayConverted)
    # check if python or java
    if langType == "cpp":
        for i in range(len(jsonArrayConverted)):
            idx = CTypeofStatements.index(jsonArrayConverted[i]['type'])
            encodeMatrix[i][idx] = 1
    return encodeMatrix, num_nodes


'''
以下部分负责构建高纬张量图使用
'''


def build_edges_matrix(edges, nodes_number_limit, edge_type):
    edges_matric = [[], [], []]  # 多增加一个维度用于保存边的类型
    for edge in edges:
        source_vertex_id = edge[0]
        target_vertex_id = edge[1]
        if (source_vertex_id < nodes_number_limit) and (target_vertex_id < nodes_number_limit):
            edges_matric[0].append(source_vertex_id)
            edges_matric[1].append(target_vertex_id)
            edges_matric[2].append(edge_type)  # 保存边的类型
    return edges_matric


def load_json_data(file_path):
    data_list = []
    with open(file_path, 'r') as f:
        for line in f:
            try:
                data = json.loads(line)
                data_list.append(data)
            except json.JSONDecodeError as e:
                print(f"JSON decoding error on line: {line}. Error: {e}")
    return data_list

output_ast_file = r"E:\Code\RUBHUS\asts\Cpnode.json"
def build_edge_list(graph_data, source_path, nodes_number_limit):
    dataset_input = []
    ast_list = []
    listOfFiles = open(r'E:\Code\RUBHUS\asts\C_plus-ast.txt', "r", encoding="utf-8")
    filenameArray = listOfFiles.readlines()
    language = Language('my-languages.so', 'cpp')
    parser = Parser()
    parser.set_language(language)
    # 打开文件以写入模式
    with open(output_ast_file, 'w', encoding='utf-8') as output_file:


        for filename in filenameArray:
            idxOfFile = filenameArray.index(filename)
            astOfProgram = graph_data[idxOfFile]

            # 解读代码获取one-hotencoding
            with open(filename.strip(), 'r', encoding='utf-8', errors='replace') as file:
                code = file.read()
            tree = parser.parse(code.encode('utf-8'))
            root_node = tree.root_node
            ast = create_ast_json(root_node)
            ast.sort(key=lambda x: x['id'])
            renumber_ids(ast)

            # 将 AST 添加到列表
            ast_list.append(ast)
            json.dump(ast, output_file)
            output_file.write("\n")

    listOfFiles.close()

        #encodeMatrix, num_nodes = oneHotEncoder(ast, "cpp")

        # ast_matric = build_edges_matrix(astOfProgram['astEdges'], nodes_number_limit, edge_type=0)
        #
        # cfg_matric = build_edges_matrix(astOfProgram['cfgEdges'], nodes_number_limit, edge_type=1)
        # if len(astOfProgram['cfgEdges']) == 0:
        #     cfg_matric = build_edges_matrix(astOfProgram['astEdges'], nodes_number_limit, edge_type=1)
        #
        # ddg_matric = build_edges_matrix(astOfProgram['ddgEdges'], nodes_number_limit, edge_type=2)
        # if len(astOfProgram['ddgEdges']) == 0:
        #     ddg_matric = build_edges_matrix(astOfProgram['astEdges'], nodes_number_limit, edge_type=2)
        #
        # ncs_matric = build_edges_matrix(astOfProgram['ncsEdges'], nodes_number_limit, edge_type=3)
        # if len(astOfProgram['ncsEdges']) == 0:
        #     ncs_matric = build_edges_matrix(astOfProgram['astEdges'], nodes_number_limit, edge_type=3)
        #
        # edge_index = torch.cat([torch.tensor(ast_matric).long(),
        #                         torch.tensor(cfg_matric).long(),
        #                         torch.tensor(ddg_matric).long(),
        #                         torch.tensor(ncs_matric).long()], dim=1)
        # new_input = Data(edge_index=edge_index)
        # dataset_input.append(new_input)
    '''
        注释部分负责查一共有多少个dataTypes用于快速查找数据类型时候使用
    '''
    #     ast_list.append(ast)
    #
    # 展平嵌套列表
    flat_data = flatten_list(ast_list)
    # 使用列表推导式提取所有的type
    unique_types = {item["type"] for item in flat_data if "type" in item}
    print(unique_types)
    return 1


# 处理 JSON 文件
def process_json_file(json_path, source_path, nodes_number_limit=600):
    graph_data = load_json_data(json_path)
    edge_list = build_edge_list(graph_data, source_path, nodes_number_limit)
    return edge_list


if __name__ == "__main__":
    file_path = r'E:\Code\RUBHUS\asts\all_graphast\C_plus.json'
    source_path = r'E:\Code\RUBHUS\asts\C_plus-ast.txt'
    nodes_number_limit = 600
    edge_list = process_json_file(file_path, source_path, nodes_number_limit)
    # 遍历每个 Data 对象，打印其边信息
    # for idx, data in enumerate(edge_list):
    #     edge_index = data.edge_index
    #     x1 = data.edge_index
    #     edge_types = edge_index[2]  # 提取所有边类型
    #     # 为每个边类型创建不同的掩码并筛选
    #     A1 = edge_index[:2, edge_types == 0]  # 边类型为 0
    #     A2 = edge_index[:2, edge_types == 1]  # 边类型为 1
    #     A3 = edge_index[:2, edge_types == 2]  # 边类型为 2
    #     A4 = edge_index[:2, edge_types == 3]  # 边类型为 3
    #
    #     # 输出每个筛选结果
    #     print("A1 (edge type 0):")
    #     print(A1)
    #     print("A2 (edge type 1):")
    #     print(A2)
    #     print("A3 (edge type 2):")
    #     print(A3)
    #     print("A4 (edge type 3):")
    #     print(A4)

