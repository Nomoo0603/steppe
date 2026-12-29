"""Turn the repository's evidence docs into website pages.

The Markdown files in docs/ stay the one source: the incident report, the claims-and-evidence
table, the pilot guide and the sample report are converted here, at build time, into pages in
the site's design. Only the small Markdown subset those files use is supported: headings,
paragraphs, lists (nested by two spaces), tables, fenced code, links, inline code, bold and italic.

Links between these docs become links between their pages. Other repository links, and inline
code that names a file in the repository, link to that file on GitHub so a reader can check the
claim. A link that resolves to nothing stops the build.

A line that carries <!-- site:omit --> stays in the doc but is left off the website. It is used
only for statements the site must not make: who has not used the project yet (AGENTS.md) and
pointers to the unpublished study (tests/test_study_plan.py). Tests hold it to that.
"""
import html
import posixpath
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/Nomoo0603/steppe'
OMIT = '<!-- site:omit -->'
# Doc path (from the repository root) -> site route.
ROUTES = {
    'docs/fp16-attention-incident.md': '/incident',
    'docs/claims-and-evidence.md': '/evidence',
    'docs/pilot/README.md': '/pilot',
    'docs/pilot/reference-report.md': '/sample-report',
}
SITE_URLS = {'https://www.steppe.works/grid': '/grid', 'https://www.steppe.works/about': '/about',
             'https://www.steppe.works/': '/', 'https://www.steppe.works': '/'}
# The claims table writes raw/, control/ and execution-history/ for files under this folder.
NVIDIA = 'evidence/milestone3/nvidia-reference/'
LIST_ITEM = re.compile(r'(\s*)(-|\d+\.) (.*)')
BLOCK_START = re.compile(r'(#{1,4} |```|\||\s*(-|\d+\.) )')


def slug(text):
    """GitHub's heading anchors, so links like #prior-reports work on both."""
    return re.sub(r'[^\w\- ]', '', text.strip().lower()).replace(' ', '-')


def plain(md):
    """Visible text of one line of Markdown."""
    text = re.sub(r'\[([^\]]+)\]\([^)\s]+\)', r'\1', md)
    return re.sub(r'\*\*|(?<![\w*])\*(?=\S)|(?<=\S)\*(?![\w*])|`', '', text).strip()


def github(path, fragment=''):
    kind = 'tree' if (ROOT / path).is_dir() else 'blob'
    return '%s/%s/main/%s%s' % (REPO, kind, path.rstrip('/'), '#' + fragment if fragment else '')


def resolve(target, doc):
    """Where a Markdown link in `doc` should point on the website."""
    if target.startswith('#'):
        return target
    if target in SITE_URLS:
        return SITE_URLS[target]
    if re.match(r'https?://', target):
        return target
    path, _, fragment = target.partition('#')
    full = posixpath.normpath(posixpath.join(posixpath.dirname(doc), path))
    if full in ROUTES:
        return ROUTES[full] + ('#' + fragment if fragment else '')
    if (ROOT / full).exists():
        return github(full, fragment)
    raise ValueError('%s links to %s, which does not exist' % (doc, target))


def file_link(token, doc):
    """Inline code that names a repository file links to it; anything else stays plain code."""
    if not re.fullmatch(r'[\w.\-/]+(#[\w\-]+)?', token) or ('/' not in token and '.' not in token):
        return None
    path, _, fragment = token.partition('#')
    for candidate in (path, posixpath.join(posixpath.dirname(doc), path), NVIDIA + path):
        candidate = posixpath.normpath(candidate)
        if candidate in ROUTES:
            return ROUTES[candidate] + ('#' + fragment if fragment else '')
        if '/' in candidate and (ROOT / candidate).exists():
            return github(candidate, fragment)
    return None


def emphasis(text):
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    return re.sub(r'(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])', r'<em>\1</em>', text)


def inline(md, doc):
    codes, links = [], []

    def stash_code(m):
        codes.append(m.group(1))
        return '\x00%d\x00' % (len(codes) - 1)

    def stash_link(m):
        links.append((m.group(1), resolve(html.unescape(m.group(2)), doc)))
        return '\x01%d\x01' % (len(links) - 1)

    def code(index, linked):
        token = codes[index]
        # Paths may wrap after a slash, never inside a name.
        tag = '<code>%s</code>' % html.escape(token, quote=False).replace('/', '/<wbr>')
        url = file_link(token, doc) if linked else None
        return '<a href="%s">%s</a>' % (html.escape(url), tag) if url else tag

    text = html.escape(re.sub(r'`([^`]+)`', stash_code, md), quote=False)
    text = emphasis(re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', stash_link, text))

    def link(m):
        label, url = links[int(m.group(1))]
        label = re.sub('\x00(\\d+)\x00', lambda c: code(int(c.group(1)), False), emphasis(label))
        return '<a href="%s">%s</a>' % (html.escape(url), label)

    text = re.sub('\x01(\\d+)\x01', link, text)
    return re.sub('\x00(\\d+)\x00', lambda c: code(int(c.group(1)), True), text)


def verdict(cell_html):
    return re.sub(r'^(ACCEPT|REJECT)\b', lambda m: '<span class="v-%s">%s</span>' % (m.group(1).lower(), m.group(1)), cell_html)


def cells(row):
    return [c.strip() for c in row.strip().strip('|').split('|')]


def table(rows, doc):
    head, rule, body = cells(rows[0]), cells(rows[1]), [cells(r) for r in rows[2:]]
    if not any(head):
        # A two-column table with an empty header is a list of named facts.
        trs = ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % (inline(r[0], doc), inline(r[1], doc)) for r in body)
        return '<div class="table-wrap"><table class="facts"><tbody>%s</tbody></table></div>' % trs
    num = [c.endswith(':') and not c.startswith(':') for c in rule]
    ths = ''.join('<th scope="col"%s>%s</th>' % (' class="num"' if num[k] else '', inline(h, doc)) for k, h in enumerate(head))
    trs = ''.join('<tr>%s</tr>' % ''.join(
        '<td data-label="%s"%s>%s</td>' % (html.escape(plain(head[k])), ' class="num"' if num[k] else '', verdict(inline(c, doc)))
        for k, c in enumerate(r)) for r in body)
    return '<div class="table-wrap"><table class="stack"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (ths, trs)


def listing(lines, doc):
    items = []
    for line in lines:
        m = LIST_ITEM.match(line)
        if m:
            items.append([len(m.group(1)), m.group(2) != '-', m.group(3)])
        else:
            items[-1][2] += ' ' + line.strip()

    def render(k):
        indent, ordered = items[k][0], items[k][1]
        out = ['<ol>' if ordered else '<ul>']
        while k < len(items) and items[k][0] == indent:
            text, k = inline(items[k][2], doc), k + 1
            child = ''
            if k < len(items) and items[k][0] > indent:
                child, k = render(k)
            out.append('<li>%s%s</li>' % (text, child))
        out.append('</ol>' if ordered else '</ul>')
        return ''.join(out), k

    return render(0)[0]


def render(doc):
    """Return (title, body HTML, [(anchor, heading)] for the level-2 headings) for one doc."""
    lines = [line for line in (ROOT / doc).read_text().split('\n') if OMIT not in line]
    title, out, toc, i = None, [], [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith('```'):
            j = i + 1
            while not lines[j].startswith('```'):
                j += 1
            out.append('<pre class="code"><code>%s</code></pre>' % html.escape('\n'.join(lines[i + 1:j]), quote=False))
            i = j + 1
        elif re.match(r'#{1,4} ', line):
            level, text = len(line.split(' ', 1)[0]), line.split(' ', 1)[1]
            if level == 1:
                title = plain(text)
            else:
                anchor = slug(plain(text))
                if level == 2:
                    toc.append((anchor, plain(text)))
                out.append('<h%d id="%s">%s</h%d>' % (level, anchor, inline(text, doc), level))
            i += 1
        elif line.startswith('|') and i + 1 < len(lines) and re.match(r'\|\s*:?-{3,}', lines[i + 1]):
            j = i
            while j < len(lines) and lines[j].startswith('|'):
                j += 1
            out.append(table(lines[i:j], doc))
            i = j
        elif LIST_ITEM.match(line):
            j = i
            while j < len(lines) and lines[j].strip() and (LIST_ITEM.match(lines[j]) or lines[j].startswith('  ')):
                j += 1
            out.append(listing(lines[i:j], doc))
            i = j
        else:
            j = i
            while j < len(lines) and lines[j].strip() and not BLOCK_START.match(lines[j]):
                j += 1
            out.append('<p>%s</p>' % inline(' '.join(part.strip() for part in lines[i:j]), doc))
            i = j
    if not title:
        raise ValueError('%s has no title' % doc)
    return title, '\n'.join(out), toc


def omitted(doc):
    """The doc lines the website leaves out."""
    return [line for line in (ROOT / doc).read_text().split('\n') if OMIT in line]
