"""Rebuild static episode pages from their JSON records using Python 3.

Most fields are plain text and are escaped. These few are trusted HTML written by the editors, for <code>, <i> and
links: story.inc.html, extras_note, every extras[].note, bgm.note and every credits item.
bgm.audio is optional and must be a short excerpt; full-length music stays off the site (only its project).
"""
from html import escape
import hashlib
import json
from pathlib import Path
from string import Template
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Template((ROOT / 'templates/episode.html').read_text())
VOLUME_TEMPLATE = Template((ROOT / 'templates/volume.html').read_text())
# The home page lists this many of the newest episodes; every episode is on its volume's page.
LATEST = 6
# Changes with atlas.css, so browsers fetch the new sheet instead of a cached one (Pages caches it for 4 hours).
CSS_VERSION = hashlib.sha1((ROOT / 'atlas.css').read_bytes()).hexdigest()[:8]


def bilibili_id(url, record):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname not in ('www.bilibili.com', 'bilibili.com', 'b23.tv'):
        raise ValueError(f'Invalid Bilibili URL in {record}')
    parts = [p for p in parsed.path.split('/') if p]
    if len(parts) >= 2 and parts[0] == 'video' and parts[1].startswith('BV'):
        return parts[1]
    raise ValueError(f'Bilibili URL without a BV id in {record}')


def clock(seconds):
    return f'{seconds // 60:02d}:{seconds % 60:02d}'


def sidebar(volumes, root, here=None):
    """The volume menu, a sticky sidebar on wide screens (hidden below 1080 px, where the home page's
    「按卷浏览」 section does the job). `here` is the folder of the current volume or episode: that volume
    opens to list its episodes in code order, and the current page is marked."""
    rows = []
    for folder, volume, items in sorted(volumes, key=lambda v: v[1]['number']):
        opened = here is not None and (here == folder or here.parent == folder)
        href = escape(root + folder.relative_to(ROOT).as_posix() + '/')
        mark = ' aria-current="page"' if here == folder else ''
        state = ' class="open"' if opened else ''
        row = (f'<li{state}><a href="{href}"{mark}><span>{escape(volume["label"])}</span>'
               f'{escape(volume["title"])}<small>{len(items)} 集</small></a>')
        if opened and items:
            row += '<ol>' + ''.join(
                f'<li><a href="{escape(root + f.relative_to(ROOT).as_posix())}/"'
                + (' aria-current="page"' if here == f else '')
                + f'><span>{escape(d["code"])}</span>{escape(d["title"])}</a></li>'
                for f, d in sorted(items, key=lambda it: it[1]['code'])) + '</ol>'
        rows.append(row + '</li>')
    return ('<aside class="sidebar" aria-label="分卷目录"><p class="sidebar-title">分卷目录</p><ol>'
            + ''.join(rows) + '</ol></aside>')


def render(record, volumes):
    data = json.loads(record.read_text())
    folder = record.parent

    def asset(name):
        path = (folder / name).resolve()
        if not path.is_relative_to(folder) or not path.is_file():
            raise ValueError(f'Missing episode asset: {name}')
        return escape(name)

    def card(take, note_html=False):
        label, title = escape(take['label']), escape(take['title'])
        note = take['note'] if note_html else escape(take['note'])
        audio = asset(take['audio'])
        # a card without a project is a clip of an original recording (02-04): only its MP3
        links = (f'<a download href="{asset(take["project"])}">下载工程 ↓</a>' if take.get('project') else '') + f'<a download href="{audio}">MP3 ↓</a>'
        return f'''<article class="recording">
      <h3><i>{label}</i> {title}</h3><p>{note}</p>
      <audio controls preload="none" aria-label="试听 {label} · {title}" src="{audio}"></audio>
      <div>{links}</div>
    </article>'''

    fields = {k: escape(str(v)) for k, v in data.items() if isinstance(v, (str, int, float))}
    fields['root'] = '../' * len(folder.relative_to(ROOT).parts)
    fields['css_version'] = CSS_VERSION
    fields['sidebar'] = sidebar(volumes, fields['root'], folder)
    fields['code'] = escape(data.get('code') or f"第 {data['number']} 集")
    # Every episode from 01-02 on has a subtitle naming what it is about: 课本里的第二条线 / 奥尔加农 · 早期复调.
    subtitle = data.get('subtitle', '')
    fields['subtitle_html'] = f'<span class="subtitle">{escape(subtitle)}</span>' if subtitle else ''
    fields['page_title'] = escape(data['title'] + (f'：{subtitle}' if subtitle else ''))
    art = data.get('illustration')
    fields['illustration'] = (f'<img class="chapter-art" src="{asset(art["src"])}" '
                              f'alt="{escape(art["alt"])}">') if art else ''
    story = folder / 'story.inc.html'
    fields['story'] = story.read_text() if story.is_file() else ''
    fields['recordings'] = '\n'.join(card(t) for t in data['takes'])
    fig = data.get('listen_figure')
    fields['listen_figure'] = (f'<figure class="listen-figure"><img src="{asset(fig["src"])}" loading="lazy" '
                               f'alt="{escape(fig["alt"])}"></figure>') if fig else ''

    extras = data.get('extras') or []
    fields['extras'] = '' if not extras else f'''<section class="extras" aria-labelledby="extras-title">
    <div class="volume"><h2 id="extras-title">{escape(data.get('extras_title', '更多示例'))}</h2></div>
    <p>{data.get('extras_note', '')}</p>
    <div class="recordings">{''.join(card(t, note_html=True) for t in extras)}</div>
  </section>'''

    bgm = data.get('bgm')
    # Full-length music is not kept on the site: a bgm has its project, and at most a short audio excerpt.
    bgm_audio = '' if not bgm or not bgm.get('audio') else (
        f'<audio controls preload="none" aria-label="试听 {escape(bgm["title"])}片段" src="{asset(bgm["audio"])}"></audio>')
    bgm_links = '' if not bgm else (f'<a download href="{asset(bgm["project"])}">下载工程 ↓</a>' +
                                    (f'<a download href="{asset(bgm["audio"])}">片段 MP3 ↓</a>' if bgm.get('audio') else ''))
    fields['bgm'] = '' if not bgm else f'''<section class="bgm" aria-labelledby="bgm-title">
    <div class="volume"><h2 id="bgm-title">{escape(bgm['title'])}</h2></div>
    <div class="bgm-row">
      <div><p>{bgm['note']}</p>
        {bgm_audio}
        <div class="downloads">{bgm_links}</div></div>
      {'' if not bgm.get('install') else f'<div class="needs"><strong>先装好乐器</strong><code>{escape(bgm["install"])}</code></div>'}
    </div>
  </section>'''

    credits = data.get('credits') or []
    fields['credits'] = '' if not credits else (
        '<section class="credits" aria-labelledby="credits-title"><h2 id="credits-title">出处</h2><ul>'
        + ''.join(f'<li>{c}</li>' for c in credits) + '</ul></section>')

    url = data.get('bilibili_url')
    fields['player'] = ''
    if url:
        bvid = bilibili_id(url, record)
        link = f'https://www.bilibili.com/video/{bvid}'
        chapters = ''.join(f'<li><a href="{escape(link)}?t={t}"><time>{clock(t)}</time>{escape(name)}</a></li>'
                           for t, name in data.get('chapters', []))
        fields['player'] = f'''<section class="watch" aria-labelledby="watch-title">
    <div class="volume"><span>视频讲解</span><h2 id="watch-title">先看一遍</h2></div>
    <div class="watch-row">
      <div class="player"><iframe src="https://player.bilibili.com/player.html?bvid={bvid}&amp;page=1&amp;autoplay=0&amp;high_quality=1"
        title="视频：{escape(data['title'])}" loading="lazy" allowfullscreen
        sandbox="allow-scripts allow-same-origin allow-popups allow-presentation"></iframe></div>
      <div class="watch-side"><p>{escape(data.get('video_note', ''))}</p>
        <ol class="chapters">{chapters}</ol>
        <p><a class="out" href="{escape(link)}">到 B 站观看、评论 ↗</a></p></div>
    </div>
  </section>'''
    return TEMPLATE.substitute(fields)


def entry(folder, data, root):
    """One catalog row, linked from a page whose path to the site root is `root`."""
    if not data.get('date'):
        raise ValueError(f'Episode without a date: {folder}')
    small = [data['date']]
    if data.get('bilibili_url') and data.get('duration'):
        small.append(f"视频 {data['duration']}")
    small.append('工程与试听')
    subtitle = data.get('subtitle', '')
    href = escape(root + folder.relative_to(ROOT).as_posix() + '/')
    return (f'<a class="episode" href="{href}"><span class="num">{escape(data["code"])}</span><div>'
            f'<small>{escape(" · ".join(small))}</small><h3>{escape(data["title"])}'
            + (f'<span class="subtitle">{escape(subtitle)}</span>' if subtitle else '') + '</h3></div></a>')


def newest_first(items):
    """Newest date first; on the same date the later episode code first."""
    return sorted(items, key=lambda it: (it[1]['date'], it[1]['code']), reverse=True)


def render_volume(folder, volume, items, volumes):
    fields = {k: escape(str(v)) for k, v in volume.items()}
    fields.update(root='../../', css_version=CSS_VERSION, count=str(len(items)),
                  sidebar=sidebar(volumes, '../../', folder),
                  episodes='\n'.join(entry(f, d, '../../') for f, d in newest_first(items)))
    (folder / 'index.html').write_text(VOLUME_TEMPLATE.substitute(fields))


def render_index(volumes):
    """The home page: the newest episodes across all volumes, then one row per volume. Written between the
    <!-- catalog --> and <!-- /catalog --> markers, and the volume sidebar between <!-- sidebar --> and
    <!-- /sidebar -->; the rest of index.html is edited by hand."""
    import re
    everything = [it for _, _, items in volumes for it in items]
    latest = '\n'.join(entry(f, d, '') for f, d in newest_first(everything)[:LATEST])
    rows = []
    for folder, volume, items in sorted(volumes, key=lambda v: v[1]['number']):
        last = newest_first(items)[0][1]['date'] if items else ''
        rows.append(f'<a class="episode volume-row" href="{escape(folder.relative_to(ROOT).as_posix())}/">'
                    f'<span class="num">{escape(volume["label"])}</span><div><small>{len(items)} 集'
                    + (f' · 最近更新 {escape(last)}' if last else '') + f'</small><h3>{escape(volume["title"])}</h3></div></a>')
    catalog = (f'<!-- catalog -->\n<section class="catalog" id="latest"><div class="volume"><span>最新</span><h2>最近更新</h2></div>\n'
               f'{latest}</section>\n<section class="catalog" id="volumes"><div class="volume"><span>分卷</span><h2>按卷浏览</h2></div>\n'
               + '\n'.join(rows) + '</section>\n<!-- /catalog -->')
    index = ROOT / 'index.html'
    html = index.read_text()
    html, n = re.subn(r'<!-- catalog -->.*?<!-- /catalog -->', lambda m: catalog, html, flags=re.S)
    if n != 1:
        raise ValueError('index.html needs exactly one <!-- catalog --> … <!-- /catalog --> block')
    side = f'<!-- sidebar -->{sidebar(volumes, "")}<!-- /sidebar -->'
    html, n = re.subn(r'<!-- sidebar -->.*?<!-- /sidebar -->', lambda m: side, html, flags=re.S)
    if n != 1:
        raise ValueError('index.html needs exactly one <!-- sidebar --> … <!-- /sidebar --> block')
    index.write_text(re.sub(r'href="atlas\.css(\?v=[0-9a-f]+)?"', f'href="atlas.css?v={CSS_VERSION}"', html))


if __name__ == '__main__':
    # Read every record first: each page's sidebar lists all volumes.
    volumes = []
    for vfile in sorted(ROOT.glob('volumes/*/volume.json')):
        items = [(r.parent, json.loads(r.read_text())) for r in sorted(vfile.parent.glob('*/episode.json'))]
        volumes.append((vfile.parent, json.loads(vfile.read_text()), items))
    stray = set(ROOT.glob('volumes/*/*/episode.json')) - {f / 'episode.json' for _, _, its in volumes for f, _ in its}
    if stray:
        raise ValueError(f'Episodes in a folder without volume.json: {sorted(stray)}')
    for folder, volume, items in volumes:
        for episode, _ in items:
            (episode / 'index.html').write_text(render(episode / 'episode.json', volumes))
        render_volume(folder, volume, items, volumes)
    render_index(volumes)
