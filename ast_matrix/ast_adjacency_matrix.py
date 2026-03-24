'''
FROM: https://github.com/kkcookies99/UAST/blob/
      fff81885aa07901786141a71e5600a08d7cb4868/gen_graph.py#LL1C1-L1C1
'''
import numpy as np
import string
import re
def tokenize_snake_camel_case(token):
    camelCase_tokens = tokenize_with_camel_case(token)
    subtokens = []
    for subtoken in camelCase_tokens:
        subtokens_snake = tokenize_with_snake_case(subtoken)
        if len(subtokens_snake) > 1:
            for subtoken_snake in subtokens_snake:
                if subtoken_snake != '':
                    subtokens.append(subtoken_snake)
        else:
            subtokens.append(subtoken)
    return subtokens


def tokenize_with_camel_case(token):
    matches = re.finditer(
        '.+?(?:(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|$)', token)
    return [m.group(0) for m in matches]


def tokenize_with_snake_case(token, keep_delimiter=False):
    # The re.split keeps the underscore and places it as a list element.
    if keep_delimiter:
        return re.split(r'(_)', token)
    else:
        return token.split('_')

def tree_to_token_index(root_node):
    if (len(root_node.children) == 0 or root_node.type == 'string') and root_node.type != 'comment' \
        and root_node.type != '\n' and root_node.type not in string.punctuation and root_node.text.decode() not in string.punctuation:
        node_text_camel_case = get_node_text_snake_camel(root_node)
        if len(node_text_camel_case) > 1:
            token_idxs = []
            begin = root_node.start_point
            # To keep track of the total length of tokens that are already in token_idxs
            tokens_len = begin[1]
            for token in node_text_camel_case:
                if token == '_':
                    tokens_len += 1
                    continue

                token_idxs.append(
                    ((begin[0], tokens_len), (begin[0], tokens_len + len(token))))
                tokens_len += len(token)
            return token_idxs
        else:
            return [(root_node.start_point, root_node.end_point)]
    else:
        code_tokens = []
        for child in root_node.children:
            code_tokens += tree_to_token_index(child)
        return code_tokens

def index_to_code_token(index, code):
    start_point = index[0]
    end_point = index[1]
    if start_point[0] == end_point[0]:
        s = code[start_point[0]][start_point[1]:end_point[1]]
    else:
        s = ""
        s += code[start_point[0]][start_point[1]:]
        for i in range(start_point[0]+1, end_point[0]):
            s += code[i]
        s += code[end_point[0]][:end_point[1]]
    return s

def get_node_text_snake_camel(root_node):
    node_text = root_node.text.decode('utf-8')
    node_text_snake_case = tokenize_with_snake_case(
        node_text, keep_delimiter=True)
    node_text_camel_case = []
    for token in node_text_snake_case:
        node_text_camel_case.extend(tokenize_with_camel_case(token))
    return node_text_camel_case

def get_var_index_leaf_node(root_node, index_to_code, start, end):
    index = (start, end)
    if index not in index_to_code:
        return []

    _, code = index_to_code[index]
    if root_node.type != code:
        return [(start, end)]
    else:
        return []

def tree_to_variable_index(root_node, index_to_code):
    if (len(root_node.children) == 0 or root_node.type == 'string') and root_node.type != 'comment' and root_node.type != '\n' and root_node.type not in string.punctuation:
        node_text_camel_case = get_node_text_snake_camel(root_node)
        if len(node_text_camel_case) > 1:
            var_idxs = []
            begin = root_node.start_point
            # To keep track of the total length of tokens that are already in token_idxs
            tokens_len = begin[1]
            for token in node_text_camel_case:
                if token == '_':
                    tokens_len += 1
                    continue

                start = (begin[0], tokens_len)
                end = (begin[0], tokens_len + len(token))
                var_idxs += get_var_index_leaf_node(root_node, index_to_code,
                                                    start, end)
                tokens_len += len(token)
            return var_idxs
        else:
            return get_var_index_leaf_node(root_node, index_to_code,
                                           root_node.start_point,
                                           root_node.end_point)
    else:
        code_tokens = []
        for child in root_node.children:
            code_tokens += tree_to_variable_index(child, index_to_code)
        return code_tokens

def get_node_representation(root):
    if root.type != '(' and root.type != ')':
        return root.type
    elif root.type == '(':
        return '<PARENTHESIS_LEFT>'
    elif root.type == ')':
        return '<PARENTHESIS_RIGHT>'

def structure_based_traversal(root):
    '''
    ADAPTED from Deep Code Comment Generation (algorithm 1)
    '''
    seq = ''
    if root.type == '\n' or root.type in string.punctuation:
        return seq
    elif len(root.children) == 0:
        node_text_camel_case = get_node_text_snake_camel(root)
        if len(node_text_camel_case) > 1:
            for token in node_text_camel_case:
                if token == '_':
                    continue

                seq += '(' + get_node_representation(root) + ')'
        else:
            seq = '(' + get_node_representation(root) + ')'
    else:
        seq = '(' + get_node_representation(root)
        for child in root.children:
            seq += structure_based_traversal(child)
        seq += ')'
    return seq

def get_nodes_index(ast_path):
    ast_path_list = []
    ast_path_split = re.split('[()]', ast_path)
    for i in ast_path_split:
        i = i.strip()
        if i != "":
            ast_path_list.append(i)
    nodes_num = {}
    for i in range(len(ast_path_list)):
        if ast_path_list[i] not in nodes_num:
            nodes_num[ast_path_list[i]] = [i]
        else:
            nodes_num[ast_path_list[i]].append(i)
    return nodes_num

def update_AST_entries(root, child, nodes_num, max_len, adj_matrix):
    if get_node_representation(root) in nodes_num and get_node_representation(child) in nodes_num:
        i = nodes_num[get_node_representation(root)][0]
        j = nodes_num[get_node_representation(child)][0]
        if i >= max_len or j >= max_len:
            return adj_matrix
        adj_matrix[i][j] = 1
        if len(nodes_num[get_node_representation(child)]) > 1:
            nodes_num[get_node_representation(
                child)] = nodes_num[get_node_representation(child)][1:]
    return adj_matrix

def build_AST_adjacency_matrix(root, nodes_num, max_len=150):
    adj_matrix = np.eye(max_len)
    if len(root.children) == 0 or root.type == '\n' or root.type in string.punctuation:
        return adj_matrix
    else:
        for child in root.children:
            # The AST does not split tokens in snake_case and camelCase and since it
            # is impossible to change the AST, we need to split those tokens here to
            # make sure that a snake_case/camelCase token get split into multiple AST
            # "nodes" (1 per sub-token)
            if len(child.children) == 0:
                node_text_camel_case = get_node_text_snake_camel(child)
                if len(node_text_camel_case) > 1:
                    for token in node_text_camel_case:
                        if token == '_':
                            continue
                        adj_matrix = update_AST_entries(root, child, nodes_num, max_len, adj_matrix)
                else:
                    adj_matrix = update_AST_entries(root, child, nodes_num, max_len, adj_matrix)
            else:
                adj_matrix = update_AST_entries(root, child, nodes_num, max_len, adj_matrix)
            adj_matrix += build_AST_adjacency_matrix(child, nodes_num)
    return adj_matrix

def get_AST_adjacency_matrix(tree):
    ast_path = structure_based_traversal(tree.root_node)
    nodes_num = get_nodes_index(ast_path)
    adj_matrix = build_AST_adjacency_matrix(tree.root_node, nodes_num)
    # Putting diagonal entries with value 1
    np.fill_diagonal(adj_matrix, 1)
    return ast_path, adj_matrix, nodes_num
