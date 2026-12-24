import sys
from pathlib import Path
sys.path.insert(0,'tmp/soutenance-verification-20261221/.tools')
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome')
 page=b.new_page(viewport=dict(width=450,height=450))
 for f in Path('presentation/assets').glob('*.svg'):
  page.set_content('<style>*{margin:0}svg{width:440px;height:440px}</style>'+f.read_text(encoding='utf8'))
  page.locator('svg').screenshot(path=str(f.with_suffix('.png')),omit_background=True)
 b.close()

