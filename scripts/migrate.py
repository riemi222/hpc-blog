# -*- coding: utf-8 -*-
"""一次性搬遷：把舊的單頁 blog.html / blog-en.html 拆成 content/<lang>/<anchor>.html，
並把頁首、頁尾、樣式存成 partials/ 與 assets/blog.css，給 build.py 使用。"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blogcore import ROOT, LANGS, extract, write_source

def main():
    os.makedirs(os.path.join(ROOT, 'partials'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'assets'), exist_ok=True)
    report = {}
    for lang, fname in LANGS.items():
        src = open(os.path.join(ROOT, fname), encoding='utf-8').read()
        # 樣式 → assets/blog.css（中文版為主，英文差異用 html[lang="en"] 覆蓋）
        css = re.search(r'<style>(.*?)</style>', src, re.S).group(1)
        if lang == 'zh':
            open(os.path.join(ROOT, 'assets', 'blog.css'), 'w', encoding='utf-8').write(css.strip() + '\n')
        else:
            zh_css = open(os.path.join(ROOT, 'assets', 'blog.css'), encoding='utf-8').read()
            zl, el = zh_css.splitlines(), css.strip().splitlines()
            extra = [l.strip() for l in el if l.strip() and l.strip() not in [z.strip() for z in zl]]
            # 多行規則裡的單行差異（搜尋框字型）→ 補上選擇器
            extra = [('.blog-search__input{ ' + l + ' }') if not l.startswith('.') and '{' not in l else l for l in extra]
            # 只覆蓋字型（避免英文版的高優先權規則蓋掉 display 等狀態樣式）
            extra = [re.sub(r'\{.*\}', '{ ' + re.search(r'font-family:[^;]+;', l).group(0) + ' }', l) for l in extra if 'font-family' in l]
            if extra:
                over = '\n/* English pages */\n' + '\n'.join('html[lang="en"] ' + l if l.startswith('.') else l for l in extra) + '\n'
                open(os.path.join(ROOT, 'assets', 'blog.css'), 'a', encoding='utf-8').write(over)
        # 版型：<head> 裡的追蹤碼、導覽列、列表頁頁首、頁尾
        head = src[src.find('<head>') + 6:src.find('</head>')]
        tracking = head[head.find('</style>') + 8:].strip()
        body = src[src.find('<body>') + 6:]
        nav = re.search(r'<nav>.*?</nav>', body, re.S).group(0)
        list_head = body[body.find('</nav>') + 6:body.find('<div class="blog-grid" id="blogGrid">')].strip()
        footer = re.search(r'<footer>.*?</footer>', body, re.S).group(0)
        script = body[body.find('</footer>') + 9:body.rfind('</body>')].strip()
        for name, val in [('tracking', tracking), ('nav-' + lang, nav), ('list-head-' + lang, list_head),
                          ('footer-' + lang, footer), ('list-script-' + lang, script)]:
            if name == 'tracking' and lang == 'en':
                continue
            open(os.path.join(ROOT, 'partials', name + '.html'), 'w', encoding='utf-8').write(val + '\n')
        posts = extract(lang, src, fname)
        for p in posts:
            write_source(lang, p)
        report[lang] = (len(posts), src.count('<article class="full-post"'), [p['anchor'] for p in posts if not p['meta']['date']])
    for lang, (n, total, nodate) in report.items():
        print(f'{lang}: 拆出 {n}/{total} 篇；沒有日期：{nodate or "無"}')

if __name__ == '__main__':
    main()
