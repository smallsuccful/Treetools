from pyvis.network import Network


#输出AST
def graph_by_neighbor_table(neighbor_table,id_to_code,id_to_type):
    net = Network('800px','1500px',directed=True)
    for i in neighbor_table:
        if i==1:
            net.add_node(i,label='node '+str(i),title='种类：'+str(id_to_type[i])+' 源码：'+str(id_to_code[i]),color='#00ff1e')
        else:
            net.add_node(i,label='node '+str(i),title='种类：'+str(id_to_type[i])+' 源码：'+str(id_to_code[i]))
        for j in neighbor_table[i]:
            net.add_node(j,label='node '+str(j),title='种类：'+str(id_to_type[j])+' 源码：'+str(id_to_code[j]))
            net.add_edge(i,j)
    #net.show_buttons(filter_=True)
    net.show('demo_AST.html')

#输出CFG
def CFG_print(father,block,true_number):
    net = Network('800px','1500px',directed=True)
    node_num = len(block)
    for i in range(node_num):
        block_source=""
        for x in block[i]:

            block_source += "\n"
            block_source+=x.text.decode('utf8')
        if -1 in father[i]:
            net.add_node(i, label='node ' + str(i) + "\n源码 " + block_source, title="源码 " + block_source,color='green')
        elif -2 in father[i]:
            net.add_node(i,label='node '+str(i)+"\n源码 "+block_source,title="源码 "+block_source,color='orange')
        else:
            net.add_node(i,label='node '+str(i)+"\n源码 "+block_source,title="源码 "+block_source)
    for i in father:
        for j in father[i]:
            if i in net.node_ids and j in net.node_ids:#是否存在
                if j!=-1 and j!=-2:
                    if i in true_number:
                        net.add_edge(j,i,color='red')
                    else:
                        net.add_edge(j,i)

    net.show("demo_CFG.html")

