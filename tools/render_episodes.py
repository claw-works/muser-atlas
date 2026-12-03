"""Rebuild static episode pages from their JSON records using Python 3."""
from html import escape
import json
from pathlib import Path
from string import Template
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Template((ROOT / 'templates/episode.html').read_text())


def render(record):
    data = json.loads(record.read_text())
    folder = record.parent

    def asset(name):
        path = (folder / name).resolve()
        if not path.is_relative_to(folder) or not path.is_file():
            raise ValueError(f'Missing episode asset: {name}')
        return escape(name)

    fields = {k: escape(str(v)) for k, v in data.items()}
    fields['root'] = '../' * len(folder.relative_to(ROOT).parts)
    art = data.get('illustration')
    fields['illustration'] = (f'<img class="chapter-art" src="{asset(art["src"])}" '
                              f'alt="{escape(art["alt"])}">') if art else ''
    story = folder / 'story.inc.html'
    fields['story'] = story.read_text() if story.is_file() else ''
    cards = []
    for take in data['takes']:
        label, title, note = (escape(take[k]) for k in ('label', 'title', 'note'))
        audio, project = asset(take['audio']), asset(take['project'])
        cards.append(f'''<article class="recording">
      <h3><i>{label}</i> {title}</h3><p>{note}</p>
      <audio controls preload="none" aria-label="试听 {label} · {title}" src="{audio}"></audio>
      <div><a download href="{project}">下载工程 ↓</a><a download href="{audio}">MP3 ↓</a></div>
    </article>''')
    fields['recordings'] = '\n'.join(cards)
    url = data.get('bilibili_url')
    fields['video'] = '将在哔哩哔哩（B 站）发布。'
    if url:
        parsed = urlsplit(url)
        if parsed.scheme != 'https' or parsed.hostname not in ('www.bilibili.com', 'bilibili.com', 'b23.tv'):
            raise ValueError(f'Invalid Bilibili URL in {record}')
        fields['video'] = f'<a href="{escape(url)}">到 B 站观看 ↗</a>'
    return TEMPLATE.substitute(fields)


if __name__ == '__main__':
    for record in sorted(ROOT.glob('volumes/*/*/episode.json')):
        record.with_name('index.html').write_text(render(record))
