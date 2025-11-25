import re

def convert_spice_cir(input_file, output_file=None):
    """
    读取SPICE .cir文件，将节点编号替换为定义的别名
    
    参数:
        input_file: 输入的 .cir 文件路径
        output_file: 输出的文件路径(可选)，如果不指定则返回字符串
    
    返回:
        转换后的文件内容字符串
    """
    
    # 读取所有行
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # 第一步：解析节点定义
    node_map = {}  # {节点数字: 别名}
    
    for line in lines:
        stripped = line.strip()
        
        # 匹配定义行格式: * node 2    DP2_GND1
        # 严谨的匹配，避免误抓其他*开头的注释
        if re.match(r'^\*\s+node\s+\d+\s+\S+', stripped, re.IGNORECASE):
            parts = stripped.split()
            try:
                node_num = int(parts[2])  # 获取节点数字
                alias = parts[3]  # 获取别名
                node_map[node_num] = alias
                print(f"找到节点定义: node {node_num} -> {alias}")
            except (ValueError, IndexError):
                # 格式不匹配，跳过
                continue
    
    if not node_map:
        print("警告：未找到任何节点定义")
    
    # 第二步：处理电路描述行
    result_lines = []
    
    # 为安全替换，按节点数字长度降序排序（先替换长数字）
    # 例如：先替换节点10，再替换节点1，避免"10"被替换成"DP2_GND1 0"
    sorted_nodes = sorted(node_map.items(), key=lambda x: len(str(x[0])), reverse=True)
    
    for line in lines:
        # 如果是注释行（以*开头），保持原样
        if line.strip().startswith('*'):
            result_lines.append(line)
        else:
            # 电路描述行：替换节点编号
            new_line = line
            for node_num, alias in sorted_nodes:
                # 使用正则表达式精确匹配整个单词（前后是空格、换行或行首行尾）
                pattern = r'(?<=\s)' + re.escape(str(node_num)) + r'(?=\s)'
                # 处理行首和行尾的情况
                pattern = r'(^|\s)' + re.escape(str(node_num)) + r'($|\s)'
                replacement = r'\1' + alias + r'\2'
                new_line = re.sub(pattern, replacement, new_line)
            
            result_lines.append(new_line)
    
    # 合并结果
    output_content = ''.join(result_lines)
    
    # 如果指定输出文件，则写入
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(output_content)
        print(f"\n转换完成！结果已保存到: {output_file}")
        print(f"共替换了 {len(node_map)} 个节点定义")
    
    return output_content


# 使用示例
if __name__ == '__main__':
    # 示例1：转换文件
    convert_spice_cir('main_all_addPad.cir', 'main_all_addPad_converted.cir')
    
    # 示例2：获取转换结果（不保存文件）
    # result = convert_spice_cir('circuit.cir')
    # print(result)