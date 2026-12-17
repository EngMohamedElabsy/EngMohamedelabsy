"""Point the README at freshly rendered panels, name them by their content, and
drop the generation before last so the assets folder does not grow forever."""
import glob, hashlib, os, re, sys, xml.etree.ElementTree as ET

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
KINDS = {'banner': 'build/assets/banner.svg',
         'pacman': 'build/assets/pacman.svg',
         'numbers': 'build/assets/numbers.svg'}
readme_path = os.path.join(ROOT, 'README.md')
readme = open(readme_path).read()
published = []
for kind, src in KINDS.items():
    data = open(os.path.join(ROOT, src), 'rb').read()
    ET.fromstring(data)                      # never publish a file that is not valid xml
    name = 'assets/%s-%s.svg' % (kind, hashlib.sha256(data).hexdigest()[:7])
    open(os.path.join(ROOT, name), 'wb').write(data)
    before = re.findall(r'assets/%s-[0-9a-f]{7}\.svg' % kind, readme)
    readme = re.sub(r'assets/%s-[0-9a-f]{7}\.svg' % kind, name, readme)
    keep = {os.path.basename(name)} | {os.path.basename(p) for p in before}
    for f in glob.glob(os.path.join(ROOT, 'assets', '%s-*.svg' % kind)):
        if os.path.basename(f) not in keep:
            os.remove(f)
    published.append(name)
open(readme_path, 'w').write(readme)
print('published ' + ' '.join(published))
