import os,sys
sys.path.insert(0,'tmp/soutenance-verification-20261221/.tools')
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',args=['--disable-gpu'])
 for role,views in [('client',['dashboard','tickets/new']),('technician',['tickets/assigned']),('admin',['dashboard','users'])]:
  page=b.new_page(viewport={'width':1440,'height':810},device_scale_factor=1.5)
  def shot(name):
   page.wait_for_timeout(1450)
   print(name,page.url,page.locator('body').inner_text()[:60],flush=True)
   page.screenshot(path='presentation/assets/'+name+'.png')
  page.goto('http://127.0.0.1:5174/login')
  if role=='client':shot('login')
  page.locator('input[type=email]').fill(role+'@example.org',timeout=5000)
  page.locator('input[type=password]').fill(os.environ['DEMO_PASS'])
  page.locator('input[type=password]').press('Enter')
  page.wait_for_timeout(1800)
  for v in views:
   page.goto('http://127.0.0.1:5174/'+role+'/'+v)
   shot(role+'-'+v.split('/')[-1])
 b.close()

