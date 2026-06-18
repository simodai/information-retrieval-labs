import os

def word_count_task():
    input_file = 'sample-en.txt'
    index_file = 'dict.index'
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"错误: 找不到文件 {input_file}")
        return

    # 1. 读取并统计单词
    word_counts = {}
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read().lower() # 全部转为小写
        # split() 默认处理连续空白符 
        words = content.split() 
        
        for word in words:
            word_counts[word] = word_counts.get(word, 0) + 1

    # 2. 写入词典文件 dict.index 
    with open(index_file, 'w', encoding='utf-8') as f:
        for word, count in word_counts.items():
            # 格式: 词条\t频次 
            f.write(f"{word}\t{count}\n")

    # 3. 交互式查询 
    while True:
        user_input = input("请输入要查询的单词 (输入 ### 退出): ").strip().lower()
        
        if user_input == '###': # 退出条件 
            break
            
        # 输出该单词的次数，若不存在则输出 0 
        count = word_counts.get(user_input, 0)
        print(count)

if __name__ == "__main__":
    word_count_task()