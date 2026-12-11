#!/usr/bin/env python3
import urllib.request
import urllib.parse
from html.parser import HTMLParser
import json
import re
import argparse
import pathlib
import sys
import subprocess
import time

# --- Cấu hình mặc định ---
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"

class DDGParser(HTMLParser):
    """Parser để trích xuất kết quả tìm kiếm từ DuckDuckGo Lite."""
    def __init__(self):
        super().__init__()
        self.results = []
        self.current_result = {}
        self.in_link = False
        self.in_snippet = False
        self.capture_text = False

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        # Link kết quả thường nằm trong class 'result-link'
        if tag == 'a' and 'result-link' in attrs_dict.get('class', ''):
            self.current_result = {'url': attrs_dict.get('href')}
            self.in_link = True
        # Snippet thường nằm trong class 'result-snippet'
        elif tag == 'td' and 'result-snippet' in attrs_dict.get('class', ''):
            self.in_snippet = True
            self.current_result['snippet'] = ""

    def handle_data(self, data):
        if self.in_link:
            self.current_result['title'] = data.strip()
        elif self.in_snippet:
            self.current_result['snippet'] += data.strip()

    def handle_endtag(self, tag):
        if tag == 'a' and self.in_link:
            self.in_link = False
        elif tag == 'td' and self.in_snippet:
            self.results.append(self.current_result)
            self.in_snippet = False

class ContentExtractor(HTMLParser):
    """Parser để trích xuất văn bản thuần túy từ HTML, loại bỏ rác."""
    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.ignore_tags = {'script', 'style', 'nav', 'footer', 'header', 'aside', 'form'}
        self.current_ignore_stack = []
        self.title = ""
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in self.ignore_tags:
            self.current_ignore_stack.append(tag)
        if tag == 'title':
            self.in_title = True

    def handle_endtag(self, tag):
        if self.current_ignore_stack and tag == self.current_ignore_stack[-1]:
            self.current_ignore_stack.pop()
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if not self.current_ignore_stack:
            clean_data = data.strip()
            if clean_data:
                if self.in_title:
                    self.title = clean_data
                else:
                    self.text_parts.append(clean_data)

    def get_content(self):
        return "\n".join(self.text_parts)

def search_multi_engine(query, max_results=5):
    """Tìm kiếm qua DuckDuckGo Lite."""
    print(f"[*] Đang tìm kiếm: {query}")
    url = "https://lite.duckduckgo.com/lite/"
    data = urllib.parse.urlencode({'q': query}).encode('utf-8')
    
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('User-Agent', USER_AGENT)
    req.add_header('Content-Type', 'application/x-www-form-urlencoded')

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            html_content = response.read().decode('utf-8')
            parser = DDGParser()
            parser.feed(html_content)
            return parser.results[:max_results]
    except Exception as e:
        print(f"[!] Lỗi tìm kiếm: {e}")
        return []

def fetch_page_content(url):
    """Tải và làm sạch nội dung trang web."""
    print(f"[*] Đang đọc: {url}")
    try:
        req = urllib.request.Request(url)
        req.add_header('User-Agent', USER_AGENT)
        with urllib.request.urlopen(req, timeout=15) as response:
            charset = response.info().get_content_charset() or 'utf-8'
            html_data = response.read().decode(charset, errors='ignore')
            
            parser = ContentExtractor()
            parser.feed(html_data)
            return {
                'url': url,
                'title': parser.title or url,
                'content': parser.get_content()[:10000] # Giới hạn độ dài để tránh quá tải LLM
            }
    except Exception as e:
        print(f"[!] Không thể truy cập {url}: {e}")
        return None

def synthesize_report(query, web_data, out_path, tier="bulk", model=None):
    """Gọi gemini_offloader.py để tổng hợp báo cáo."""
    print(f"[*] Đang tổng hợp báo cáo chuyên sâu qua Tier '{tier}'...")
    
    # Chuẩn bị dữ liệu đầu vào cho LLM
    context = ""
    for idx, item in enumerate(web_data):
        context += f"--- NGUỒN {idx+1}: {item['title']} ({item['url']}) ---\n"
        context += f"{item['content']}\n\n"

    prompt = f"""
Bạn là chuyên gia phân tích dữ liệu web cao cấp. Hãy viết một báo cáo nghiên cứu chuyên sâu bằng tiếng Việt về chủ đề: "{query}"
Dựa trên các dữ liệu thô từ internet dưới đây:

{context}

Yêu cầu báo cáo định dạng Markdown chuyên nghiệp:
# BÁO CÁO NGHIÊN CỨU & ĐỐI CHIẾU DỮ LIỆU: {query.upper()}
1. **Tóm Tắt Điều Hành (Executive Summary)**: Tổng quan ngắn gọn, súc tích.
2. **Dữ Liệu & Sự Thật Then Chốt (Key Findings & Metrics)**: Bảng biểu so sánh, con số cụ thể, sự kiện chính.
3. **Phân Tích Chuyên Sâu (Deep Analysis)**: Đánh giá chi tiết, phân tích đa chiều.
4. **Nguồn Tham Khảo (Citations)**: Liệt kê danh sách các liên kết URL kèm tiêu đề.
"""

    offloader_path = pathlib.Path(__file__).parent / "gemini_offloader.py"
    cmd = [sys.executable, str(offloader_path), "--prompt", prompt, "--out", str(out_path)]
    if model:
        cmd.extend(["--model", model])
    else:
        cmd.extend(["--tier", tier])

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        if res.returncode == 0:
            print(f"[+] ✅ Báo cáo đã được lưu tại: {out_path}")
        else:
            print(f"[!] Lỗi từ gemini_offloader: {res.stderr}")
    except Exception as e:
        print(f"[!] Lỗi khi gọi gemini_offloader: {e}")

def main():
    parser = argparse.ArgumentParser(description="Web Researcher CLI - Công cụ nghiên cứu đa nguồn")
    parser.add_argument("-q", "--query", required=True, help="Truy vấn tìm kiếm")
    parser.add_argument("-o", "--out", default="research_report.md", help="Đường dẫn file đầu ra (Markdown)")
    parser.add_argument("-n", "--max-pages", type=int, default=5, help="Số lượng trang web tối đa để phân tích")
    parser.add_argument("--tier", default="bulk", help="Tier xử lý (mặc định: bulk, tùy chọn: hydrogen, deep, standard, ultra)")
    parser.add_argument("--model", default=None, help="Model AI chỉ định (mặc định None)")

    args = parser.parse_args()

    # 1. Tìm kiếm
    search_results = search_multi_engine(args.query, max_results=args.max_pages)
    if not search_results:
        print("[!] Không tìm thấy kết quả nào.")
        return

    # 2. Thu thập nội dung
    web_data = []
    for res in search_results:
        content = fetch_page_content(res['url'])
        if content and len(content['content']) > 200:
            web_data.append(content)
        time.sleep(1) # Tránh bị chặn (rate limiting)

    if not web_data:
        print("[!] Không thể trích xuất nội dung từ bất kỳ nguồn nào.")
        return

    # 3. Tổng hợp báo cáo
    synthesize_report(args.query, web_data, args.out, tier=args.tier, model=args.model)

if __name__ == "__main__":
    main()