# -*- coding: utf-8 -*-
"""
Module lấy thông tin truyện tự động từ SangTacViet (STV Info Fetcher)
AudioYT Studio
Học tập từ logic của toolcaotruyenSTV:
- Kết nối trực tiếp qua IP máy chủ SangTacViet (103.82.20.93) để vượt chặn DNS nhà mạng VN
- Bóc tách thẻ Meta OpenGraph và script bookinfo để lấy:
  + Tác giả tiếng Việt & tiếng Trung
  + Tên gốc tiếng Trung (bookinfo.name)
  + Trạng thái truyện (og:novel:status)
  + Thể loại (og:novel:category)
  + Tóm tắt truyện (og:description)
- Hỗ trợ tìm kiếm tự động qua API /io/searchtp/searchBooks khi truyện chưa có link nguồn.
"""

import os
import sys
import re
import json
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import urllib3
from bs4 import BeautifulSoup

urllib3.disable_warnings()

STV_IP = "103.82.20.93"
STV_HOST = "sangtacviet.pro"
STV_CACHE_FILE = os.path.join(os.path.dirname(__file__), "scratch", "stv_cache.json")

def load_stv_cache():
    if os.path.exists(STV_CACHE_FILE):
        try:
            with open(STV_CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_stv_cache(cache):
    try:
        os.makedirs(os.path.dirname(STV_CACHE_FILE), exist_ok=True)
        with open(STV_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

HEADERS = {
    'Host': STV_HOST,
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'vi,en-US;q=0.9,en;q=0.8',
}

def clean_title_for_search(title):
    if not title: return ""
    # Gỡ các tiền tố
    s = re.sub(r'^[\[(]?(?:hoàn\s*thành|đang\s*ra|tạm\s*ngưng|chưa\s*rõ)[\])]?\s*[-|:]\s*', '', title, flags=re.I)
    s = re.sub(r'^[\[(]?(?:full|lấp\s*hố)[\])]?\s*[-|:]\s*', '', s, flags=re.I)
    s = re.sub(r'\s*\(\s*(?:cả\s*bộ|full|lấp\s*hố)[^)]*\)', '', s, flags=re.I)
    return s.strip()

def fetch_stv_by_url(url, session=None):
    if not url: return None
    s = session or requests.Session()
    path = url.replace('https://sangtacviet.pro', '').replace('http://sangtacviet.pro', '')
    path = path.replace('https://sangtacviet.vip', '').replace('http://sangtacviet.vip', '')
    if not path.startswith('/'):
        path = '/' + path
    req_url = f"https://{STV_IP}{path}"

    try:
        resp = s.get(req_url, headers=HEADERS, verify=False, timeout=9)
        resp.encoding = 'utf-8'
        if resp.status_code != 200:
            return None

        soup = BeautifulSoup(resp.text, 'html.parser')

        # 1. Author
        m_author = soup.find('meta', {'property': 'og:novel:author'}) or soup.find('meta', {'name': 'og:novel:author'})
        author = m_author['content'].strip() if m_author else ''

        # 2. Status
        m_st = soup.find('meta', {'property': 'og:novel:status'}) or soup.find('meta', {'name': 'og:novel:status'})
        status = m_st['content'].strip() if m_st else ''
        if status.lower() in ['còn tiếp', 'đang ra', 'tiếp tục']:
            status_clean = 'Đang ra'
        elif status.lower() in ['hoàn thành', 'đã hoàn thành', 'toàn bản']:
            status_clean = 'Hoàn thành'
        else:
            status_clean = status

        # 3. Category
        m_cat = soup.find('meta', {'property': 'og:novel:category'}) or soup.find('meta', {'name': 'og:novel:category'})
        category = m_cat['content'].strip() if m_cat else ''

        # 4. Description
        m_desc = soup.find('meta', {'property': 'og:description'}) or soup.find('meta', {'name': 'description'})
        desc = m_desc['content'].strip() if m_desc else ''

        # 5. Chinese title & author from script
        cn_title = ''
        cn_author = ''
        m_bi = re.search(r'var\s+bookinfo\s*=\s*(\{.*?\});', resp.text)
        if m_bi:
            try:
                bi = json.loads(m_bi.group(1))
                cn_title = bi.get('name', '').strip()
                cn_author = bi.get('author', '').strip()
            except Exception:
                pass

        return {
            'author': author or cn_author,
            'cn_title': cn_title,
            'cn_author': cn_author,
            'status': status_clean,
            'category': category,
            'description': desc,
            'source_link': url
        }
    except Exception:
        return None

def search_stv_by_title(title, session=None):
    clean_t = clean_title_for_search(title)
    if not clean_t: return None
    s = session or requests.Session()

    q = urllib.parse.quote(clean_t)
    url = f"https://{STV_IP}/io/searchtp/searchBooks?findinname={q}"
    post_headers = dict(HEADERS)
    post_headers['X-Requested-With'] = 'XMLHttpRequest'
    post_headers['Content-Type'] = 'application/x-www-form-urlencoded'

    try:
        resp = s.post(url, data='ignores=', headers=post_headers, verify=False, timeout=9)
        resp.encoding = 'utf-8'
        if resp.status_code != 200:
            return None

        soup = BeautifulSoup(resp.text, 'html.parser')
        book_links = soup.find_all('a', class_='booksearch')
        if not book_links:
            # Thử tìm theo 4-5 từ đầu nếu tên quá dài
            words = clean_t.split()
            if len(words) > 4:
                short_q = urllib.parse.quote(' '.join(words[:4]))
                short_url = f"https://{STV_IP}/io/searchtp/searchBooks?findinname={short_q}"
                resp2 = s.post(short_url, data='ignores=', headers=post_headers, verify=False, timeout=9)
                resp2.encoding = 'utf-8'
                soup2 = BeautifulSoup(resp2.text, 'html.parser')
                book_links = soup2.find_all('a', class_='booksearch')

        if book_links:
            first_a = book_links[0]
            href = first_a.get('href')
            if href:
                full_url = f"https://{STV_HOST}{href}"
                details = fetch_stv_by_url(full_url, session=s)
                if details:
                    return details
    except Exception:
        pass
    return None

def get_novel_info_stv(url=None, title=None, session=None, cache=None):
    """
    Hàm tổng hợp: ưu tiên lấy theo URL, nếu không có URL hoặc thất bại thì tìm kiếm theo Tên truyện.
    Tự động đọc/ghi bộ đệm (cache) để tránh gọi lặp lại.
    """
    key = url or title
    if cache is not None and key in cache:
        return cache[key]

    s = session or requests.Session()
    res = None
    if url and ('sangtacviet' in url or url.startswith('/truyen/')):
        res = fetch_stv_by_url(url, session=s)
        if not (res and (res.get('author') or res.get('cn_title'))):
            res = None

    if not res and title:
        res = search_stv_by_title(title, session=s)

    if res and cache is not None and key:
        cache[key] = res

    return res

def batch_update_stories_from_stv(stories, progress_callback=None, max_workers=8):
    """
    Cập nhật hàng loạt danh sách truyện từ SangTacViet.
    Chỉ tác động lên các truyện chưa có tác giả hoặc chưa có tên tiếng Trung.
    """
    cache = load_stv_cache()
    session = requests.Session()
    total = len(stories)
    updated_count = 0

    to_process = []
    for idx, story in enumerate(stories):
        need_info = not story.get('author') or not story.get('cn_title') or not story.get('source_link')
        if need_info:
            to_process.append((idx, story))

    def worker(item):
        idx, story = item
        url = story.get('source_link', '')
        title = story.get('title', '')
        info = get_novel_info_stv(url=url, title=title, session=session, cache=cache)
        return idx, story, info

    completed = 0
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(worker, item) for item in to_process]
        for fut in as_completed(futures):
            completed += 1
            idx, story, info = fut.result()
            if info:
                if not story.get('author') and info.get('author'):
                    story['author'] = info['author']
                if not story.get('cn_title') and info.get('cn_title'):
                    story['cn_title'] = info['cn_title']
                if not story.get('source_link') and info.get('source_link'):
                    story['source_link'] = info['source_link']
                updated_count += 1

            if progress_callback:
                pct = int((completed / max(len(to_process), 1)) * 100)
                progress_callback(pct, f"Đang lấy thông tin STV: {completed}/{len(to_process)} ({story.get('title')[:25]}...)")

    save_stv_cache(cache)
    return stories, updated_count
