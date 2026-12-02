"""Sinh website tĩnh Magiwan từ dữ liệu WordPress đã tải (data/*.json)."""
import time as _t
ASSET_V = _t.strftime('%Y%m%d%H%M')
import json, os, re, html, math, shutil, datetime, urllib.parse
from bs4 import BeautifulSoup, Comment, NavigableString

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, os.environ.get('DATA', 'data')); OUT = os.path.join(ROOT, os.environ.get('OUT', 'public'))
os.makedirs(OUT, exist_ok=True)
shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(OUT, 'assets'), dirs_exist_ok=True)
posts = json.load(open(f'{D}/posts.json')); pages = json.load(open(f'{D}/pages.json'))
cats = {c['id']: c for c in json.load(open(f'{D}/categories.json'))}
media = {m['id']: m for m in json.load(open(f'{D}/media.json'))}
YEAR = datetime.date.today().year
HOT = '1900 6061'; HOT_RAW = '19006061'
ZALO_URL = 'https://zalo.me/0906997565'; ZALO = '0906 997 565'

def esc(s): return html.escape(s or '', quote=True)
def txt(h): return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h or ''))).strip()
def vdate(iso): y, m, d = iso[:10].split('-'); return f'{d}/{m}/{y}'

# ---------------- Category paths (WP style /danh-muc/a/b/c/) ----------------
def cat_chain(cid):
    ch = []
    while cid and cid in cats:
        ch.insert(0, cats[cid]); cid = cats[cid]['parent']
    return ch
def cat_url(cid): return 'danh-muc/' + '/'.join(c['slug'] for c in cat_chain(cid)) + '/'
def descendants(cid):
    s = {cid}
    for c in cats.values():
        if c['parent'] == cid: s |= descendants(c['id'])
    return s
CAT_ICON = {}

# ---------------- Posts ----------------
for p in posts:
    p['title_t'] = html.unescape(txt(p['title']['rendered']))
    p['url'] = p['slug'] + '/'
    cs = [c for c in p['categories'] if c in cats]
    cs.sort(key=lambda c: (c == 1, -len(cat_chain(c))))
    p['pcat'] = cs[0] if cs else 1
    p['exc'] = txt(p['excerpt']['rendered']).replace('[…]', '…').replace('[&hellip;]', '…')
    if len(p['exc']) > 220: p['exc'] = p['exc'][:217].rsplit(' ', 1)[0] + '…'
posts.sort(key=lambda p: p['date'], reverse=True)
by_slug = {p['slug']: p for p in posts}
pages_by_slug = {p['slug']: p for p in pages}

def fm_url(obj, size='medium_large'):
    m = media.get(obj.get('featured_media'))
    if not m: return None
    sz = m.get('media_details', {}).get('sizes', {})
    for s in (size, 'large', 'medium_large', 'medium', 'full'):
        if s in sz: u = sz[s]['source_url']; break
    else: u = m['source_url']
    return local(u)
def local(u):
    p = urllib.parse.unquote(re.sub(r'^https?://(?:www\.)?magiwan\.vn/', '', u.split('?')[0]))
    return p if os.path.exists(os.path.join(OUT, p)) else None

# ---------------- Content cleaner ----------------
# Map URL cũ -> đường dẫn mới
PAGE_MAP = {
    '': '', 'trang-chu': '', 'gioi-thieu': 'gioi-thieu/', 'tong-quan': cat_url(107) if 107 in cats else 'gioi-thieu/',
    'van-hoa': cat_url(110), 'su-kien': cat_url(109), 'dich-vu': 'dich-vu/', 'san-pham': cat_url(94),
    'giai-phap': cat_url(93), 'giai-phap-quan-ly-phuong-tien-van-tai': cat_url(93),
    'giai-phap-quan-ly-van-tai-theo-loai-phuong-tien': cat_url(99), 'thiet-bi-giam-sat-hanh-trinh-2': cat_url(98),
    'thiet-bi-giam-sat-hanh-trinh': cat_url(100), 'thiet-bi-dinh-vi-gps-ca-nhan': cat_url(101),
    'cam-bien-do-luong': cat_url(102), 'gsm-modem': cat_url(103), 'giam-sat-nhiet-do-do-am': cat_url(344),
    'tin-tuc': 'tin-tuc/', 'tin-tuc-cong-nghe': cat_url(332), 'lien-he': 'lien-he/',
    'chi-nhanh-ha-noi': 'lien-he/#ha-noi', 'chi-nhanh-da-nang': 'lien-he/#da-nang',
}
def map_internal(href):
    m = re.match(r'^https?://(?:www\.)?magiwan\.vn(/[^?#]*)?([?#].*)?$', href or '', re.I)
    if not m: return None
    path = urllib.parse.unquote((m.group(1) or '/')).strip('/')
    if path.startswith('wp-content/'):
        return path if os.path.exists(os.path.join(OUT, path)) else None
    if path.startswith('danh-muc/'): return path + '/'
    if path.startswith('en'): return None
    seg = path.split('/')[-1] if path else ''
    if path in PAGE_MAP: return PAGE_MAP[path]
    if seg in by_slug: return by_slug[seg]['url']
    if seg in PAGE_MAP: return PAGE_MAP[seg]
    return None

def clean(h):
    h = re.sub(r'<!--\[if.*?<!\[endif\]-->', '', h, flags=re.S)
    s = BeautifulSoup(h, 'lxml')
    for t in s(['script', 'style', 'noscript', 'link', 'meta']): t.decompose()
    for c in s.find_all(string=lambda x: isinstance(x, Comment)): c.extract()
    for f in s.select('#mc_embed_signup, form'): f.decompose()
    for t in s.find_all('ins'): t.unwrap()
    for t in s.find_all('center'): t.name = 'div'; t['class'] = 'tc'
    for t in s.find_all(['h1']): t.name = 'h2'
    for t in s.find_all(['header', 'footer', 'article', 'section', 'font']): t.unwrap()
    # bảng dàn trang 1 cột -> nội dung thường
    for tb in s.find_all('table')[::-1]:
        rows = tb.find_all('tr')
        if rows and all(len(r.find_all(['td', 'th'], recursive=False)) <= 1 for r in rows):
            frag = []
            for r in rows:
                cell = r.find(['td', 'th'])
                if not cell: continue
                t = cell.get_text(' ', strip=True)
                if t and len(t) < 90 and not cell.find(['img', 'p', 'ul', 'table']) and (cell.find(['strong', 'b']) or tb.get('style')):
                    h2 = s.new_tag('h2'); h2.string = t; frag.append(h2)
                else:
                    d = s.new_tag('div'); d['class'] = 'blk'
                    for ch in list(cell.contents): d.append(ch)
                    frag.append(d)
            for f in frag: tb.insert_before(f)
            tb.decompose()
    # thuộc tính
    for t in s.find_all(True):
        st = (t.get('style') or '').replace(' ', '').lower()
        cls = t.get('class') or []
        keep = {}
        if t.name == 'a':
            href = t.get('href', '')
            nm = map_internal(href)
            if nm is not None: keep['href'] = '{{R}}' + nm
            elif href: keep['href'] = href.replace('http://www.magiwan.vn', 'https://www.magiwan.vn')
            if href.startswith('http') and nm is None: keep['target'] = '_blank'; keep['rel'] = 'noopener'
        elif t.name == 'img':
            src = t.get('src', ''); nm = map_internal(src) if 'magiwan.vn' in src else None
            if nm: keep['src'] = '{{R}}' + nm
            elif src.startswith('//'): keep['src'] = 'https:' + src
            else: keep['src'] = src
            keep['alt'] = t.get('alt', ''); keep['loading'] = 'lazy'
            if t.get('width', '').isdigit(): keep['width'] = t['width']
            if t.get('height', '').isdigit(): keep['height'] = t['height']
        elif t.name in ('video', 'audio'):
            keep = {'controls': '', 'preload': 'metadata', 'playsinline': ''}
            if t.get('poster'): keep['poster'] = t['poster']
            if t.get('autoplay') is not None: keep.update({'autoplay': '', 'muted': '', 'loop': ''})
        elif t.name == 'source':
            src = t.get('src', '').split('?')[0]; nm = map_internal(src)
            keep = {'src': ('{{R}}' + nm) if nm else src, 'type': t.get('type', 'video/mp4')}
        elif t.name == 'iframe':
            src = t.get('src', '')
            keep = {'src': ('https:' + src) if src.startswith('//') else src, 'allowfullscreen': '', 'loading': 'lazy', 'title': t.get('title', 'Nhúng')}
        elif t.name in ('td', 'th'):
            for a in ('colspan', 'rowspan'):
                if t.get(a): keep[a] = t[a]
        elif t.name in ('ol',):
            if t.get('start'): keep['start'] = t['start']
        if 'text-align:center' in st or 'aligncenter' in ' '.join(cls) or t.get('align') == 'center' or 'tc' in cls: keep['class'] = 'tc'
        elif 'text-align:right' in st: keep['class'] = 'tr'
        if t.name == 'div' and 'blk' in cls: keep['class'] = 'blk'
        if 'wp-video' in cls: keep['class'] = 'vbox'
        if 'gallery' in cls: keep['class'] = 'gallery'
        t.attrs = keep
    for t in s.find_all('span'): t.unwrap()
    for t in s.find_all('div'):
        if not t.attrs: t.unwrap()
    # iframe video -> responsive
    for f in s.find_all('iframe'):
        if re.search(r'youtube|vimeo|facebook\.com/plugins/video', f.get('src', '')):
            w = s.new_tag('div'); w['class'] = 'vid'; f.wrap(w)
    # ảnh lightbox: link trỏ tới ảnh -> mở tab mới
    for a in s.find_all('a'):
        if a.find('img') and re.search(r'\.(jpe?g|png|gif|webp)$', a.get('href', ''), re.I):
            a['target'] = '_blank'
    # đoạn rỗng
    for p in s.find_all(['p', 'h2', 'h3', 'h4', 'strong', 'b', 'em']):
        if not p.get_text(strip=True).replace('\xa0', '') and not p.find(['img', 'iframe', 'video', 'br']):
            p.decompose()
    body = s.body or s
    out = ''.join(str(c) for c in body.contents)
    out = re.sub(r'(<br/?>\s*){3,}', '<br/><br/>', out)
    return out.strip()

def rel(depth): return '../' * depth

# ---------------- Icons ----------------
I = {
 'cam': '<path d="M3 7h11a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H3z"/><path d="m16 10 5-3v10l-5-3"/><circle cx="8.5" cy="12" r="2"/>',
 'acc': '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
 'temp': '<path d="M14 14.8V4a2 2 0 0 0-4 0v10.8a4 4 0 1 0 4 0z"/><path d="M12 9v7"/>',
 'track': '<path d="M3 17h2l2-9h8l2 5h2a2 2 0 0 1 2 2v2h-2"/><circle cx="7.5" cy="17.5" r="2"/><circle cx="16.5" cy="17.5" r="2"/><path d="M9.5 17.5h5"/>',
 'pin': '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
 'sensor': '<path d="M4 15a8 8 0 0 1 16 0"/><path d="M12 15l4-5"/><circle cx="12" cy="15" r="1.4"/><path d="M4 19h16"/>',
 'modem': '<rect x="3" y="12" width="18" height="7" rx="2"/><path d="M7 15.5h.01M11 15.5h.01M8 12 6 5M16 12l2-7"/>',
 'code': '<path d="m8 8-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14"/>',
 'wifi': '<path d="M2 8.5a15 15 0 0 1 20 0M5 12a10 10 0 0 1 14 0M8.5 15.5a5 5 0 0 1 7 0"/><circle cx="12" cy="19" r="1.2"/>',
 'ship': '<path d="M3 13h18l-2 6H5z"/><path d="M6 13V8h12v5M10 8V5h4v3"/>',
 'route': '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h8a3.5 3.5 0 0 0 0-7H8a3.5 3.5 0 0 1 0-7h8"/>',
 'grid': '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 'news': '<path d="M4 5h13v14H6a2 2 0 0 1-2-2z"/><path d="M17 9h3v8a2 2 0 0 1-2 2"/><path d="M8 9h5M8 13h5M8 16h3"/>',
 'users': '<circle cx="9" cy="8" r="3.2"/><path d="M3 20a6 6 0 0 1 12 0"/><circle cx="17" cy="9" r="2.4"/><path d="M16 14.2a5 5 0 0 1 5 5.8"/>',
 'brief': '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18"/>',
 'play': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m10 9 5 3-5 3z"/>',
 'chip': '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
 'star': '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
 'search': '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
 'menu': '<path d="M4 7h16M4 12h16M4 17h16"/>',
 'phone': '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>',
}
def ic(n, cls='', size=None):
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{I[n]}</svg>'
CAT_ICON = {336: 'cam', 345: 'acc', 344: 'temp', 100: 'track', 101: 'pin', 102: 'sensor', 103: 'modem', 95: 'code',
            98: 'route', 99: 'track', 60: 'users', 69: 'news', 332: 'chip', 92: 'play', 1: 'star', 91: 'brief', 107: 'grid', 110: 'users', 109: 'star'}

def cname(cid): return html.unescape(cats[cid]['name']) if cid in cats else ''
NICE = {344: 'Giám sát nhiệt độ, độ ẩm', 100: 'Thiết bị GSHT – GPS Tracker', 1: 'Chuyên mục khác', 341: 'Giám sát nhiệt độ', 342: 'Độ ẩm'}
def cn(cid): return NICE.get(cid, cname(cid))

# ---------------- Navigation ----------------
def U(slug): return by_slug[slug]['url'] if slug in by_slug else None
NAV = [
 ('Giới thiệu', 'gioi-thieu/', [None, ('Về Magiwan', 'gioi-thieu/'), ('Tổng quan công ty', cat_url(107)), ('Văn hóa', cat_url(110)), ('Sự kiện', cat_url(109)), ('Tuyển dụng', cat_url(91))]),
 ('Giải pháp', cat_url(93), [None, ('Giải pháp theo chức năng', cat_url(98)), ('Giải pháp theo loại phương tiện', cat_url(99))]),
 ('Sản phẩm', cat_url(94), [None] + [(cn(c), cat_url(c)) for c in (336, 345, 344, 100, 101, 102, 103) if c in cats]),
 ('Dịch vụ', 'dich-vu/', ['Phần mềm'] + [(t, U(s)) for t, s in (('Dragonfly – Quản lý đội xe', 'dragonfly'), ('Quản lý truy cập mạng WiFi', 'v4-wifi'), ('Gia công phần mềm', 'giacongphanmem')) if U(s)]
   + [('Tất cả phần mềm', cat_url(95)), 'Dịch vụ khác'] + ([('Xuất nhập khẩu', U('xuat-nhap-khau'))] if U('xuat-nhap-khau') else [])),
 ('Tin tức', 'tin-tuc/', [None] + [(cn(c), cat_url(c)) for c in (60, 69, 332, 92, 1) if c in cats]),
 ('Liên hệ', 'lien-he/', [None, ('Trụ sở TP.HCM', 'lien-he/#tru-so'), ('Chi nhánh Hà Nội', 'lien-he/#ha-noi'), ('Chi nhánh Đà Nẵng', 'lien-he/#da-nang')]),
]

def header(r, active):
    lis = []
    for label, href, sub in NAV:
        subh = ''
        if sub:
            items = []
            for it in sub:
                if it is None: continue
                if isinstance(it, str): items.append(f'<li class="grp">{esc(it)}</li>'); continue
                items.append(f'<li><a href="{r}{it[1]}">{esc(it[0])}</a></li>')
            subh = f'<ul class="sub">{"".join(items)}</ul>'
        on = ' on' if active == label else ''
        lis.append(f'<li class="has{on}"><a href="{r}{href}">{esc(label)}</a>{subh}</li>')
    return f'''<a class="sr" href="#main">Bỏ qua điều hướng</a>
<header class="hdr"><div class="wrap">
 <a class="brand" href="{r}index.html" aria-label="Magiwan – Trang chủ"><img src="{r}assets/img/logo-light.png" alt="Magiwan – Wireless World" width="207" height="40"></a>
 <ul class="nav" id="nav">{"".join(lis)}</ul>
 <div class="hdr-cta">
  <div class="tools"><button class="icon-btn" data-search aria-label="Tìm kiếm (Ctrl+K)">{ic("search")}</button></div>
  <a class="btn btn-p btn-sm" href="{r}lien-he/">Nhận tư vấn</a>
  <a class="hdr-hot" href="tel:{HOT_RAW}" aria-label="Gọi hotline {HOT}"><small>Hotline</small><b>{HOT}</b></a>
  <button class="icon-btn menu-btn" aria-controls="nav" aria-expanded="false" aria-label="Mở menu">{ic("menu")}</button>
 </div>
</div></header>'''

SOC = {
 'fb': '<path d="M14 8V6.5c0-.8.2-1.3 1.4-1.3H17V2.2C16.7 2.1 15.6 2 14.4 2 11.9 2 10.2 3.5 10.2 6.3V8H7.5v3.4h2.7V22H14V11.4h2.8l.4-3.4z"/>',
 'yt': '<path d="M22 8.2a3 3 0 0 0-2.1-2.1C18 5.6 12 5.6 12 5.6s-6 0-7.9.5A3 3 0 0 0 2 8.2 31 31 0 0 0 1.6 12 31 31 0 0 0 2 15.8a3 3 0 0 0 2.1 2.1c1.9.5 7.9.5 7.9.5s6 0 7.9-.5a3 3 0 0 0 2.1-2.1c.3-1.2.4-2.5.4-3.8s-.1-2.6-.4-3.8zM10 15.1V8.9l5.2 3.1z"/>',
 'zl': '<path d="M12 2C6.5 2 2 5.9 2 10.7c0 2.7 1.4 5.1 3.7 6.7L5 21.5l4.2-2.2c.9.2 1.8.3 2.8.3 5.5 0 10-3.9 10-8.8S17.5 2 12 2zm-3.8 11.4H5.6v-.6l2-2.7H5.7v-.9h2.6v.6l-2 2.7h1.9zm2.7 0h-.8V9.2h.8zm3.4 0h-.7v-.3a1.3 1.3 0 1 1 0-2.3v-.3h.7zm3.6-1.5a1.4 1.4 0 1 1-1.4-1.4 1.4 1.4 0 0 1 1.4 1.4z"/>',
}
def footer(r, cta=True):
    s = lambda k: f'<svg viewBox="0 0 24 24">{SOC[k]}</svg>'
    cta_h = f'''<section class="sec-sm" style="padding-bottom:0"><div class="wrap">
<div class="cta-band rv"><div><span class="eyebrow">Tư vấn giải pháp</span><h2>Cần giải pháp giám sát cho đội xe, kho lạnh hay dự án IoT?</h2><p>Đội ngũ kỹ thuật Magiwan tư vấn, khảo sát và đề xuất cấu hình phù hợp với quy định và ngân sách của doanh nghiệp.</p></div>
<div class="act"><a class="tel" href="tel:{HOT_RAW}">{HOT}</a><a class="btn btn-p arrow" href="{r}lien-he/">Gửi yêu cầu tư vấn</a></div></div>
</div></section>''' if cta else ''
    return cta_h + f'''<footer class="ftr" style="margin-top:{96 if cta else 64}px"><div class="wrap">
<div class="ftr-top">
 <div><img class="lg" src="{r}assets/img/logo-white.png" alt="Magiwan – Wireless World" width="228" height="44" loading="lazy">
  <p class="tagline">Phát triển cộng đồng bằng giải pháp không dây.</p>
  <p>Công ty TNHH A.D.A (Asian Dragon Company Limited) – thành lập từ năm 2003.</p>
  <div class="soc"><a href="https://www.facebook.com/magiwan.ada" target="_blank" rel="noopener" aria-label="Facebook">{s("fb")}</a><a href="{ZALO_URL}" target="_blank" rel="noopener" aria-label="Zalo 0906 997 565">{s("zl")}</a></div>
 </div>
 <div><h5>Giải pháp & Sản phẩm</h5><ul>
  <li><a href="{r}{cat_url(99)}">Theo loại phương tiện</a></li><li><a href="{r}{cat_url(98)}">Theo chức năng</a></li>
  <li><a href="{r}{cat_url(336)}">Camera hành trình 4G/GPS</a></li><li><a href="{r}{cat_url(344)}">Giám sát nhiệt độ, độ ẩm</a></li>
  <li><a href="{r}{cat_url(100)}">Thiết bị GSHT – GPS Tracker</a></li><li><a href="{r}{cat_url(95)}">Phần mềm</a></li></ul></div>
 <div><h5>Công ty</h5><ul>
  <li><a href="{r}gioi-thieu/">Giới thiệu</a></li><li><a href="{r}{cat_url(110)}">Văn hóa</a></li><li><a href="{r}{cat_url(109)}">Sự kiện</a></li>
  <li><a href="{r}tin-tuc/">Tin tức</a></li><li><a href="{r}{cat_url(91)}">Tuyển dụng</a></li></ul>
  <h5 style="margin-top:26px">Hệ sinh thái</h5><ul>
  <li><a href="https://v4.adagps.com/" target="_blank" rel="noopener">v4.adagps.com</a></li><li><a href="https://www.adstechnology.vn/" target="_blank" rel="noopener">adstechnology.vn</a></li></ul></div>
 <div><h5>Liên hệ</h5><ul>
  <li><b style="color:#fff">Trụ sở:</b> 106-108 Thống Nhất, P. Phú Thọ Hoà, TP.HCM</li>
  <li><b style="color:#fff">Hà Nội:</b> 28 Ngõ 210 Hoàng Quốc Việt, P. Nghĩa Đô, TP. Hà Nội</li>
  <li><b style="color:#fff">Đà Nẵng:</b> 39 Nguyễn Khoái, P. Hoà Cường, TP. Đà Nẵng</li>
  <li><a href="tel:{HOT_RAW}" style="color:var(--orange-l);font-weight:700">Hotline {HOT}</a></li>
  <li><a href="mailto:contact@magiwan.com">contact@magiwan.com</a></li></ul></div>
</div>
<div class="ftr-bot"><span>© 2003–{YEAR} Công ty TNHH A.D.A – Magiwan. Bảo lưu mọi quyền.</span><span>Magiwan · Wireless World</span></div>
</div></footer>
<button class="totop" aria-label="Lên đầu trang">↑</button>
<div class="search-ov" role="dialog" aria-label="Tìm kiếm"><div class="search-box"><input type="search" placeholder="Tìm sản phẩm, giải pháp, bài viết…" aria-label="Từ khóa"><div class="search-res"></div></div></div>
<script src="{r}assets/js/magiwan.js?v={ASSET_V}" defer></script>'''

def page(path, title, body, active='', desc='', depth=None, og=None, cta=True):
    depth = path.count('/') if depth is None else depth
    r = rel(depth)
    body = body.replace('{{R}}', r)
    desc = esc((desc or 'Magiwan – Công ty TNHH A.D.A: giải pháp giám sát hành trình, camera 4G/GPS, giám sát nhiệt độ, phần mềm quản lý phương tiện từ 2003.')[:200])
    full = f'''<!DOCTYPE html>
<html lang="vi" data-root="{r}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{desc}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{desc}"><meta property="og:site_name" content="Magiwan">
{f'<meta property="og:image" content="{r}{og}">' if og else ''}
<meta name="theme-color" content="#EB7F2F">
<link rel="icon" href="{r}assets/img/favicon.png"><link rel="apple-touch-icon" href="{r}assets/img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@500;600;700&family=Open+Sans:ital,wght@0,400;0,600;0,700;1,400&display=swap&subset=vietnamese" rel="stylesheet">
<link rel="stylesheet" href="{r}assets/css/magiwan.css?v={ASSET_V}">
<script>try{{if(localStorage.getItem('mgw-mode')==='warm')document.documentElement.setAttribute('data-mode','warm')}}catch(e){{}}</script>
</head><body>
{header(r, active)}
<main id="main">{body}</main>
{footer(r, cta)}
</body></html>'''
    fp = os.path.join(OUT, path if path.endswith('.html') else path + 'index.html')
    os.makedirs(os.path.dirname(fp) or OUT, exist_ok=True)
    open(fp, 'w').write(full)

def crumbs(items):
    out = ['<a href="{{R}}index.html">Trang chủ</a>']
    for t, u in items:
        out.append('<span class="sep">/</span>' + (f'<a href="{{{{R}}}}{u}">{esc(t)}</a>' if u else f'<span>{esc(t)}</span>'))
    return '<nav class="crumbs" aria-label="Breadcrumb">' + ''.join(out) + '</nav>'

def card(p, show_exc=True):
    th = fm_url(p)
    if th: thh = f'<div class="th"><img src="{{{{R}}}}{esc(th)}" alt="" loading="lazy"></div>'
    else: thh = '<div class="th ph"><img src="{{R}}assets/img/symbol.png" alt="" loading="lazy"></div>'
    exc = f'<p>{esc(p["exc"])}</p>' if show_exc and p['exc'] else '<p></p>'
    return f'''<a class="card rv" href="{{{{R}}}}{p["url"]}">{thh}<div class="bd"><span class="cat">{esc(cn(p["pcat"]))}</span><h3>{esc(p["title_t"])}</h3>{exc}<time datetime="{p["date"][:10]}">{vdate(p["date"])}</time></div></a>'''

def top_section(cid):
    ch = cat_chain(cid)
    top = ch[0]['id'] if ch else cid
    return {8: 'Tin tức', 1: 'Tin tức', 106: 'Giới thiệu', 91: 'Giới thiệu'}.get(top) or (
        'Sản phẩm' if 94 in [c['id'] for c in ch] else 'Giải pháp' if 93 in [c['id'] for c in ch] else 'Dịch vụ' if top == 42 else '')

# ---------------- Article pages ----------------
def related(p, n=5):
    rs = [q for q in posts if q['pcat'] == p['pcat'] and q['id'] != p['id']]
    return rs[:n]

def sidebar(p=None, cid=None):
    cid = cid or (p and p['pcat'])
    sec = top_section(cid) if cid else ''
    if sec == 'Tin tức': group = [60, 69, 332, 92, 1]
    elif sec == 'Sản phẩm': group = [336, 345, 344, 100, 101, 102, 103]
    elif sec == 'Giải pháp': group = [98, 99]
    elif sec == 'Giới thiệu': group = [107, 110, 109, 91]
    else: group = [95, 42, 93, 94]
    cnt = lambda c: sum(1 for q in posts if set(q['categories']) & descendants(c))
    lis = ''.join(f'<li><a href="{{{{R}}}}{cat_url(c)}">{esc(cn(c))}<em>{cnt(c)}</em></a></li>' for c in group if c in cats)
    rel_h = ''
    if p:
        rs = related(p)
        if rs: rel_h = '<div class="box rel"><h4>Bài cùng chuyên mục</h4>' + ''.join(f'<a href="{{{{R}}}}{q["url"]}">{esc(q["title_t"])}<time>{vdate(q["date"])}</time></a>' for q in rs) + '</div>'
    return f'''<aside class="side">
<div class="box quote"><h4>Tư vấn & báo giá</h4><b>{HOT}</b><p>Gọi hotline hoặc gửi yêu cầu để được kỹ thuật viên Magiwan tư vấn cấu hình phù hợp.</p><a class="btn btn-p btn-sm arrow" href="{{{{R}}}}lien-he/">Liên hệ ngay</a></div>
<div class="box"><h4>Chuyên mục</h4><ul>{lis}</ul></div>{rel_h}
<div class="box"><h4>Tìm kiếm</h4><button class="btn btn-o btn-sm" data-search style="width:100%;justify-content:center">{ic("search")} Tìm trong website</button></div>
</aside>'''

ORDER = posts  # theo ngày giảm dần
for i, p in enumerate(posts):
    body_html = clean(p['content']['rendered'])
    p['clean'] = body_html
    lead = ''
    fu = fm_url(p, 'large')
    if fu and os.path.basename(fu).rsplit('-', 1)[0][:20] not in body_html and os.path.basename(fu).split('.')[0][:20] not in body_html:
        lead = f'<figure class="lead-img"><img src="{{{{R}}}}{esc(fu)}" alt="{esc(p["title_t"])}"></figure>'
    ch = cat_chain(p['pcat'])
    cr = [(cn(c['id']), cat_url(c['id'])) for c in ch] + [(p['title_t'][:60] + ('…' if len(p['title_t']) > 60 else ''), None)]
    prv = posts[i + 1] if i + 1 < len(posts) else None; nxt = posts[i - 1] if i > 0 else None
    pn = '<div class="pn">' + (f'<a href="{{{{R}}}}{prv["url"]}"><small>← Bài trước</small>{esc(prv["title_t"])}</a>' if prv else '<span></span>') + (f'<a class="nx" href="{{{{R}}}}{nxt["url"]}"><small>Bài sau →</small>{esc(nxt["title_t"])}</a>' if nxt else '') + '</div>'
    catlinks = ' · '.join(f'<a href="{{{{R}}}}{cat_url(c)}">{esc(cn(c))}</a>' for c in p['categories'] if c in cats)
    body = f'''<section class="dark lines phero"><div class="wrap">{crumbs(cr)}
<h1>{esc(p["title_t"])}</h1><div class="meta"><span>{vdate(p["date"])}</span><span>{catlinks}</span></div></div></section>
<div class="wrap layout"><article class="prose">{lead}{body_html if body_html else '<p><em>Nội dung bài viết đang được cập nhật.</em></p>'}
<div class="share"><span>Chia sẻ:</span><a href="https://www.facebook.com/sharer/sharer.php?u=https://www.magiwan.vn/{p["slug"]}/" target="_blank" rel="noopener">Facebook</a><a href="https://zalo.me/share?u=https://www.magiwan.vn/{p["slug"]}/" target="_blank" rel="noopener">Zalo</a><a href="mailto:?subject={urllib.parse.quote(p["title_t"])}&body=https://www.magiwan.vn/{p["slug"]}/">Email</a></div>
{pn}</article>{sidebar(p)}</div>'''
    page(p['url'], f'{p["title_t"]} – Magiwan', body, top_section(p['pcat']), p['exc'], og=fm_url(p, 'large'))

# ---------------- Category listings ----------------
PER = 12
INTRO = {
 94: 'Thiết bị phần cứng do Magiwan cung cấp và tích hợp: camera hành trình 4G/GPS, thiết bị giám sát hành trình, cảm biến và modem.',
 93: 'Giải pháp quản lý phương tiện vận tải trọn gói: thiết bị + phần mềm + dịch vụ, theo chức năng hoặc theo loại phương tiện.',
 8: 'Bản tin nội bộ, tin tức chuyên ngành vận tải, công nghệ và hình ảnh hoạt động của Magiwan.',
 95: 'Phần mềm quản lý đội xe Dragonfly, quản lý truy cập WiFi và dịch vụ gia công phần mềm theo yêu cầu.',
}
def pager(base, cur, total, r_prefix='{{R}}'):
    if total <= 1: return ''
    def u(n): return f'{r_prefix}{base}' + (f'page/{n}/' if n > 1 else '')
    items = []
    if cur > 1: items.append(f'<a href="{u(cur-1)}" aria-label="Trang trước">‹</a>')
    for n in range(1, total + 1):
        if n in (1, total) or abs(n - cur) <= 2:
            items.append(f'<span class="cur">{n}</span>' if n == cur else f'<a href="{u(n)}">{n}</a>')
        elif items and not items[-1].endswith('…</span>'): items.append('<span class="gap">…</span>')
    if cur < total: items.append(f'<a href="{u(cur+1)}" aria-label="Trang sau">›</a>')
    return '<nav class="pager" aria-label="Phân trang">' + ''.join(items) + '</nav>'

def listing(base, title, plist, active, crumb, intro='', chips='', subcats='', eyebrow='Chuyên mục'):
    total = max(1, math.ceil(len(plist) / PER))
    for n in range(1, total + 1):
        chunk = plist[(n - 1) * PER: n * PER]
        grid = ''.join(card(p) for p in chunk) or '<p>Chưa có bài viết trong chuyên mục này.</p>'
        path = base + (f'page/{n}/' if n > 1 else '')
        body = f'''<section class="dark lines phero"><div class="wrap">{crumbs(crumb)}<span class="eyebrow" style="margin-top:18px">{esc(eyebrow)}</span>
<h1>{esc(title)}{f" <span style='color:var(--txt-d2);font-weight:500;font-size:.5em'>– trang {n}</span>" if n > 1 else ''}</h1>
{f'<p class="muted" style="max-width:680px;margin:0">{esc(intro)}</p>' if intro else ''}<div class="meta" style="margin-top:12px"><span>{len(plist)} bài viết</span></div>{chips}</div></section>
<div class="wrap list-wrap">{subcats if n == 1 else ''}<div class="cards">{grid}</div>{pager(base, n, total)}</div>'''
        page(path, f'{title}' + (f' – Trang {n}' if n > 1 else '') + ' – Magiwan', body, active, intro or f'{title} – Magiwan')

def chips_for(cid):
    ch = cat_chain(cid); par = ch[-2]['id'] if len(ch) > 1 else None
    sibs = [c for c in cats.values() if c['parent'] == (cats[cid]['parent'] if cid in cats else 0) and any(set(q['categories']) & descendants(c['id']) for q in posts)]
    if par is None and cid not in (8,): return ''
    sibs.sort(key=lambda c: c['name'])
    return '<div class="chips">' + ''.join(f'<a class="{"on" if c["id"]==cid else ""}" href="{{{{R}}}}{cat_url(c["id"])}">{esc(cn(c["id"]))}</a>' for c in sibs) + '</div>'

for cid, c in cats.items():
    ds = descendants(cid)
    pl = [p for p in posts if set(p['categories']) & ds]
    kids = [k for k in cats.values() if k['parent'] == cid and any(set(q['categories']) & descendants(k['id']) for q in posts)]
    sub = ''
    if kids:
        sub = '<div class="subcats">' + ''.join(f'<a class="lk" href="{{{{R}}}}{cat_url(k["id"])}">{esc(cn(k["id"]))}<small>{sum(1 for q in posts if set(q["categories"]) & descendants(k["id"]))} bài viết</small></a>' for k in kids) + '</div>'
    ch = cat_chain(cid)
    cr = [(cn(x['id']), cat_url(x['id'])) for x in ch[:-1]] + [(cn(cid), None)]
    listing(cat_url(cid), cn(cid), pl, top_section(cid), cr, INTRO.get(cid, ''), chips_for(cid), sub)

# Tin tức hub (tất cả tin + chuyên mục khác)
news = [p for p in posts if set(p['categories']) & (descendants(8) | {1})]
chips = '<div class="chips">' + ''.join(f'<a href="{{{{R}}}}{cat_url(c)}">{esc(cn(c))}</a>' for c in (60, 69, 332, 92, 1) if c in cats) + '</div>'
listing('tin-tuc/', 'Tin tức & Bản tin', news, 'Tin tức', [('Tin tức', None)], INTRO[8], chips, eyebrow='Tin tức')

# ---------------- Giới thiệu ----------------
gt = pages_by_slug.get('gioi-thieu')
gt_html = clean(gt['content']['rendered']) if gt else ''
intro_posts = [p for p in posts if set(p['categories']) & descendants(106)]
body = f'''<section class="dark lines phero"><div class="wrap">{crumbs([('Giới thiệu', None)])}<span class="eyebrow" style="margin-top:18px">Về chúng tôi</span>
<h1>Magiwan – Wireless World</h1><p class="muted" style="max-width:680px;margin:0">Công ty TNHH A.D.A (Asian Dragon Company Limited) – đơn vị cung cấp giải pháp giám sát, điều phối phương tiện và thiết bị không dây từ năm 2003.</p>
<div class="chips"><a href="{{{{R}}}}{cat_url(107)}">Tổng quan công ty</a><a href="{{{{R}}}}{cat_url(110)}">Văn hóa</a><a href="{{{{R}}}}{cat_url(109)}">Sự kiện</a><a href="{{{{R}}}}{cat_url(91)}">Tuyển dụng</a></div></div></section>
<div class="wrap layout"><article class="prose">{gt_html}</article>{sidebar(cid=107)}</div>
<section class="sec bg-soft"><div class="wrap"><div class="sec-head"><div><span class="eyebrow">Câu chuyện Magiwan</span><h2>Tổng quan, văn hóa & sự kiện</h2></div></div>
<div class="cards">{''.join(card(p) for p in intro_posts[:9])}</div></div></section>'''
page('gioi-thieu/', 'Giới thiệu – Magiwan | Công ty TNHH A.D.A', body, 'Giới thiệu', txt(gt_html)[:180] if gt_html else '')

# ---------------- Trang page có nội dung riêng (ngoài gioi-thieu) ----------------
for sl, pg in pages_by_slug.items():
    if sl in ('gioi-thieu', 'trang-chu', 'lien-he', 'tin-tuc', 'dich-vu'): continue
    ch = clean(pg['content']['rendered'])
    if len(txt(ch)) < 40: continue
    tt = html.unescape(txt(pg['title']['rendered']))
    target = PAGE_MAP.get(sl)
    path = f'trang/{sl}/'
    PAGE_MAP[sl + '#content'] = path
    body = f'''<section class="dark lines phero"><div class="wrap">{crumbs([(tt, None)])}<h1>{esc(tt)}</h1></div></section>
<div class="wrap layout"><article class="prose">{ch}{f'<p><a class="btn btn-o arrow" href="{{{{R}}}}{target}">Xem các bài viết liên quan</a></p>' if target else ''}</article>{sidebar(cid=94)}</div>'''
    page(path, f'{tt} – Magiwan', body, '', txt(ch)[:180])

# Alias trang cũ -> trang mới (giữ URL cũ hoạt động)
def alias(src, dst, title):
    depth = src.count('/')
    r = rel(depth)
    fp = os.path.join(OUT, src, 'index.html')
    if os.path.exists(fp): return
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, 'w').write(f'<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>{esc(title)} – Magiwan</title><meta http-equiv="refresh" content="0; url={r}{dst}"><link rel="canonical" href="{r}{dst}"></head><body><p>Trang đã chuyển tới <a href="{r}{dst}">{esc(title)}</a>.</p></body></html>')
for sl, dst in PAGE_MAP.items():
    if sl and '#' not in sl and dst and dst.rstrip('/') != sl:
        alias(sl + '/', dst, sl)

# ---------------- Liên hệ ----------------
MAIL_I = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>'
MAPQ = {k: 'https://www.google.com/maps?q=' + urllib.parse.quote(v) + '&output=embed' for k, v in {'tru-so': '106-108 Thống Nhất, Phú Thọ Hòa, Tân Phú, TP. Hồ Chí Minh', 'ha-noi': '28 Ngõ 210 Hoàng Quốc Việt, Nghĩa Đô, Hà Nội', 'da-nang': '39 Nguyễn Khoái, Hòa Cường, Đà Nẵng'}.items()}
MAP_JS = '''<script>(function(){var m=document.getElementById('office-map'),l=document.getElementById('map-label'),o=document.getElementById('map-open'),cs=document.querySelectorAll('.office[data-map]');if(!m)return;function pick(c,go){cs.forEach(function(x){x.classList.toggle('on',x===c);x.setAttribute('aria-pressed',x===c?'true':'false')});if(m.getAttribute('src')!==c.dataset.map)m.setAttribute('src',c.dataset.map);l.textContent=c.dataset.label;o.href=c.dataset.map.replace('&output=embed','');if(go){var r=m.getBoundingClientRect();if(r.top>innerHeight-160||r.bottom<0)m.scrollIntoView({behavior:'smooth',block:'center'})}}cs.forEach(function(c){c.addEventListener('click',function(e){if(e.target.closest('a'))return;pick(c,true)});c.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();pick(c,true)}})});var h=location.hash.slice(1),t=h&&document.getElementById(h);if(t&&t.dataset.map)pick(t,false);window.addEventListener('hashchange',function(){var x=document.getElementById(location.hash.slice(1));if(x&&x.dataset.map)pick(x,true)})})();</script>'''
SOCI = lambda k: f'<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">{SOC[k]}</svg>'
body = f'''<section class="dark lines phero sm"><div class="wrap">{crumbs([('Liên hệ', None)])}
<h1>Kết nối với Magiwan</h1><p class="muted" style="max-width:680px;margin:0">Nếu quý khách có gặp khó khăn vui lòng liên hệ với chúng tôi qua số Hotline 1900 6061 để được sự chăm sóc tốt nhất.</p></div></section>
<section class="contact-sec"><div class="wrap">
<div class="qstrip rv">
<a class="qc hot" href="tel:{HOT_RAW}"><span class="qi">{ic("phone")}</span><span><b>{HOT}</b><small>Hotline tư vấn & hỗ trợ kỹ thuật</small></span></a>
<a class="qc" href="{ZALO_URL}" target="_blank" rel="noopener"><span class="qi">{SOCI("zl")}</span><span><b>Zalo {ZALO}</b><small>Nhắn tin trực tiếp với bộ phận chăm sóc khách hàng</small></span></a>
<a class="qc" href="mailto:contact@magiwan.com"><span class="qi">{MAIL_I}</span><span><b>contact@magiwan.com</b><small>Gửi yêu cầu báo giá, tư vấn</small></span></a>
<a class="qc" href="https://www.facebook.com/magiwan.ada" target="_blank" rel="noopener"><span class="qi">{SOCI("fb")}</span><span><b>Facebook Magiwan</b><small>Cập nhật hoạt động và sản phẩm mới</small></span></a>
</div>
<div class="loc">
<div class="loc-list">
<div class="loc-head"><span class="eyebrow">Văn phòng</span><h2>Hệ thống văn phòng Magiwan</h2><p>Chọn một văn phòng để xem vị trí trên bản đồ.</p></div>
<div class="office main rv on" id="tru-so" data-map="{MAPQ['tru-so']}" data-label="Trụ sở chính – TP.HCM" tabindex="0" role="button" aria-pressed="true"><span class="oi">{ic("pin")}</span><span class="ob"><span class="tag">Trụ sở chính</span><h3>Công ty TNHH A.D.A</h3><span class="addr">106-108 Thống Nhất, P. Phú Thọ Hoà, TP.HCM</span></span><span class="mapbtn">Xem bản đồ</span></div>
<div class="office rv" id="ha-noi" data-map="{MAPQ['ha-noi']}" data-label="Chi nhánh Hà Nội" tabindex="0" role="button" aria-pressed="false"><span class="oi">{ic("pin")}</span><span class="ob"><span class="tag">Chi nhánh</span><h3>Hà Nội</h3><span class="addr">28 Ngõ 210 Hoàng Quốc Việt, P. Nghĩa Đô, TP. Hà Nội</span></span><span class="mapbtn">Xem bản đồ</span></div>
<div class="office rv" id="da-nang" data-map="{MAPQ['da-nang']}" data-label="Chi nhánh Đà Nẵng" tabindex="0" role="button" aria-pressed="false"><span class="oi">{ic("pin")}</span><span class="ob"><span class="tag">Chi nhánh</span><h3>Đà Nẵng</h3><span class="addr">39 Nguyễn Khoái, P. Hoà Cường, TP. Đà Nẵng</span></span><span class="mapbtn">Xem bản đồ</span></div>
</div>
<div class="map"><div class="map-cap"><b id="map-label">Trụ sở chính – TP.HCM</b><a id="map-open" href="{MAPQ['tru-so'].replace('&output=embed', '')}" target="_blank" rel="noopener">Mở Google Maps ↗</a></div><iframe id="office-map" title="Bản đồ văn phòng Magiwan" src="{MAPQ['tru-so']}" loading="lazy"></iframe></div>
</div>{MAP_JS}
</div></section>'''
page('lien-he/', 'Liên hệ – Magiwan | Công ty TNHH A.D.A', body, 'Liên hệ', 'Trụ sở 106-108 Thống Nhất, P. Phú Thọ Hoà, TP.HCM; chi nhánh Hà Nội, Đà Nẵng. Hotline 1900 6061.', cta=False)

# ---------------- Dịch vụ hub ----------------
def gcard(icon, title, desc, href, num='', feat=False):
    return f'<a class="gcard rv{" feat" if feat else ""}" href="{{{{R}}}}{href}"><span class="num">{num}</span><span class="ic">{ic(icon)}</span><h3>{esc(title)}</h3><p>{esc(desc)}</p><span class="more">Tìm hiểu →</span></a>'
def first_exc(slug, fallback):
    p = by_slug.get(slug); return (p['exc'] if p and p['exc'] else fallback)
SERV = [
 ('route', 'Giải pháp quản lý phương tiện', 'Giải pháp trọn gói theo chức năng và theo loại phương tiện: xe khách, xe tải, container, xe cơ giới, vận tải thủy…', cat_url(93), False),
 ('cam', 'Sản phẩm & thiết bị', 'Camera hành trình 4G/GPS, thiết bị GSHT, cảm biến, GSM modem và phụ kiện.', cat_url(94), False),
 ('route', 'Dragonfly', first_exc('dragonfly', 'Phần mềm quản lý, điều phối đội xe trực tuyến.'), U('dragonfly') or cat_url(95), False),
 ('wifi', 'Quản lý truy cập mạng WiFi', first_exc('v4-wifi', 'Phần mềm quản lý truy cập và sử dụng mạng WiFi.'), U('v4-wifi') or cat_url(95), False),
 ('code', 'Gia công phần mềm', first_exc('giacongphanmem', 'Phát triển phần mềm theo yêu cầu doanh nghiệp.'), U('giacongphanmem') or cat_url(95), False),
 ('ship', 'Xuất nhập khẩu', first_exc('xuat-nhap-khau', 'Dịch vụ xuất nhập khẩu thiết bị.'), U('xuat-nhap-khau') or cat_url(42), False),
]
cards_h = ''.join(gcard(a, b, c, d, f'0{i+1}', e) for i, (a, b, c, d, e) in enumerate(SERV))
body = f'''<section class="dark lines phero" style="padding-bottom:96px"><div class="wrap">{crumbs([('Dịch vụ', None)])}<span class="eyebrow" style="margin-top:18px">Dịch vụ</span>
<h1>Từ thiết bị đến phần mềm, từ camera đến dữ liệu</h1><p class="muted" style="max-width:680px;margin:0 0 40px">Magiwan cung cấp hệ sinh thái đầy đủ cho quản lý phương tiện và IoT: phần cứng, nền tảng phần mềm và dịch vụ tích hợp.</p>
<div class="gcards">{cards_h}</div></div></section>'''
page('dich-vu/', 'Dịch vụ – Magiwan', body, 'Dịch vụ')

# ---------------- Trang chủ ----------------
def tile(cid):
    n = sum(1 for q in posts if set(q['categories']) & descendants(cid))
    return f'<a class="tile rv" href="{{{{R}}}}{cat_url(cid)}">{ic(CAT_ICON.get(cid, "grid"), "ic")}<div><h3>{esc(cn(cid))}</h3><span>{n} sản phẩm & bài viết</span></div></a>'
prod_tiles = ''.join(tile(c) for c in (336, 345, 344, 100, 101, 102, 103, 95) if c in cats)
veh = [p for p in posts if 99 in p['categories']]
func = [p for p in posts if 98 in p['categories']]
sol_cards = ''.join(f'<a class="gcard rv" href="{{{{R}}}}{p["url"]}"><span class="ic">{ic("track" if i % 2 == 0 else "route")}</span><h3>{esc(p["title_t"])}</h3><p>{esc(p["exc"][:140])}</p><span class="more">Xem giải pháp →</span></a>' for i, p in enumerate(veh[:6]))
latest = [p for p in posts if set(p['categories']) & descendants(8)][:6]
sp = [p for p in posts if set(p['categories']) & descendants(94)][:4]
n_posts = len(posts); n_prod = len([p for p in posts if set(p['categories']) & descendants(94)])
body = f'''<section class="dark lines hero"><div class="wrap hg">
<div><span class="pill"><b></b> Giải pháp giám sát & điều phối phương tiện từ 2003</span>
<h1>Phát triển cộng đồng bằng <em>giải pháp không dây</em></h1>
<p class="lead">Camera hành trình 4G/GPS, thiết bị giám sát hành trình, giám sát nhiệt độ – độ ẩm và phần mềm quản lý Dragonfly. Một đối tác cho toàn bộ đội xe và tài sản di động của bạn.</p>
<div class="ctas"><a class="btn btn-p arrow" href="{{{{R}}}}lien-he/">Nhận tư vấn giải pháp</a><a class="btn btn-g" href="{{{{R}}}}{cat_url(94)}">Xem sản phẩm</a></div></div>
<div class="hero-art" aria-hidden="true"><span class="ring"></span><span class="ring"></span><span class="ring"></span><span class="core"></span><span class="sig"></span><span class="sig s2"></span><img src="{{{{R}}}}assets/img/symbol.png" alt=""></div>
</div>
<div class="wrap"><div class="trust">
<div><b>2003</b><span>Năm thành lập Công ty TNHH A.D.A</span></div>
<div><b>3<i>+</i></b><span>Văn phòng: TP.HCM, Hà Nội, Đà Nẵng</span></div>
<div><b>{n_prod}<i>+</i></b><span>Sản phẩm & giải pháp đã giới thiệu</span></div>
<div><b style="font-size:26px">{HOT}</b><span>Hotline tư vấn & hỗ trợ kỹ thuật</span></div>
</div></div></section>

<section class="sec" id="doi-tuong"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Bạn là ai?</span><h2>Lối tắt theo nhu cầu</h2></div><p>Chọn nhóm phù hợp để đến thẳng thông tin bạn cần – khách hàng doanh nghiệp, đối tác phân phối hay thành viên Magiwan.</p></div>
<div class="aud-tabs" role="tablist"><button role="tab" aria-selected="true" aria-controls="khach-hang">Khách hàng</button><button role="tab" aria-selected="false" aria-controls="doi-tac">Đối tác</button><button role="tab" aria-selected="false" aria-controls="noi-bo">Nội bộ</button></div>
<div class="aud-panel on" id="khach-hang" role="tabpanel"><div><h3>Quản lý đội xe của bạn</h3><p>Theo dõi, xem lại hành trình, giám sát hàng hóa và nhận báo giá thiết bị cho từng loại phương tiện.</p><a class="btn btn-o arrow" href="tel:{HOT_RAW}">Gọi {HOT}</a></div>
<div class="links-grid"><a class="lk" href="{{{{R}}}}{cat_url(336)}">Camera hành trình 4G/GPS<small>Thiết bị theo Nghị định 10/2020/NĐ-CP</small></a><a class="lk" href="{{{{R}}}}{cat_url(99)}">Giải pháp theo loại phương tiện<small>Xe khách, xe tải, container, xe cơ giới…</small></a><a class="lk" href="{{{{R}}}}{U('dragonfly') or cat_url(95)}">Phần mềm Dragonfly<small>Quản lý, điều phối đội xe trực tuyến</small></a><a class="lk" href="{{{{R}}}}{cat_url(344)}">Giám sát nhiệt độ, độ ẩm<small>Kho lạnh, thực phẩm, dược phẩm</small></a></div></div>
<div class="aud-panel" id="doi-tac" role="tabpanel"><div><h3>Hợp tác phân phối & tích hợp</h3><p>Dành cho đại lý, nhà thầu và đơn vị tích hợp muốn đưa giải pháp Magiwan đến khách hàng của mình.</p><a class="btn btn-o arrow" href="{{{{R}}}}lien-he/">Liên hệ kinh doanh</a></div>
<div class="links-grid"><a class="lk" href="{{{{R}}}}{U('giacongphanmem') or cat_url(95)}">Gia công phần mềm<small>Phát triển theo yêu cầu</small></a><a class="lk" href="{{{{R}}}}{U('xuat-nhap-khau') or 'dich-vu/'}">Xuất nhập khẩu<small>Nhập khẩu, phân phối thiết bị</small></a><a class="lk" href="{{{{R}}}}{cat_url(345)}">Phụ kiện camera<small>Camera chuyên dụng cho xe</small></a><a class="lk" href="{{{{R}}}}{cat_url(69)}">Tin tức chuyên ngành<small>Văn bản pháp quy vận tải</small></a></div></div>
<div class="aud-panel" id="noi-bo" role="tabpanel"><div><h3>Góc nhân viên Magiwan</h3><p>Bản tin, văn hóa, sự kiện và cơ hội nghề nghiệp trong công ty.</p><a class="btn btn-o arrow" href="{{{{R}}}}{cat_url(91)}">Xem vị trí tuyển dụng</a></div>
<div class="links-grid"><a class="lk" href="{{{{R}}}}{cat_url(60)}">Bản tin nội bộ<small>Bản tin Magiwan hàng tháng</small></a><a class="lk" href="{{{{R}}}}{cat_url(110)}">Văn hóa Magiwan<small>Giá trị & con người</small></a><a class="lk" href="{{{{R}}}}{cat_url(109)}">Sự kiện<small>Hoạt động, du lịch, triển lãm</small></a><a class="lk" href="{{{{R}}}}{cat_url(92)}">Video – hình ảnh<small>Khoảnh khắc Magiwan</small></a></div></div>
</div></section>

<section class="sec dark lines"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Hệ sinh thái giải pháp</span><h2 style="color:#fff">Từ thiết bị đến phần mềm,<br>từ camera đến dữ liệu</h2></div><p>Magiwan thiết kế, cung cấp và vận hành trọn vẹn chuỗi giải pháp giám sát – điều phối phương tiện và IoT.</p></div>
<div class="gcards">{cards_h}</div></div></section>

<section class="sec bg-soft"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Danh mục sản phẩm</span><h2>Thiết bị cho mọi bài toán giám sát</h2></div><a class="btn btn-o arrow" href="{{{{R}}}}{cat_url(94)}">Tất cả sản phẩm</a></div>
<div class="tiles">{prod_tiles}</div>
<div class="cards compact" style="margin-top:32px">{''.join(card(p, False) for p in sp)}</div></div></section>

<section class="sec dark lines"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Giải pháp theo loại phương tiện</span><h2 style="color:#fff">Cấu hình đúng cho từng đội xe</h2></div><a class="btn btn-g arrow" href="{{{{R}}}}{cat_url(99)}">Xem {len(veh)} giải pháp</a></div>
<div class="gcards">{sol_cards}</div>
<div class="chips" style="margin-top:30px">{''.join(f'<a href="{{{{R}}}}{p["url"]}">{esc(p["title_t"])}</a>' for p in func)}</div>
</div></section>

<section class="sec"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Tin tức & Bản tin</span><h2>Cập nhật từ Magiwan</h2></div><a class="btn btn-o arrow" href="{{{{R}}}}tin-tuc/">Tất cả {len(news)} bài viết</a></div>
<div class="cards">{''.join(card(p) for p in latest)}</div></div></section>'''
page('index.html', 'Magiwan – Wireless World | Giải pháp giám sát & quản lý phương tiện – Công ty TNHH A.D.A', body, '', depth=0)

# ---------------- 404 + search index + sitemap ----------------
page('404.html', 'Không tìm thấy trang – Magiwan', f'''<section class="dark lines hero" style="min-height:0;padding:120px 0"><div class="wrap" style="display:block;text-align:center"><span class="pill"><b></b> Lỗi 404</span><h1>Trang bạn tìm <em>không tồn tại</em></h1><p class="lead" style="margin:0 auto 30px">Đường dẫn có thể đã thay đổi trong lần làm mới website. Hãy dùng ô tìm kiếm hoặc quay về trang chủ.</p><div class="ctas" style="justify-content:center"><button class="btn btn-p" data-search>Tìm kiếm</button><a class="btn btn-g" href="index.html">Về trang chủ</a></div></div></section>''', depth=0)
f4 = os.path.join(OUT, '404.html'); h4 = open(f4).read()
h4 = h4.replace('<meta charset="utf-8">', '<meta charset="utf-8"><script>(function(){var s=location.pathname.split("/").filter(Boolean),b="/";if(/(github|gitlab)\\.io$/.test(location.hostname)&&s.length)b="/"+s[0]+"/";document.write(\'<base href="\'+b+\'">\');document.documentElement.setAttribute("data-root",b)})();</script>', 1)
open(f4, 'w').write(h4)
open(os.path.join(OUT, '.nojekyll'), 'w').write('')
idx = [{'t': p['title_t'], 'u': p['url'], 'c': cn(p['pcat']), 'd': vdate(p['date']), 'x': txt(p['clean'])[:400]} for p in posts]
idx += [{'t': cn(c), 'u': cat_url(c), 'c': 'Chuyên mục', 'd': '', 'x': ''} for c in cats if any(set(q['categories']) & descendants(c) for q in posts)]
idx += [{'t': t, 'u': u, 'c': 'Trang', 'd': '', 'x': ''} for t, u in (('Giới thiệu', 'gioi-thieu/'), ('Liên hệ', 'lien-he/'), ('Dịch vụ', 'dich-vu/'), ('Tin tức', 'tin-tuc/'))]
open(f'{OUT}/assets/js/search-index.js', 'w').write('window.MGW_IDX=' + json.dumps(idx, ensure_ascii=False, separators=(',', ':')) + ';')
urls = [''] + [p['url'] for p in posts] + [cat_url(c) for c in cats] + ['gioi-thieu/', 'lien-he/', 'dich-vu/', 'tin-tuc/']
open(f'{OUT}/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>https://www.magiwan.vn/{u}</loc></url>' for u in urls) + '</urlset>')
open(f'{OUT}/robots.txt', 'w').write('User-agent: *\nAllow: /\nSitemap: https://www.magiwan.vn/sitemap.xml\n')
print('built', len(posts), 'posts', len(cats), 'cats')
