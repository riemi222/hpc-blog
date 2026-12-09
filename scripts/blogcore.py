# -*- coding: utf-8 -*-
"""migrate.py 和 build.py 共用：從舊的單頁 blog.html / blog-en.html 抽出文章，讀寫 content/ 來源檔。"""
import html, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = {'zh': 'blog.html', 'en': 'blog-en.html'}
ART_RE = re.compile(r'<article class="full-post" id="([^"]+)">\s*<div class="full-post-inner">(.*?)</div>\s*</article>', re.S)
CARD_RE = re.compile(r'<a class="blog-card" href="(?:[^"#]*#)?([^"#]+?)(?:\.html)?">(.*?)</a>', re.S)
FIELDS = ['title', 'date', 'description', 'lang', 'tag', 'summary']
MONTHS = {m: i + 1 for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july',
                                         'august', 'september', 'october', 'november', 'december'])}


def text(s):
    s = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', s, flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def find_date(body):
    """文章裡的「更新日期／Published」→ YYYY-MM-DD；找不到回傳 ''。"""
    zone = ' '.join(re.findall(r'class="update-(?:note|footer)"[^>]*>(.*?)</(?:p|div)>', body, re.S)) or body
    t = text(zone)
    for pat in (r'(20\d\d)-(\d{1,2})-(\d{1,2})', r'(20\d\d)年(\d{1,2})月(\d{1,2})日', r'(20\d\d)/(\d{1,2})/(\d{1,2})'):
        m = re.search(pat, t)
        if m:
            return '%s-%02d-%02d' % (m.group(1), int(m.group(2)), int(m.group(3)))
    m = re.search(r'(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2}), (20\d\d)', t, re.I)
    if m:
        return '%s-%02d-%02d' % (m.group(3), MONTHS[m.group(1).lower()], int(m.group(2)))
    return ''


def git_date(anchor, fname):
    """退而求其次：這篇第一次出現在 git 的日期。"""
    try:
        out = subprocess.run(['git', 'log', '--reverse', '--format=%ad', '--date=short', '-S', 'id="%s"' % anchor, '--', fname],
                             cwd=ROOT, capture_output=True, text=True, timeout=60).stdout.split()
        return out[0] if out else ''
    except Exception:
        return ''


CJK = '\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uff00-\uffef'


def tidy_zh(t):
    """拿掉中文字、全形標點旁邊多出來的空白（去 HTML 標籤時產生的）"""
    return re.sub(r'(?<=[%s])\s+|\s+(?=[%s])' % (CJK, CJK), '', t)


def make_description(body, lang):
    """取內文開頭：中文 70–90 字、英文約 150 字元，盡量切在句尾。"""
    m = re.search(r'class="answer-lead"[^>]*>(.*?)</div>', body, re.S)
    t = text(m.group(1)) if m else ''
    paras = [text(x) for x in re.findall(r'<p class="body-text"[^>]*>(.*?)</p>', body, re.S)]
    t = ' '.join([t] + paras).strip()
    if lang == 'zh':
        t = tidy_zh(t)
        lo, hi = 70, 90
        if len(t) <= hi:
            return t
        cut = max((t.rfind(p, lo, hi) for p in '。！？；'), default=-1)
        return t[:cut + 1] if cut >= lo - 1 else t[:hi - 1].rstrip('，、 ') + '…'
    lo, hi = 130, 160
    if len(t) <= hi:
        return t
    cut = max(t.rfind('. ', lo, hi), t.rfind('? ', lo, hi), t.rfind('! ', lo, hi))
    if cut > 0:
        return t[:cut + 1]
    return t[:t.rfind(' ', 0, hi - 1)].rstrip(',;: ') + '…'


def parse_cards(src):
    cards = {}
    for anchor, inner in CARD_RE.findall(src):
        tag = re.search(r'class="blog-card-tag"[^>]*>(.*?)</div>', inner, re.S)
        h3 = re.search(r'<h3[^>]*>(.*?)</h3>', inner, re.S)
        p = re.search(r'<p[^>]*>(.*?)</p>', inner, re.S)
        cards[anchor] = {'tag': text(tag.group(1)) if tag else '', 'title': text(h3.group(1)) if h3 else '',
                         'summary': text(p.group(1)) if p else ''}
    return cards


def extract(lang, src, fname):
    """從舊單頁抽出每篇 → [{anchor, meta, body, order}]"""
    cards = parse_cards(src)
    order = {a: i for i, a in enumerate(cards)}
    out = []
    for anchor, inner in ART_RE.findall(src):
        body = re.sub(r'^\s*<a [^>]*class="back-to-list[^"]*"[^>]*>.*?</a>\s*', '', inner, flags=re.S).strip()
        card = cards.get(anchor, {})
        h = re.search(r'<h[12][^>]*>(.*?)</h[12]>', body, re.S)
        meta = {
            'title': card.get('title') or (text(h.group(1)) if h else anchor),
            'date': find_date(body) or git_date(anchor, fname),
            'description': make_description(body, lang),
            'lang': lang,
            'tag': card.get('tag', ''),
            'summary': card.get('summary') or make_description(body, lang),
        }
        out.append({'anchor': anchor, 'meta': meta, 'body': body, 'order': order.get(anchor, -1)})
    return out


def write_source(lang, post):
    d = os.path.join(ROOT, 'content', lang)
    os.makedirs(d, exist_ok=True)
    head = '\n'.join('%s: %s' % (k, str(post['meta'].get(k, '')).replace('-->', '—>').replace('\n', ' ')) for k in FIELDS)
    with open(os.path.join(d, post['anchor'] + '.html'), 'w', encoding='utf-8') as f:
        f.write('<!--\n%s\n-->\n%s\n' % (head, post['body']))


def read_source(path):
    s = open(path, encoding='utf-8').read()
    m = re.match(r'\s*<!--(.*?)-->\s*', s, re.S)
    meta = {}
    if m:
        for line in m.group(1).strip().splitlines():
            if ':' in line:
                k, v = line.split(':', 1)
                meta[k.strip()] = v.strip()
        s = s[m.end():]
    return meta, s.strip()
