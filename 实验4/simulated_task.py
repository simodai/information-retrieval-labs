import re
import os
from urllib.request import Request, urlopen
# 1.html
# 2.html
# http://hlt.suda.edu.cn/~zhli/cn.html
# http://hlt.suda.edu.cn/~zhli/en.html
# 输出：对应的文本内容和链接

URL_INPUTS = [
    "http://hlt.suda.edu.cn/~zhli/cn.html",
    "http://hlt.suda.edu.cn/~zhli/en.html",
]

def extract_web_info(html_content):
    # 1. 提取标题 <title>
    title_match = re.search(r'<title>(.*?)</title>', html_content, re.S | re.I)
    title = title_match.group(1).strip() if title_match else "No Title"

    # 2. 提取超链接和锚文本 <a href="...">text</a>
    # 匹配 (URL, 锚文本)
    links = re.findall(r'<a[^>]+href=["\'](.*?)["\'][^>]*>(.*?)</a>', html_content, re.S | re.I)
    
    # 3. 提取纯文本正文
    # a. 先剔除脚本 <script>...</script> 和样式 <style>...</style>
    clean_html = re.sub(r'<(script|style).*?>.*?</\1>', '', html_content, flags=re.S | re.I)
    # b. 剔除注释 clean_html = re.sub(r'', '', clean_html, flags=re.S)
    # c. 剔除所有 HTML 标签 <...>
    pure_text = re.sub(r'<.*?>', '', clean_html, flags=re.S)
    # d. 清洗多余空格和空行
    pure_text = re.sub(r'\s+', '\n', pure_text).strip()

    return title, pure_text, links


def fetch_html_from_url(url):
    req = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        },
    )
    with urlopen(req, timeout=15) as resp:
        raw = resp.read()
        content_type = resp.headers.get("Content-Type", "")

    charset_match = re.search(r"charset=([\w\-]+)", content_type, re.I)
    encoding = charset_match.group(1) if charset_match else "utf-8"
    return raw.decode(encoding, errors="ignore")


def write_result(output_file, title, text, links):
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(f"【网页标题】: {title}\n\n")
        f.write(f"【网页正文】:\n{text}\n\n")
        f.write("【超链接列表】:\n")
        for link_url, anchor_text in links:
            # 去除锚文本中的标签
            clean_anchor = re.sub(r'<.*?>', '', anchor_text).strip()
            f.write(f"文本: {clean_anchor}  链接: {link_url}\n")

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_dir = os.path.join(base_dir, 'Ir-2022-spring-example-html')  # 模拟作业输入文件夹
    output_dir = os.path.join(base_dir, 'output_sim')  # 模拟作业输出文件夹

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 1) 处理本地 HTML 文件（如果目录存在）
    if os.path.exists(input_dir):
        for filename in sorted(os.listdir(input_dir)):
            if filename.lower().endswith('.html'):
                with open(os.path.join(input_dir, filename), 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    title, text, links = extract_web_info(content)

                output_file = os.path.join(output_dir, filename.replace('.html', '.txt'))
                write_result(output_file, title, text, links)
                print(f"模拟文件 {filename} 处理完成。")
    else:
        print(f"提示：本地输入目录不存在，跳过本地文件处理: {input_dir}")

    # 2) 处理网络 URL
    for url in URL_INPUTS:
        try:
            html = fetch_html_from_url(url)
            title, text, links = extract_web_info(html)
            safe_name = re.sub(r'[^0-9a-zA-Z_-]+', '_', url).strip('_')
            output_file = os.path.join(output_dir, f"{safe_name}.txt")
            write_result(output_file, title, text, links)
            print(f"网址 {url} 处理完成。")
        except Exception as e:
            print(f"网址 {url} 处理失败: {e}")

if __name__ == "__main__":
    main()