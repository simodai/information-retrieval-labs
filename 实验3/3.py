import os

def load_dict(dict_path):
    """
    根据 Dict.txt 格式加载词典
    第一行: 词总数 \t 最大词长
    后续行: 词汇
    """
    word_dict = set()
    max_len = 0
    with open(dict_path, 'r', encoding='utf-8', errors='ignore') as f:
        # 读取第一行获取元数据
        header = f.readline().strip().split()
        if header:
            max_len = int(header[1])
        
        # 加载词汇
        for line in f:
            word = line.strip()
            if word:
                word_dict.add(word)
    return word_dict, max_len

def forward_maximum_match(sentence, word_dict, max_len):
    """
    前向最大匹配算法 (FMM)
    """
    result = []
    i = 0
    while i < len(sentence):
        matched = False
        # 从最大长度开始尝试匹配
        for length in range(max_len, 1, -1):
            chunk = sentence[i : i + length]
            if chunk in word_dict:
                result.append(chunk)
                i += length
                matched = True
                break
        
        # 如果未匹配到词典中的词，则切分为单字
        if not matched:
            result.append(sentence[i])
            i += 1
    return result

def get_word_intervals(word_list):
    """
    将分词后的列表转换为位置区间 (start, end)，用于精准比对
    """
    intervals = []
    start = 0
    for word in word_list:
        intervals.append((start, start + len(word)))
        start += len(word)
    return intervals

def main():
    # 配置文件名
    dict_file = 'Dict.txt'
    input_file = 'Sentence.txt'
    gold_file = 'Answer.txt'
    output_file = 'corpus.out.txt'

    # 1. 加载资源
    word_dict, max_len = load_dict(dict_file)
    
    # 2. 进行分词并计算评估指标
    total_correct = 0  # 正确识别的词数
    total_out = 0      # 识别出的总体个数 (B)
    total_ans = 0      # 测试集中的总体个数 (A)
    
    with open(input_file, 'r', encoding='utf-8', errors='ignore') as fs, \
         open(gold_file, 'r', encoding='utf-8', errors='ignore') as fa, \
         open(output_file, 'w', encoding='utf-8') as fo:
        
        line_num = 1
        for s_line, a_line in zip(fs, fa):
            sentence = s_line.strip()
            if not sentence:
                continue
            
            # 执行分词
            seg_words = forward_maximum_match(sentence, word_dict, max_len)
            # 获取标准答案中的词
            ans_words = a_line.strip().split()
            
            # 将分词结果写入文件 (带行号)
            fo.write(f"{line_num} {' '.join(seg_words)}\n")
            
            # 评估比对：将分词结果转换为位置区间
            seg_intervals = get_word_intervals(seg_words)
            ans_intervals = get_word_intervals(ans_words)
            
            # 计算正确识别的词（位置和内容完全一致的集合交集）
            correct_set = set(seg_intervals) & set(ans_intervals)
            
            total_correct += len(correct_set)
            total_out += len(seg_intervals)
            total_ans += len(ans_intervals)
            
            line_num += 1

    # 3. 计算 P, R, F 指标
    precision = total_correct / total_out if total_out > 0 else 0
    recall = total_correct / total_ans if total_ans > 0 else 0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    # 4. 按照老师给出的格式打印结果
    print("*正确实验结果")
    print(f"**正确识别的词数：{total_correct}")
    print(f"**识别出的总体个数：{total_out}")
    print(f"**测试集中的总体个数：{total_ans}")
    print(f"**正确率：{precision:.5f}")
    print(f"**召回率：{recall:.5f}")
    print(f"**F值：{f1:.5f}")

if __name__ == "__main__":
    main()