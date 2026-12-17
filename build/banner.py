import json
_st=json.load(open('build/stats.json'))
W,H=820,132
MONO="ui-monospace,Menlo,Consolas,'DejaVu Sans Mono',monospace"
o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Mohamed Elabsy, AI Engineer and Data Analyst">']
o.append(f'<rect width="{W}" height="{H}" rx="10" fill="#0b0f14"/>')
o.append(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="10" fill="none" stroke="#1b2530"/>')
# name
o.append(f'<text x="34" y="56" font-family="{MONO}" font-size="34" font-weight="700" fill="#e6edf3" letter-spacing="0.5">Mohamed Elabsy</text>')
# role, in the two greens the panel already uses
o.append(f'<text x="34" y="86" font-family="{MONO}" font-size="15" font-weight="600" fill="#39d353">AI Engineer<tspan fill="#4d5560" font-weight="400">  ·  </tspan><tspan fill="#2ea043">Machine Learning &amp; Data Analysis</tspan></text>')
# one concrete line
o.append(f'<text x="34" y="110" font-family="{MONO}" font-size="11.5" fill="#7d8590">{_st["repos"]} public repos, including a credit-card fraud detector running on XGBoost.</text>')
# a quiet marker on the right, in the panel's own colours
o.append(f'<circle cx="{W-40}" cy="46" r="5" fill="#39d353"/>')
o.append(f'<circle cx="{W-40}" cy="66" r="5" fill="#2ea043" opacity="0.55"/>')
o.append(f'<circle cx="{W-40}" cy="86" r="5" fill="#1b2530"/>')
o.append('</svg>')
__import__('os').makedirs('build/assets',exist_ok=True)
open('build/assets/banner.svg','w').write('\n'.join(o))
print('banner written', len('\n'.join(o)))
