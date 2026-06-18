import re
import os
import html
from bs4 import BeautifulSoup, Comment

def clean_only_text(html_content):
    """仅保留正文的清洗函数（基于 BeautifulSoup）"""
    soup = BeautifulSoup(html_content, "html.parser")

    # 1. 移除脚本和样式
    for tag in soup(["script", "style"]):
        tag.decompose()

    # 2. 移除 HTML 注释
    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()

    # 3. 提取纯文本并还原实体（如 &nbsp;）
    text = soup.get_text(separator="\n")
    text = html.unescape(text)
    text = text.replace('\xa0', ' ')

    # 4. 规范化空白字符
    text = re.sub(r'[ \t]+', ' ', text) # 合并空格
    text = re.sub(r'\n\s*\n+', '\n', text) # 合并空行
    return text.strip()

def batch_process():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_path = os.path.join(base_dir, 'Ir-2022-spring-all-html')  # 存放1000个HTML的目录
    output_path = os.path.join(base_dir, 'result_1000')  # 存放结果的目录

    if not os.path.exists(output_path):
        os.makedirs(output_path)

    count = 0
    for filename in sorted(os.listdir(input_path)):
        if filename.endswith(".html"):
            # 统一按 utf-8 读取，无法解码的字符直接忽略
            with open(os.path.join(input_path, filename), 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # 提取并保存
            pure_text = clean_only_text(content)

            output_filename = filename.replace('.html', '.txt')
            with open(os.path.join(output_path, output_filename), 'w', encoding='utf-8') as f:
                f.write(pure_text)

            count += 1
            if count % 100 == 0:
                print(f"已处理 {count} / 1000 个文件...")

    print(f"实战作业完成！共处理 {count} 个文件。")

if __name__ == "__main__":
    batch_process()