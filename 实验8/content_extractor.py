import sys
import os
sys.stdout.reconfigure(encoding='utf-8')

import re
import html as html_module
from bs4 import BeautifulSoup, Comment

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

HTML_DIR = os.path.join(BASE_DIR, "html_pages")
TEXT_DIR = os.path.join(BASE_DIR, "text_pages")


def extract_plain_text(html_content):
    soup = BeautifulSoup(html_content, "html.parser")

    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""

    for tag in soup(["script", "style", "noscript", "meta", "link"]):
        tag.decompose()

    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()

    text = soup.get_text(separator="\n")
    text = html_module.unescape(text)
    text = text.replace("\xa0", " ")

    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n+', '\n', text)
    text = text.strip()

    return title, text


def save_text(filename, title, text):
    output_name = filename
    for ext in [".html", ".htm"]:
        if output_name.lower().endswith(ext):
            output_name = output_name[:-len(ext)] + ".txt"
            break
    if not output_name.endswith(".txt"):
        output_name += ".txt"

    filepath = os.path.join(TEXT_DIR, output_name)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"title: {title}\n")
        f.write("-" * 50 + "\n")
        f.write(text)
    return filepath


def batch_extract():
    os.makedirs(TEXT_DIR, exist_ok=True)

    if not os.path.exists(HTML_DIR):
        print(f"HTML目录不存在: {HTML_DIR}")
        return {}

    files = sorted([
        f for f in os.listdir(HTML_DIR)
        if f.lower().endswith((".html", ".htm"))
    ])

    if not files:
        print("HTML目录中没有找到HTML文件")
        return {}

    title_map = {}
    for i, filename in enumerate(files):
        filepath = os.path.join(HTML_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except Exception as e:
            print(f"读取文件 {filename} 失败: {e}")
            continue

        try:
            title, text = extract_plain_text(content)
        except Exception as e:
            print(f"提取正文 {filename} 失败: {e}")
            continue

        save_text(filename, title, text)
        title_map[filename] = title if title else filename
        if (i + 1) % 50 == 0 or i == len(files) - 1:
            print(f"已处理 {i + 1}/{len(files)} 个文件")

    return title_map


def main():
    print("开始提取网页正文...")
    print(f"源目录: {HTML_DIR}")
    print(f"输出目录: {TEXT_DIR}")
    title_map = batch_extract()
    print(f"正文提取完成！共处理 {len(title_map)} 个文件")
    return title_map


if __name__ == "__main__":
    main()
