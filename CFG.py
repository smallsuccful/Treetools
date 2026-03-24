def get_union(dict1, dict2): #对jump_states进行合并，1表示break，2表示continue
  res = dict()
  res[1] = []
  res[2] = []
  if 1 in dict1:
    res[1] += dict1[1]
  if 2 in dict1:
    res[2] += dict1[2]
  if 1 in dict2:
    res[1] += dict2[1]
  if 2 in dict2:
    res[2] += dict2[2]
  res[1] = list(set(res[1]))
  res[2] = list(set(res[2]))

  return res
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
def get_node_text_snake_camel(root_node):
    node_text = root_node.text.decode('utf-8')
    node_text_snake_case = tokenize_with_snake_case(
      node_text, keep_delimiter=True)
    node_text_camel_case = []
    for token in node_text_snake_case:
      node_text_camel_case.extend(tokenize_with_camel_case(token))
    return node_text_camel_case

true_number=[]
def_number=[]

import string


def add_cfg_edges(index_to_code, instructions_code, dependencies, start, end):
  curr_token = index_to_code[(start, end)][1]
  next_tokens, next_indexes = [], []

  # start[0] + 1 might not be the next instruction because it might be only a } for instance
  next_instructions = list(filter(lambda x: x > start[0], instructions_code.keys()))
  if len(next_instructions) > 0:
    next_instruction = min(next_instructions)
    next_tokens = [token_pos[1] for token_pos in instructions_code[next_instruction]]
    next_indexes = [token_pos[0] for token_pos in instructions_code[next_instruction]]

  # putting control flow edges
  if start[0] in dependencies:
    for dep in dependencies[start[0]]:
      # dependencies[start[0]] + 1 might not be the next instruction because it might be only a } for instance
      dependency_next_instrs = list(filter(lambda x: x >= dep, instructions_code.keys()))
      if len(dependency_next_instrs) > 0:
        dependency_next_instr = min(dependency_next_instrs)

        next_indexes += [token_pos[0] for token_pos in instructions_code[dependency_next_instr]]
        next_tokens += [token_pos[1] for token_pos in instructions_code[dependency_next_instr]]

  return [(curr_token, index_to_code[(start, end)][0], "Next Instruction", next_tokens, next_indexes)]

def process_leaf_node(root, index_to_code, instructions_code, dependencies):
  if (root.start_point, root.end_point) in index_to_code:
    return add_cfg_edges(index_to_code, instructions_code, dependencies, root.start_point, root.end_point)
  else:
    # The AST does not split tokens in snake_case and camelCase and since it
    # is impossible to change the AST, we need to split those tokens here to
    # make sure that a snake_case/camelCase token get split into multiple
    # "nodes" (1 per sub-token)
    node_text_camel_case = get_node_text_snake_camel(root)
    if len(node_text_camel_case) > 1:
      begin = root.start_point
      # To keep track of the total length of tokens that are already in token_idxs
      tokens_len = begin[1]
      edges = []
      for token in node_text_camel_case:
        if token == '_':
          tokens_len += 1
          continue

        start = (begin[0], tokens_len)
        end = (begin[0], tokens_len + len(token))
        if (start, end) in index_to_code:
          edges += add_cfg_edges(index_to_code, instructions_code, dependencies, start, end)

        tokens_len += len(token)
      return edges
    else:
      return []

def add_dependency(dependencies, key, value):
  if key not in dependencies:
    dependencies[key] = []
  dependencies[key].append(value)
  return dependencies

def CFG_java(root, index_to_code, instructions_code, dependencies):
    if root.type in string.punctuation:
      return []
    elif (len(root.children) == 0 or root.type == 'string') and root.type != 'comment' and root.type != '\n':
      return process_leaf_node(root, index_to_code, instructions_code, dependencies)
    else:
      edges = []
      if root.type in ['while_statement', 'for_statement', 'enhanced_for_statement']:
        dependencies = add_dependency(dependencies, root.start_point[0], root.end_point[0] + 1)
      elif root.type == 'if_statement':
        hasElse = False
        hasElif = False
        start = root.start_point[0]
        for idx, child in enumerate(root.children):
          # elif statement
          if child.type == 'else' and idx + 1 < len(root.children) and root.children[idx + 1].type == 'if_statement':
            hasElif = True
            dependencies = add_dependency(dependencies, start, child.start_point[0])
            start = child.start_point[0]
          elif child.type == 'else':
            hasElse = True
            dependencies = add_dependency(dependencies, start, child.start_point[0])
            dependencies = add_dependency(dependencies, child.start_point[0], root.end_point[0] + 1)
            break
        if not hasElse and not hasElif:
          dependencies = add_dependency(dependencies, root.start_point[0], root.end_point[0] + 1)

      if root.type in ['while_statement', 'for_statement', 'enhanced_for_statement']:
        dependency_next_instrs = list(filter(lambda x: x <= root.children[-1].end_point[0], instructions_code.keys()))
        if len(dependency_next_instrs) > 0:
          dependency_next_instr = max(dependency_next_instrs)
          dependencies = add_dependency(dependencies, dependency_next_instr, root.start_point[0])

      for child in root.children:
        edges += CFG_java(child, index_to_code,
                          instructions_code, dependencies)
      return edges

def CFG_c(root, index_to_code, instructions_code, dependencies):
    if root.type in string.punctuation:
      return []
    elif (len(root.children) == 0 or root.type == 'string') and root.type != 'comment' and root.type != '\n':
      return process_leaf_node(root, index_to_code, instructions_code, dependencies)
    else:
      edges = []
      if root.type in ['while_statement', 'for_statement', 'do_statement']:
        dependencies = add_dependency(dependencies, root.start_point[0], root.end_point[0] + 1)
      elif root.type == 'if_statement':
        hasElse = False
        hasElif = False
        start = root.start_point[0]
        for idx, child in enumerate(root.children):
          # elif statement
          if child.type == 'else' and idx + 1 < len(root.children) and root.children[idx + 1].type == 'if_statement':
            hasElif = True
            dependencies = add_dependency(dependencies, start, child.start_point[0])
            start = child.start_point[0]
          elif child.type == 'else':
            hasElse = True
            dependencies = add_dependency(dependencies, start, child.start_point[0])
            dependencies = add_dependency(dependencies, child.start_point[0], root.end_point[0] + 1)
            break
        if not hasElse and not hasElif:
          dependencies = add_dependency(dependencies, root.start_point[0], root.end_point[0] + 1)

      if root.type in ['while_statement', 'for_statement', 'do_statement']:
        dependency_next_instrs = list(filter(lambda x: x <= root.children[-1].end_point[0], instructions_code.keys()))
        if len(dependency_next_instrs) > 0:
          dependency_next_instr = max(dependency_next_instrs)
          dependencies = add_dependency(dependencies, dependency_next_instr, root.start_point[0])

      for child in root.children:
        edges += CFG_c(child, index_to_code,
                          instructions_code, dependencies)
      return edges

def CFG_python(root, index_to_code, instructions_code, dependencies):
  if root.type in string.punctuation:
    return []
  elif (len(root.children) == 0 or root.type == 'string') and root.type != 'comment' and root.type != '\n':
    return process_leaf_node(root, index_to_code, instructions_code, dependencies)
  else:
    edges = []
    if root.type in ['while_statement', 'for_statement', 'for_in_clause']:
      dependencies = add_dependency(dependencies, root.start_point[0], root.end_point[0] + 1)
    elif root.type == 'if_statement':
      hasElse = False
      hasElif = False
      start = root.start_point[0]
      for child in root.children:
        if child.type == 'elif_clause':
          hasElif = True
          dependencies = add_dependency(dependencies, start, child.start_point[0])
          start = child.start_point[0]
        elif child.type == 'else_clause':
          hasElse = True
          dependencies = add_dependency(dependencies, start, child.start_point[0])
          dependencies = add_dependency(dependencies, child.start_point[0], root.end_point[0] + 1)
          break
      if not hasElse and not hasElif:
        dependencies = add_dependency(dependencies, root.start_point[0], root.end_point[0] + 1)

    if root.type in ['while_statement', 'for_statement', 'for_in_clause']:
      dependency_next_instrs = list(filter(lambda x: x <= root.children[-1].end_point[0], instructions_code.keys()))
      if len(dependency_next_instrs) > 0:
        dependency_next_instr = max(dependency_next_instrs)
        dependencies = add_dependency(dependencies, dependency_next_instr, root.start_point[0])

    for child in root.children:
      edges += CFG_python(child, index_to_code,
                          instructions_code, dependencies)
    return edges


def CFG_cpp(root, index_to_code, instructions_code, dependencies):
  if root.type in string.punctuation:
    return []
  elif (len(root.children) == 0 or root.type == 'string') and root.type != 'comment' and root.type != '\n':
    return process_leaf_node(root, index_to_code, instructions_code, dependencies)
  else:
    edges = []
    if root.type in ['while_statement', 'for_range_loop', 'for_statement', 'do_statement']:
      dependencies = add_dependency(dependencies, root.start_point[0], root.end_point[0] + 1)
    elif root.type == 'if_statement':
      hasElse = False
      hasElif = False
      start = root.start_point[0]
      for idx, child in enumerate(root.children):
        # elif statement
        if child.type == 'else' and idx + 1 < len(root.children) and root.children[idx + 1].type == 'if_statement':
          hasElif = True
          dependencies = add_dependency(dependencies, start, child.start_point[0])
          start = child.start_point[0]
        elif child.type == 'else':
          hasElse = True
          dependencies = add_dependency(dependencies, start, child.start_point[0])
          dependencies = add_dependency(dependencies, child.start_point[0], root.end_point[0] + 1)
          break
      if not hasElse and not hasElif:
        dependencies = add_dependency(dependencies, root.start_point[0], root.end_point[0] + 1)

    if root.type in ['while_statement', 'for_range_loop','for_statement', 'do_statement']:
      dependency_next_instrs = list(filter(lambda x: x <= root.children[-1].end_point[0], instructions_code.keys()))
      if len(dependency_next_instrs) > 0:
        dependency_next_instr = max(dependency_next_instrs)
        dependencies = add_dependency(dependencies, dependency_next_instr, root.start_point[0])

    for child in root.children:
      edges += CFG_cpp(child, index_to_code,
                     instructions_code, dependencies)
    return edges