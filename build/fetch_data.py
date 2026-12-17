"""Pull every number the profile draws straight from GitHub.

Writes three files the renderers read:
  build/grid.json   the contribution calendar, 53 weeks of 7 days
  build/stats.json  commits, pull requests, issues, public repositories
  build/langs.json  bytes per language across the public repos, and stars

Run it with GITHUB_TOKEN in the environment (the Action does) or without it
for a single manual run. Nothing here is typed by hand.
"""
import json, os, re, sys, urllib.request, urllib.error, urllib.parse, datetime

USER = os.environ.get('GH_USER') or (sys.argv[1] if len(sys.argv) > 1 else 'EngMohamedelabsy')
TOKEN = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or ''
API = 'https://api.github.com'


def get(url, accept='application/vnd.github+json'):
    h = {'User-Agent': 'profile-panel', 'Accept': accept}
    if TOKEN:
        h['Authorization'] = 'Bearer ' + TOKEN
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return json.load(r)


def get_text(url):
    h = {'User-Agent': 'profile-panel'}
    if TOKEN:
        h['Authorization'] = 'Bearer ' + TOKEN
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


# ---- the contribution calendar, straight from the public page ----------------
html = get_text('https://github.com/users/%s/contributions' % USER)
rows = []
for chunk in html.split('<td')[1:]:
    d = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', chunk)
    l = re.search(r'data-level="(\d)"', chunk)
    c = re.search(r'>\s*(No|\d[\d,]*)\s+contribution', chunk)
    if not (d and l):
        continue
    n = 0
    if c:
        n = 0 if c.group(1) == 'No' else int(c.group(1).replace(',', ''))
    rows.append({'date': d.group(1), 'level': int(l.group(1)), 'count': n})
rows.sort(key=lambda r: r['date'])
if len(rows) < 300:
    raise SystemExit('only %d day cells parsed - refusing to write a short grid' % len(rows))

first = datetime.date.fromisoformat(rows[0]['date'])
pad = (first.weekday() + 1) % 7                      # Sunday = 0
cells = [{'date': None, 'level': 0, 'count': 0} for _ in range(pad)] + rows
while len(cells) % 7:
    cells.append({'date': None, 'level': 0, 'count': 0})
weeks = [cells[i:i + 7] for i in range(0, len(cells), 7)]
total = sum(r['count'] for r in rows)
json.dump({'weeks': weeks, 'total': total}, open('build/grid.json', 'w'))
active = sum(1 for r in rows if r['count'] > 0)
print('grid: %d weeks, %d active days, %d contributions' % (len(weeks), active, total))

# ---- the four numbers -------------------------------------------------------
def search_count(q, kind='issues'):
    url = '%s/search/%s?q=%s&per_page=1' % (API, kind, urllib.parse.quote(q))
    return int(get(url, 'application/vnd.github.cloak-preview+json' if kind == 'commits' else 'application/vnd.github+json')['total_count'])

commits = search_count('author:%s' % USER, 'commits')
prs = search_count('author:%s type:pr' % USER)
issues = search_count('author:%s type:issue' % USER)

repos, page = [], 1
while True:
    chunk = get('%s/users/%s/repos?per_page=100&page=%d&type=owner' % (API, USER, page))
    if not chunk:
        break
    repos += [r for r in chunk if not r['fork']]
    if len(chunk) < 100:
        break
    page += 1
public = len(repos)
stars = sum(r['stargazers_count'] for r in repos)

stats = {'commits': commits, 'prs': prs, 'issues': issues, 'repos': public,
         'stars': stars, 'active_days': active, 'contributions': total}
json.dump(stats, open('build/stats.json', 'w'))
print('stats: %s' % stats)

# ---- language bytes across those repos --------------------------------------
langs = {}
for r in repos:
    try:
        for name, n in get('%s/repos/%s/languages' % (API, r['full_name'])).items():
            langs[name] = langs.get(name, 0) + n
    except urllib.error.HTTPError as e:
        print('  skip %s: %s' % (r['full_name'], e))
order = sorted(langs.items(), key=lambda kv: -kv[1])
json.dump({'langs': order, 'total': sum(langs.values()), 'stars': stars}, open('build/langs.json', 'w'))
print('languages: %d, %d bytes' % (len(order), sum(langs.values())))
