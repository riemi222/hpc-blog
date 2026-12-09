# -*- coding: utf-8 -*-
"""從 content/ 產生：每篇獨立頁（根目錄）、列表頁 blog.html / blog-en.html、
旭川滑雪攻略頁 asahikawa-ski-articles(-en).html（依 content/topics-queue.md）、sitemap.xml。可重複執行。

如果列表頁裡出現舊格式的整篇文章（<article class="full-post" ...>，例如自動發文機器人直接加進去的），
會先把它收進 content/<lang>/ 再重新產生，所以舊的發文方式也不會遺失文章。
"""
import glob, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blogcore import ROOT, LANGS, extract, write_source, read_source

SITE = 'https://blog.yukiway.com'
BRAND = 'Hokkaido Powder Club'
HTML_LANG = {'zh': 'zh-Hant', 'en': 'en'}
OG_LOCALE = {'zh': 'zh_TW', 'en': 'en_US'}
LIST_META = {
    'zh': ('部落格 | Hokkaido Powder Club', '機場接送、滑雪教練與訓練營、雪具保養倉儲等實用內容，持續更新。'),
    'en': ('Blog | Hokkaido Powder Club', 'Airport transfers, ski instructors & training camps, gear care & storage — updated regularly.'),
}
T = {
    'zh': {'back': '← 回文章列表', 'related': '延伸閱讀', 'read': '閱讀全文 →'},
    'en': {'back': '← Back to all posts', 'related': 'Related reading', 'read': 'Read more →'},
}
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&family=Noto+Sans+TC:wght@300;400;500;700;900&display=swap" rel="stylesheet">'


def part(name):
    return open(os.path.join(ROOT, 'partials', name + '.html'), encoding='utf-8').read().strip()


def esc(s):
    return html.escape(s or '', quote=True)


def base(anchor):
    return re.sub(r'-(zh|en)$', '', anchor)


def ingest():
    """列表頁裡的整篇文章 → content/（已有來源檔的不覆蓋）"""
    added = []
    for lang, fname in LANGS.items():
        p = os.path.join(ROOT, fname)
        if not os.path.exists(p):
            continue
        src = open(p, encoding='utf-8').read()
        if '<article class="full-post"' not in src:
            continue
        for post in extract(lang, src, fname):
            if not os.path.exists(os.path.join(ROOT, 'content', lang, post['anchor'] + '.html')):
                write_source(lang, post)
                added.append(f"{lang}/{post['anchor']}")
    return added


def load():
    posts = {}
    for lang in LANGS:
        posts[lang] = []
        for f in sorted(glob.glob(os.path.join(ROOT, 'content', lang, '*.html'))):
            meta, body = read_source(f)
            anchor = os.path.splitext(os.path.basename(f))[0]
            posts[lang].append({'anchor': anchor, 'meta': meta, 'body': body, 'lang': lang})
    # 檔名：跟另一個語言同 id 的加上 -zh／-en，避免撞名
    ids = {lang: {p['anchor'] for p in posts[lang]} for lang in LANGS}
    for lang in LANGS:
        other = ids['en' if lang == 'zh' else 'zh']
        for p in posts[lang]:
            a = p['anchor']
            p['slug'] = a + '-' + lang if a in other and not a.endswith('-' + lang) else a
    slugs = [p['slug'] for lang in LANGS for p in posts[lang]]
    dup = {s for s in slugs if slugs.count(s) > 1}
    if dup:
        sys.exit('檔名重複：' + ', '.join(sorted(dup)))
    # 中英成對：去掉 -zh／-en 後相同
    by_base = {lang: {base(p['anchor']): p for p in posts[lang]} for lang in LANGS}
    for lang in LANGS:
        other = 'en' if lang == 'zh' else 'zh'
        for p in posts[lang]:
            p['pair'] = by_base[other].get(base(p['anchor']))
        posts[lang].sort(key=lambda p: (p['meta'].get('date', ''), p['anchor']), reverse=True)
    return posts


def fix_links(body, lang, maps):
    """文章內連到舊 #anchor 的連結 → 獨立頁"""
    def same(m):
        a = m.group(1)
        return f'href="{maps[lang][a]}.html"' if a in maps[lang] else m.group(0)
    body = re.sub(r'href="#([^"]+)"', same, body)

    def cross(m):
        lg = 'en' if m.group(1) == 'blog-en.html' else 'zh'
        a = m.group(2)
        return f'href="{maps[lg][a]}.html"' if a in maps[lg] else m.group(0)
    return re.sub(r'href="(?:https?://blog\.yukiway\.com/)?(blog(?:-en)?\.html)#([^"]+)"', cross, body)


def head_common(lang, title, desc, url, og_type, alternates, extra=''):
    alt = ''.join(f'\n<link rel="alternate" hreflang="{h}" href="{u}">' for h, u in alternates)
    return f'''<!DOCTYPE html>
<html lang="{HTML_LANG[lang]}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">{alt}
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:locale" content="{OG_LOCALE[lang]}">{extra}
{FONTS}
<link rel="stylesheet" href="assets/blog.css">
{part('tracking')}
</head>
<body>

{part('nav-' + lang)}
'''


def post_page(p, posts, maps):
    lang, m = p['lang'], p['meta']
    url = f"{SITE}/{p['slug']}.html"
    title = f"{m.get('title', p['anchor'])}｜{BRAND}"
    alternates = []
    if p['pair']:
        zh = p if lang == 'zh' else p['pair']
        en = p if lang == 'en' else p['pair']
        alternates = [('zh-Hant', f"{SITE}/{zh['slug']}.html"), ('en', f"{SITE}/{en['slug']}.html"),
                      ('x-default', f"{SITE}/{zh['slug']}.html")]
    ld = {
        '@context': 'https://schema.org', '@type': 'Article',
        'headline': m.get('title', ''), 'description': m.get('description', ''),
        'datePublished': m.get('date', ''), 'dateModified': m.get('date', ''),
        'inLanguage': HTML_LANG[lang], 'mainEntityOfPage': url, 'url': url,
        'author': {'@type': 'Organization', 'name': BRAND, 'url': 'https://yukiway.com'},
        'publisher': {'@type': 'Organization', 'name': BRAND, 'url': 'https://yukiway.com'},
    }
    extra = f'\n<meta property="article:published_time" content="{m.get("date", "")}">\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    body = fix_links(p['body'], lang, maps)
    body = re.sub(r'<a href="#top" class="back-to-list[^"]*">.*?</a>', '', body)
    body = re.sub(r'<h2 class="question">(.*?)</h2>', r'<h1 class="question">\1</h1>', body, count=1, flags=re.S)
    related = [q for q in posts[lang] if q is not p][:3]
    rel = ''.join(f'\n    <li><a href="{q["slug"]}.html"><b>{esc(q["meta"].get("title", ""))}</b><span>{esc(q["meta"].get("summary", ""))}</span></a></li>' for q in related)
    list_page = LANGS[lang]
    return head_common(lang, title, m.get('description', ''), url, 'article', alternates, extra) + f'''
<main class="post-page">
<article class="full-post" id="{esc(p['anchor'])}">
  <div class="full-post-inner">
    <a href="{list_page}" class="back-to-list cjk">{T[lang]['back']}</a>
{body}
{part('cta-' + lang)}
<nav class="related" aria-label="{T[lang]['related']}">
  <h3>{T[lang]['related']}</h3>
  <ul>{rel}
  </ul>
</nav>
  </div>
</article>
</main>

{part('footer-' + lang)}

</body>
</html>
'''


def list_page(lang, posts):
    title, desc = LIST_META[lang]
    url = f'{SITE}/{LANGS[lang]}'
    alternates = [('zh-Hant', f"{SITE}/{LANGS['zh']}"), ('en', f"{SITE}/{LANGS['en']}"), ('x-default', f"{SITE}/{LANGS['zh']}")]
    cards = ''.join(f'''
    <a class="blog-card" href="{p['slug']}.html">
      <div class="blog-card-tag">{esc(p['meta'].get('tag', ''))}</div>
      <h3 class="cjk">{esc(p['meta'].get('title', ''))}</h3>
      <p class="cjk">{esc(p['meta'].get('summary', ''))}</p>
      <span class="blog-card-link">{T[lang]['read']}</span>
    </a>''' for p in posts[lang])
    same = [p['anchor'] for p in posts[lang] if p['slug'] == p['anchor']]
    diff = {p['anchor']: p['slug'] for p in posts[lang] if p['slug'] != p['anchor']}
    redirect = f'''<script>
// 舊連結 {LANGS[lang]}#文章id → 獨立文章頁
(function () {{
  var same = {json.dumps(same, separators=(',', ':'))};
  var diff = {json.dumps(diff, separators=(',', ':'))};
  function go() {{
    var h = decodeURIComponent(location.hash.slice(1)); if (!h) return;
    var to = diff[h] || (same.indexOf(h) !== -1 ? h : '');
    if (to) location.replace(to + '.html');
  }}
  go(); window.addEventListener('hashchange', go);
}})();
</script>'''
    return head_common(lang, title, desc, url, 'website', alternates, '\n' + redirect) + f'''
{part('list-head-' + lang)}
  <div class="blog-grid" id="blogGrid">{cards}
  </div>
</div>

{part('footer-' + lang)}

{part('list-script-' + lang)}

</body>
</html>
'''


TOPIC_PAGES = {'zh': 'asahikawa-ski-articles.html', 'en': 'asahikawa-ski-articles-en.html'}
TOPIC_META = {
    'zh': ('旭川滑雪攻略文章｜Hokkaido Powder Club', '旭川滑雪攻略文章整理：雪場、交通、住宿、課程與費用，一次看懂。', '旭川滑雪攻略', '攻略整理中'),
    'en': ('Asahikawa Ski Guides | Hokkaido Powder Club', 'Asahikawa ski guides in one place: resorts, getting there, lodging, lessons and costs.', 'Asahikawa ski guides', 'Guides coming soon'),
}
QUEUE_RE = re.compile(r'^\s*(\d+)[.)]?\s*\[([ xX])\]\s*\|?\s*([^\s|]+)\s*\|?\s*([^\s|]+)')


def read_queue():
    """content/topics-queue.md → [(編號, 已打勾, zh slug, en slug)]；檔案不存在就是空的"""
    p = os.path.join(ROOT, 'content', 'topics-queue.md')
    if not os.path.exists(p):
        return []
    out = []
    for line in open(p, encoding='utf-8'):
        m = QUEUE_RE.match(line)
        if m:
            out.append((int(m.group(1)), m.group(2).lower() == 'x', m.group(3), m.group(4)))
    return sorted(out)


def topic_page(lang, posts, queue, warn):
    title, desc, h2, empty = TOPIC_META[lang]
    url = f'{SITE}/{TOPIC_PAGES[lang]}'
    alternates = [('zh-Hant', f"{SITE}/{TOPIC_PAGES['zh']}"), ('en', f"{SITE}/{TOPIC_PAGES['en']}"), ('x-default', f"{SITE}/{TOPIC_PAGES['zh']}")]
    # slug 可以寫獨立頁檔名（不含 .html）或原本的 anchor id
    find = {}
    for p in posts[lang]:
        find[p['anchor']] = p
        find[p['slug']] = p
    items = []
    for no, done, zh, en in queue:
        slug = (zh if lang == 'zh' else en).removesuffix('.html')
        if not done or slug in ('-', ''):
            continue
        if slug in find:
            items.append(find[slug])
        else:
            warn.append(f'topics-queue #{no}：找不到 {lang} 文章「{slug}」')
    cards = ''.join(f'''
    <a class="blog-card" href="{p['slug']}.html">
      <div class="blog-card-tag">{esc(p['meta'].get('tag', ''))}</div>
      <h3 class="cjk">{esc(p['meta'].get('title', ''))}</h3>
      <p class="cjk">{esc(p['meta'].get('summary', ''))}</p>
      <span class="blog-card-link">{T[lang]['read']}</span>
    </a>''' for p in items)
    inner = f'<div class="blog-grid">{cards}\n  </div>' if items else f'<p class="topic-empty cjk">{empty}</p>'
    page = head_common(lang, title, desc, url, 'website', alternates) + f'''
<div class="page-head" id="top">
  <div class="section-label">ASAHIKAWA SKI GUIDE</div>
  <h1 class="section-title">{h2}</h1>
  <p class="section-desc cjk">{esc(desc)}</p>
</div>

<div class="blog-list-wrap">
  {inner}
  <p class="topic-all"><a href="{LANGS[lang]}">{T[lang]['back']}</a></p>
</div>

{part('footer-' + lang)}

</body>
</html>
'''
    return page, items


def main():
    added = ingest()
    posts = load()
    maps = {lang: {p['anchor']: p['slug'] for p in posts[lang]} for lang in LANGS}
    # 清掉上次產生、但來源已刪除的文章頁
    manifest = os.path.join(ROOT, 'content', '.generated')
    old = set(open(manifest).read().split()) if os.path.exists(manifest) else set()
    new = set()
    for lang in LANGS:
        for p in posts[lang]:
            fn = p['slug'] + '.html'
            open(os.path.join(ROOT, fn), 'w', encoding='utf-8').write(post_page(p, posts, maps))
            new.add(fn)
        open(os.path.join(ROOT, LANGS[lang]), 'w', encoding='utf-8').write(list_page(lang, posts))
    for fn in old - new:
        if os.path.exists(os.path.join(ROOT, fn)):
            os.remove(os.path.join(ROOT, fn))
    open(manifest, 'w').write('\n'.join(sorted(new)) + '\n')
    # 旭川滑雪攻略頁
    queue, warn, topic_urls = read_queue(), [], []
    for lang in LANGS:
        page, items = topic_page(lang, posts, queue, warn)
        open(os.path.join(ROOT, TOPIC_PAGES[lang]), 'w', encoding='utf-8').write(page)
        topic_urls.append((f'{SITE}/{TOPIC_PAGES[lang]}', max((p['meta'].get('date', '') for p in items), default='')))
    # sitemap
    urls = []
    for lang in LANGS:
        last = max((p['meta'].get('date', '') for p in posts[lang]), default='')
        urls.append((f'{SITE}/{LANGS[lang]}', last))
        urls += [(f"{SITE}/{p['slug']}.html", p['meta'].get('date', '')) for p in posts[lang]]
    urls += topic_urls
    xml = ''.join(f'\n  <url><loc>{u}</loc>' + (f'<lastmod>{d}</lastmod>' if d else '') + '</url>' for u, d in urls)
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml}\n</urlset>\n')
    pairs = sum(1 for p in posts['zh'] if p['pair'])
    print(f"中文 {len(posts['zh'])} 篇、英文 {len(posts['en'])} 篇、中英成對 {pairs} 組、sitemap {len(urls)} 個網址" +
          (f"；從列表頁收進 content/：{', '.join(added)}" if added else '') +
          f"；攻略頁 已打勾 {sum(1 for q in queue if q[1])} 項")
    for w in warn:
        print('⚠️ ' + w)


if __name__ == '__main__':
    main()
