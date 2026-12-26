from pathlib import Path
import subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright
root=Path(__file__).parent
p=subprocess.Popen([sys.executable,'app.py','--no-browser','--port','8059'],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for i in range(50):
        try: urllib.request.urlopen('http://127.0.0.1:8059',timeout=1);break
        except Exception: time.sleep(.2)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':1000});errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:8059');page.wait_for_selector('#priceMetrics .value',timeout=20000)
        page.screenshot(path='/tmp/derivex-preview.png',full_page=True)
        print('Pricing',page.locator('#priceMetrics .value').first.inner_text())
        page.locator('#put').click();page.wait_for_function("document.querySelector('#priceMetrics .value').textContent.includes('7.57')")
        page.locator('#call').click();page.wait_for_function("document.querySelector('#priceMetrics .value').textContent.includes('11.91')")
        for view,selector in [('Option chain','#chainTable tbody tr'),('Numerical lab','#numMetrics .value'),('Volatility atlas','#heat div'),('Strategy builder','#stratMetrics .value'),('Portfolio stress','#stressMetrics .value'),('Delta hedge','#hedgeMetrics .value'),('Model validation','#valt tbody tr')]:
            page.locator('nav button').filter(has_text=view).click();page.wait_for_selector(selector,timeout=25000); print(view,'OK')
        page.locator('nav button').filter(has_text='Pricing desk').click();page.wait_for_selector('#priceMetrics .value');page.set_viewport_size({'width':390,'height':844});page.reload();page.wait_for_selector('#priceMetrics .value')
        print('Mobile overflow',page.evaluate('document.documentElement.scrollWidth-innerWidth'));print('JS errors',errors);assert not errors
        browser.close()
finally:p.terminate();p.wait()
