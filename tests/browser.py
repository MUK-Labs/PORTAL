"""Browser tests under /PORTAL/, real project endpoints and simulated microphone input.
The registry determines project count/order; new entries receive generic live checks.
"""
import base64
import functools
import gzip
import http.server
import json
import os
from pathlib import Path
import tempfile
import threading
import shutil
from urllib.request import urlopen
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parent.parent
OUTPUT=ROOT/'test-results'
OUTPUT.mkdir(exist_ok=True)
REGISTRY=json.loads((ROOT/'_site/data/projects.json').read_text())
ENTRIES=[e for e in REGISTRY['projects'] if e.get('enabled') is not False]
IDS=[e['id'] for e in ENTRIES]
COUNT=len(IDS)
NAMES={'lightkeys':'LightKeys','pianorules':'PianoRules','tesserakt':'Tesserakt 2.0','klavier':'Expressive Performance Lab','stargaze':'Stargaze','tutor':'Tutor','virtualface':'VirtualFace','salta':'SALTA'}

def fixture(entry,url):
    name=NAMES.get(entry['id'],entry['id'])
    return {'version':1,'title':name,'description':'Test fixture only.',
        'category':'learning' if entry['id'] in ('tutor','klavier') else 'performance',
        'tags':{'klavier':['Performance'],'virtualface':['Learning']}.get(entry['id'],[]),
        'project':'../','preview':url+'templates/portal/preview.svg',
        'embed':url+'templates/portal/','people':['Fixture author']}

def fixture_names(category=None):
    result=[]
    for entry in ENTRIES:
        f=fixture(entry,'https://example.org/')
        if not category or category in entry.get('uses',[]) or f['category']==category or category in [t.lower() for t in f['tags']]:result.append(f['title'])
    return result

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass

def fixture_routes(page,url):
    for entry in ENTRIES:
        # Playwright may pass a Request as the second positional argument.
        def respond(route, _request=None, *, entry=entry):
            route.fulfill(content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps(fixture(entry,url)))
        page.route(entry['manifest'],respond)

# Fail explicitly on missing publication, rather than presenting a fixture as live.
public={}
manifest_report=[]
for entry in ENTRIES:
    try:
        if entry['manifest'].startswith('../local-preview/') and not os.getenv('CI'):
            public[entry['id']]=json.loads((ROOT/'_site/data'/entry['manifest']).read_text())
            manifest_report.append({'id':entry['id'],'local':True})
            continue
        with urlopen(entry['manifest'],timeout=20) as response:
            raw=response.read(65537)
            if len(raw)>65536:raise ValueError('Manifest exceeds 64 KiB')
            public[entry['id']]=json.loads(raw)
            manifest_report.append({'id':entry['id'],'url':entry['manifest'],'status':response.status,
                'cors':response.headers.get('Access-Control-Allow-Origin'),'title':public[entry['id']].get('title')})
    except Exception as error:
        manifest_report.append({'id':entry['id'],'url':entry['manifest'],'error':str(error)})
(OUTPUT/'project-endpoints.json').write_text(json.dumps(manifest_report,indent=2)+'\n')
print('PUBLIC PROJECT ENDPOINTS:',json.dumps(manifest_report),flush=True)
assert all('error' not in r for r in manifest_report),'Publish each project portal/ folder before deploying the registry; see project-endpoints.json'

with tempfile.TemporaryDirectory() as temp:
    shutil.copytree(ROOT/'_site',Path(temp)/'PORTAL')
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=temp))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/PORTAL/'
    for entry in ENTRIES:
        entry['manifest']=urljoin(url+'data/projects.json',entry['manifest'])
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,executable_path=os.getenv('CHROME_BIN'),args=['--no-sandbox','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream'])
        errors=[]
        def watch(page):
            def error(e):
                errors.append(str(e));print('BROWSER ERROR:',e,flush=True)
            page.on('pageerror',error)
            page.on('console',lambda m:print('CONSOLE ERROR:',m.text,flush=True) if m.type=='error' else None)
        context=browser.new_context(viewport={'width':1440,'height':1000},timezone_id='America/New_York')
        page=context.new_page();watch(page);fixture_routes(page,url)
        page.add_init_script("window.__micRequests=0;const original=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);navigator.mediaDevices.getUserMedia=async(options)=>{window.__micRequests++;window.__micStream=await original(options);return window.__micStream;};")
        page.goto(url)
        expect(page.locator('.project-card')).to_have_count(COUNT)
        expect(page.locator('#project-count')).to_have_text(f'{COUNT:02d} results')
        expect(page.locator('.project-card h3')).to_have_text(fixture_names())
        assert page.locator('iframe').count()==0
        assert page.evaluate('window.__micRequests')==0
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.locator('#field').evaluate('(el)=>el.getBoundingClientRect().width >= innerWidth*.98')
        page.locator('#field-pulse').click();page.locator('#field-remix').click()
        page.locator('#microphone-toggle').click()
        expect(page.locator('#signal-field')).to_have_attribute('data-microphone','live')
        page.locator('#microphone-toggle').click()
        expect(page.locator('#signal-field')).to_have_attribute('data-microphone','off')
        assert page.evaluate('window.__micStream.getTracks().every(t=>t.readyState==="ended")')
        page.locator('#microphone-toggle').click()
        expect(page.locator('#signal-field')).to_have_attribute('data-microphone','live')
        page.get_by_role('button',name='Pause generative graphics').click()
        expect(page.locator('#signal-field')).to_have_attribute('data-microphone','off')
        assert page.evaluate('window.__micStream.getTracks().every(t=>t.readyState==="ended")')
        page.get_by_role('button',name='Enable generative graphics').click();page.locator('#microphone-toggle').click()
        expect(page.locator('#signal-field')).to_have_attribute('data-microphone','live')
        page.locator('#lab').scroll_into_view_if_needed()
        expect(page.locator('#signal-field')).to_have_attribute('data-microphone','off')
        assert page.evaluate('window.__micStream.getTracks().every(t=>t.readyState==="ended")')
        expect(page.locator('#projects')).to_be_visible()
        expect(page.locator('#research')).to_be_hidden()
        page.locator('.switcher a[href="#research"]').click()
        expect(page.locator('#research')).to_be_visible()
        expect(page.locator('#projects')).to_be_hidden()
        page.locator('.switcher a[href="#projects"]').click()
        expect(page.locator('.area>.share-row button')).to_have_count(5)
        expect(page.locator('#focus-technology > #performer-interface')).to_have_count(1)
        expect(page.locator('.research .share-link')).to_have_count(page.locator('.research').count())
        for anchor in ('focus-attention','focus-pedagogy','focus-technology','focus-transmedia','focus-documentation','attention','evolving-attention-fields','performer-interface','formal-functions'):
            page.goto(url+'#'+anchor)
            expect(page.locator('#'+anchor+' > '+('summary' if anchor.startswith('focus-') else 'div h2')).first).to_be_in_viewport()
            expect(page.locator('#'+anchor)).to_be_visible()
        page.goto(url)
        page.reload()
        page.locator('.switcher a[href="#projects"]').click()
        for category in ['Performance','Learning']:
            page.get_by_role('button',name=category,exact=True).click()
            expected=fixture_names(category.lower())
            expect(page.locator('.project-card')).to_have_count(len(expected))
            expect(page.locator('.project-card h3')).to_have_text(expected)
        if COUNT>=2:
            page.get_by_role('button',name='All uses').click()
            first,second=[page.locator(f'#tool-{name}') for name in IDS[:2]]
            first.locator('.project-visual img').click()
            expect(first.locator('.preview-toggle')).to_have_attribute('aria-expanded','true')
            first.frame_locator('iframe').get_by_role('button',name='New pattern').click()
            expect(first.locator('iframe')).to_have_count(1)
            fullscreen=page.locator('.switcher .fullscreen-toggle')
            header_screen=page.locator('.site-header .fullscreen-toggle')
            expect(fullscreen).to_have_accessible_name('Enter fullscreen')
            original_frame=first.locator('iframe').get_attribute('src')
            fullscreen.click()
            expect(header_screen).to_have_accessible_name('Exit fullscreen')
            assert page.evaluate('document.fullscreenElement===document.documentElement')
            expect(first.locator('iframe')).to_have_attribute('src',original_frame)
            second.locator('.project-visual img').click()
            expect(page.locator('#projects-grid iframe')).to_have_count(1)
            expect(second.locator('iframe')).to_be_visible()
            expect(first.locator('.project-visual img')).to_be_visible()
            expect(first.locator('.preview-toggle')).to_have_attribute('aria-expanded','false')
            expect(first.locator('.project-content > .project-summary')).to_be_visible()
            expect(fullscreen).to_have_accessible_name('Exit fullscreen')
            page.keyboard.press('Escape')
            expect(fullscreen).to_have_accessible_name('Enter fullscreen')
            expect(second.locator('iframe')).to_have_count(1)
            header_screen.click()
            expect(fullscreen).to_have_accessible_name('Exit fullscreen')
            fullscreen.click()
            expect(header_screen).to_have_accessible_name('Enter fullscreen')
            assert page.evaluate('document.fullscreenElement===null')
            expect(second.locator('iframe')).to_have_count(1)
            first.locator('button.project-visual').press('Enter')
            expect(first).to_be_focused()
            expect(second.locator('.project-visual img')).to_be_visible()
            first.locator('summary').click()
            expect(first.locator('details')).to_have_attribute('open','')
            expect(page.locator('#projects-grid iframe')).to_have_count(0)
            first.locator('summary').click()
            first.locator('.preview-toggle').click()
            page.goto(url+'#tool-'+IDS[1])
            expect(second.locator('iframe')).to_be_visible()
            expect(first.locator('.project-visual img')).to_be_visible()
            page.locator('#project-count').click()
            expect(page.locator('#projects-grid iframe')).to_have_count(0)
            expect(second.locator('.preview-toggle')).to_have_attribute('aria-expanded','false')
        if 'pianorules' in IDS:
            piano=page.locator('#tool-pianorules')
            watch_demo=piano.get_by_role('button',name='Watch demo')
            expect(page.locator('.watch-demo')).to_have_count(1)
            expect(page.locator('#video-demo iframe')).to_have_count(0)
            # Exercise the modal without requiring CI to contact YouTube.
            page.route('https://www.youtube-nocookie.com/embed/**',lambda r:r.fulfill(content_type='text/html',body='<p>Video</p>'))
            watch_demo.click()
            dialog=page.get_by_role('dialog',name='PianoRules demo')
            expect(dialog).to_be_visible()
            video=next(e['youtubeDemo'] for e in ENTRIES if e['id']=='pianorules')
            expect(dialog.locator('iframe')).to_have_attribute('src','https://www.youtube-nocookie.com/embed/'+video)
            page.keyboard.press('Escape')
            expect(page.locator('#video-demo iframe')).to_have_count(0)
            expect(watch_demo).to_be_focused()
            watch_demo.click()
            dialog.get_by_role('button',name='Close demo').click()
            expect(page.locator('#video-demo iframe')).to_have_count(0)
            piano.locator('summary').click()
            page.evaluate("navigator.clipboard.writeText=async link=>window.copied=link")
            piano.locator('.tool-links .share-link').click()
            expect(piano.locator('.share-status')).to_have_text('Copied')
            assert page.evaluate('window.copied')==url+'#tool-pianorules'
            piano.locator('summary').click()
        expect(page.locator('[aria-label="Filter by type"]')).to_have_count(0)
        page.locator('[data-filter="dance"]').click()
        def open_details(name):
            page.locator('.switcher a[href="#projects"]').click()
            details=page.locator(f'#tool-{name} details')
            if not details.evaluate('(el)=>el.open'):details.locator('summary').click()
        if 'klavier' in IDS:
            page.locator('.switcher a[href="#research"]').click()
            page.locator('.area:has(#expression) summary').click()
            page.locator('#research a[href="#tool-klavier"]').click()
            expect(page.locator('#tool-klavier')).to_be_focused()
            expect(page.locator('#tool-klavier a[href="#expression"]')).to_contain_text('Expressive performance & pedagogy')
            expect(page.locator('#tool-klavier a',has_text='Klaus Sticken')).to_have_attribute('href',page.locator('#sticken').get_attribute('href'))
        if 'stargaze' in IDS:
            open_details('stargaze')
            page.locator('#tool-stargaze a[href="#attention"]').click()
            expect(page.locator('#attention h2')).to_be_in_viewport()
            page.locator('#attention a[href="#tool-stargaze"]').click()
            expect(page.locator('#tool-stargaze')).to_be_focused()
            expect(page.locator('#tool-stargaze .research-credit')).to_contain_text('Scientific advisor · Franz Kerschbaum')
        if 'tutor' in IDS:
            open_details('tutor')
            page.locator('#tool-tutor a[href="#monitored-practice"]').click()
            expect(page.locator('#monitored-practice h2')).to_be_in_viewport()
            expect(page.locator('#monitored-practice a',has_text='Pianist to Pianist')).to_have_count(1)
            page.locator('#monitored-practice a[href="#tool-tutor"]').click()
            expect(page.locator('#tool-tutor')).to_be_focused()
        for tool in ('pianorules','tesserakt'):
            if tool not in IDS:continue
            open_details(tool)
            page.locator(f'#tool-{tool} a[href="#delegating-attention"]').click()
            expect(page.locator('#delegating-attention h2')).to_be_in_viewport()
            page.locator(f'#delegating-attention a[href="#tool-{tool}"]').click()
            expect(page.locator(f'#tool-{tool}')).to_be_focused()
            page.locator(f'#tool-{tool} a[href="#digital-preparation"]').click()
            expect(page.locator('#digital-preparation h2')).to_be_in_viewport()
            page.locator(f'#digital-preparation a[href="#tool-{tool}"]').click()
            expect(page.locator(f'#tool-{tool}')).to_be_focused()
        if 'tesserakt' in IDS:
            open_details('tesserakt')
            page.locator('#tool-tesserakt a[href="#tesserakt-history"]').click()
            expect(page.locator('#tesserakt-history h3')).to_be_in_viewport()
            expect(page.locator('#tesserakt-history a[href*="zenodo"]')).to_have_count(3)
        if 'virtualface' in IDS:
            open_details('virtualface')
            expect(page.locator('#tool-virtualface .research-credit')).to_have_count(2)
            page.locator('#tool-virtualface a[href="#interface-design"]').click()
            expect(page.locator('#interface-design h2')).to_be_in_viewport()
            expect(page.locator('#attention')).to_be_visible()
            page.locator('#interface-design a[href="#tool-virtualface"]').click()
            expect(page.locator('#tool-virtualface')).to_be_focused()
            page.locator('#tool-virtualface a[href="#performer-interface"]').click()
            expect(page.locator('#performer-interface h2')).to_be_in_viewport()
            expect(page.locator('#performer-interface a[href*="doi.org"]')).to_have_attribute('href','https://doi.org/10.1017/S1355771809000272')
            page.locator('#performer-interface a[href="#tool-virtualface"]').click()
            expect(page.locator('#tool-virtualface')).to_be_focused()
        if 'salta' in IDS:
            page.locator('.switcher a[href="#projects"]').click()
            page.locator('[data-filter="dance"]').click()
            expect(page.locator('#tool-salta a',has_text='Open SALTA')).to_have_attribute('href','https://salta.mdw.ac.at/')
            open_details('salta')
            page.locator('#tool-salta a[href="#formal-functions"]').click()
            expect(page.locator('#formal-functions h2')).to_be_in_viewport()
            page.locator('#formal-functions a[href="#tool-salta"]').click()
            page.locator('#tool-salta a[href="#documentation"]').click()
            expect(page.locator('#documentation h2')).to_be_in_viewport()
        page.goto(url)
        expect(page.locator('.project-card')).to_have_count(COUNT)
        if 'lightkeys' in IDS:
            open_details('lightkeys')
            page.locator('#tool-lightkeys a[href="#driving-attention"]').click()
            expect(page.locator('#focus-attention #driving-attention h2')).to_be_in_viewport()
            page.locator('#driving-attention a[href="#tool-lightkeys"]').click()
            expect(page.locator('#tool-lightkeys')).to_be_focused()
            page.locator('#tool-lightkeys a[href="#midi-to-light"]').click()
            expect(page.locator('#midi-to-light h2')).to_be_in_viewport()
            expect(page.locator('#transpositions')).to_be_visible()
            page.locator('#midi-to-light a[href="#tool-lightkeys"]').click()
            expect(page.locator('#tool-lightkeys')).to_be_focused()
        if 'sound2midi' in IDS:
            open_details('sound2midi')
            page.locator('#tool-sound2midi a[href="#transpositions"]').click()
            expect(page.locator('#transpositions h2')).to_be_in_viewport()
            page.locator('#transpositions a[href="#tool-sound2midi"]').click()
            expect(page.locator('#tool-sound2midi')).to_be_focused()
        page.get_by_role('button',name='All uses').click()
        expect(page.locator('nav a',has_text='Events')).to_have_attribute('href','https://muk.ac.at/en/event-schedule.html')
        expect(page.locator('.hero-actions .text-link')).to_have_attribute('href','#projects')
        page.get_by_role('button',name='Pause generative graphics').click()
        page.reload();expect(page.locator('#motion-toggle')).to_have_attribute('aria-pressed','false')
        expect(page.locator('#microphone-toggle')).to_be_disabled()
        page.set_viewport_size({'width':375,'height':812});page.wait_for_timeout(150)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(OUTPUT/'mobile-fixture.png'),full_page=True)
        page.goto(url+'privacy.html');expect(page.locator('h1')).to_have_text('Privacy & credits.')
        context.close()
        context=browser.new_context(viewport={'width':390,'height':844},reduced_motion='reduce',has_touch=True)
        page=context.new_page();fixture_routes(page,url)
        page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('storage disabled')}})")
        page.goto(url);expect(page.locator('.project-card')).to_have_count(COUNT)
        expect(page.locator('#motion-toggle')).to_have_attribute('aria-pressed','false')
        expect(page.locator('#microphone-toggle')).to_be_disabled()
        if COUNT>=2:
            page.locator('.project-visual img').first.tap()
            second=page.locator(f'#tool-{IDS[1]}')
            second.locator('.project-visual img').tap()
            expect(page.locator('#projects-grid iframe')).to_have_count(1)
            expect(second.locator('iframe')).to_be_visible()
            second.locator('h3').tap()
            expect(page.locator('#projects-grid iframe')).to_have_count(0)
            expect(second.locator('.project-visual img')).to_be_visible()
        context.close()
        context=browser.new_context();page=context.new_page();fixture_routes(page,url)
        page.add_init_script("navigator.mediaDevices.getUserMedia=async()=>{throw new DOMException('Denied','NotAllowedError')}")
        page.goto(url);page.locator('#microphone-toggle').click()
        expect(page.locator('#signal-field')).to_have_attribute('data-microphone','error')
        expect(page.locator('#field-status')).to_contain_text('permission declined');context.close()
        context=browser.new_context();page=context.new_page();watch(page)
        registry={'projects':[{'id':'fixture','manifest':'https://project.example/portal/metadata.json'}]}
        manifest={'version':1,'title':'<img onerror=alert(1)>','project':url,'embed':url+'templates/portal/','repository':'javascript:alert(1)'}
        page.route('**/data/projects.json',lambda route:route.fulfill(content_type='application/json',body=json.dumps(registry)))
        page.route('https://project.example/portal/metadata.json',lambda route:route.fulfill(content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps(manifest)))
        page.goto(url);expect(page.locator('.project-card h3')).to_have_text('<img onerror=alert(1)>')
        assert page.locator('.project-card h3 img').count()==0
        assert page.locator('.repo-link').count()==0
        page.locator('.switcher a[href="#projects"]').click()
        page.get_by_role('button',name='Interactive',exact=True).click()
        expect(page.locator('iframe')).to_have_attribute('sandbox','allow-scripts')
        page.frame_locator('iframe').get_by_role('button',name='New pattern').click()
        page.get_by_role('button',name='Interactive',exact=True).click();expect(page.locator('iframe')).to_have_count(0);context.close()
        # No mocked manifests, thumbnails or HTML in this integration check.
        context=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='no-preference')
        page=context.new_page();watch(page)
        page.add_init_script("if(/\\/((PianoRules|Klavier|Stargaze|Tutor|sound2midi|LightKeys|VirtualFace|saltaR)\\/portal|local-preview\\/(pianorules|klavier|stargaze|tutor|lightkeys|virtualface|salta))\\//.test(location.pathname)){window.__previewHardwareRequests=0;navigator.requestMIDIAccess=()=>{window.__previewHardwareRequests++;throw Error('MIDI forbidden in preview')};if(navigator.mediaDevices)navigator.mediaDevices.getUserMedia=()=>{window.__previewHardwareRequests++;throw Error('Media forbidden in preview')}}")
        page.goto(url)
        page.locator('.switcher a[href="#projects"]').click()
        expect(page.locator('.project-card[data-source="manifest"]')).to_have_count(COUNT,timeout=15000)
        expect(page.locator('#project-count')).to_have_text(f'{COUNT:02d} results')
        expect(page.locator('#project-notice')).to_be_hidden()
        assert page.locator('.project-card').evaluate_all('(cards)=>cards.map(c=>c.dataset.project)')==IDS
        for position,entry in enumerate(ENTRIES,1):
            name=entry['id'];metadata=public[name]
            card=page.locator(f'[data-project="{name}"]')
            card.scroll_into_view_if_needed()
            expect(card.locator('h3')).to_have_text(metadata['title'])
            expect(card.locator('.project-number')).to_have_text(f'{position:02d} / EXPLORE')
            if metadata.get('preview'):
                expect(card.locator('img')).to_have_count(1)
                assert card.locator('img').get_attribute('src')==urljoin(entry['manifest'],metadata['preview'])
                expect(card.locator('img')).to_have_js_property('complete',True,timeout=10000)
                assert card.locator('img').evaluate('el=>el.naturalWidth>0')
            if not (metadata.get('embed') or metadata.get('portal')):continue
            expect(card.get_by_role('button',name='Interactive',exact=True)).to_have_attribute('aria-expanded','false')
            expect(card.locator('.interactive-hint')).to_be_hidden()
            if not entry.get('platform') and metadata.get('project'):
                expect(card.locator('.project-actions a.text-link')).to_have_text('Open resource ↗')
                repository=metadata.get('repository')
                if repository and repository!=metadata['project']:
                    source=card.locator('.tool-details a.repo-link').first
                    expect(source).to_have_attribute('href',urljoin(entry['manifest'],repository))
                    if repository.startswith('https://github.com/') and repository.strip('/').count('/')==4:
                        expect(source).to_have_text('Repository ↗')
            page.goto(url+'#tool-'+name)
            expect(card).to_be_focused()
            expect(card.locator('.tool-details .tool-links .share-link')).to_have_text('Copy tool link')
            expect(card.locator('.project-actions .share-link')).to_have_count(0)
            expect(card.locator('.preview-toggle')).to_have_attribute('aria-expanded','true')
            frame=card.frame_locator('iframe')
            def pause_and_reopen():
                # The global motion switch is outside the illustration and closes it.
                page.get_by_role('button',name='Pause generative graphics',exact=True).click()
                expect(card.locator('iframe')).to_have_count(0)
                card.locator('.project-visual img').click()
                expect(card.locator('.embed-region')).to_have_attribute('aria-busy','false',timeout=15000)
                card.locator('iframe').scroll_into_view_if_needed()
                assert 'motion=off' in card.locator('iframe').get_attribute('src')
            try:
                expect(card.locator('.embed-region [role=status]')).to_be_hidden(timeout=15000)
                expect(card.locator('.embed-region')).to_have_attribute('aria-busy','false')
                expect(card.locator('.project-visual, .project-number, .project-format')).to_have_count(0)
                expect(card.locator('.embed-region:first-child iframe')).to_be_visible()
                if entry.get('interactiveHint'):
                    expect(card.locator('.project-content > .project-summary')).to_be_hidden()
                    expect(card.locator('.interactive-hint')).to_be_visible()
                    expect(card.locator('.interactive-hint')).to_have_text(entry['interactiveHint'])
                expect(card.locator('iframe')).to_have_attribute('sandbox','allow-scripts')
                card.locator('iframe').scroll_into_view_if_needed()
                expect(card.locator('iframe')).to_be_in_viewport()
                page.wait_for_timeout(250)
                if name=='pianorules':
                    expect(card.locator('.project-actions a.text-link')).to_have_attribute('href',urljoin(entry['manifest'],metadata['project']))
                    assert frame.locator('body').evaluate('()=>window.__previewHardwareRequests')==0
                    expect(frame.locator('#answer .note')).to_have_count(7)
                    frame.get_by_role('button',name='Play C4',exact=True).click()
                    page.keyboard.press('d',delay=80)
                    expect(frame.locator('#input .note')).to_have_count(2)
                    expect(frame.locator('#answer .note')).to_have_count(0)
                    expect(frame.locator('#roll')).to_have_attribute('aria-label','Performer plays C4 E4. Disklavier answers E5 C5')
                    frame.locator('#interval').select_option('7')
                    expect(frame.locator('#roll')).to_have_attribute('aria-label','Performer plays C4 E4. Disklavier answers B4 G4')
                    frame.locator('#order').select_option('forward')
                    expect(frame.locator('#roll')).to_have_attribute('aria-label','Performer plays C4 E4. Disklavier answers G4 B4')
                    frame.locator('#example').press('Enter')
                    expect(frame.locator('#input .note')).to_have_count(7)
                    page.set_viewport_size({'width':390,'height':844})
                    expect(frame.locator('main')).to_be_visible()
                    page.wait_for_timeout(150)
                    assert frame.locator('body').evaluate('()=>document.documentElement.scrollWidth<=innerWidth && document.body.scrollHeight<=innerHeight')
                    page.set_viewport_size({'width':1440,'height':1000})
                elif name=='lightkeys':
                    behaviour=frame.locator('#behaviour')
                    expect(behaviour).to_have_value('wander')
                    expect(frame.locator('#play')).to_have_text('Pause')
                    stage=frame.locator('.stage')
                    lit=stage.locator('.lit')
                    expect(stage.locator('.lamp')).to_have_count(8)
                    assert 0 < lit.count() < 8
                    brightness=lit.first.get_attribute('style')
                    expect(lit.first).not_to_have_attribute('style',brightness)
                    frame.locator('#play').click()
                    expect(frame.locator('#play')).to_have_text('Play')
                    frame.get_by_role('button',name='Am',exact=True).click()
                    expect(frame.locator('p[role=status]')).to_contain_text('green')
                    expect(frame.locator('#notes')).to_contain_text('57 60 64')
                    frame.locator('#palette').select_option(index=1)
                    expect(frame.locator('p[role=status]')).to_contain_text('pink')
                    behaviour.select_option('steady')
                    expect(lit).to_have_count(8)
                    frame.locator('input').press('Home')
                    expect(frame.locator('#level')).to_have_text('DMX 0/255')
                    expect(lit).to_have_count(0)
                    frame.locator('input').press('End')
                    expect(frame.locator('#level')).to_have_text('DMX 255/255')
                    expect(lit).to_have_count(8)
                    pause_and_reopen()
                    expect(behaviour).to_have_value('wander')
                    expect(frame.locator('#play')).to_have_text('Next beat')
                    expect(frame.locator('#notes')).to_contain_text('60 64 67')
                    expect(lit).to_have_text(['1','2','8'])
                    behaviour.select_option('chase')
                    expect(lit).to_have_text(['1','5'])
                    frame.locator('#play').press('Enter')
                    expect(lit).to_have_text(['2'])
                    expect(frame.locator('#notes')).to_have_text('G4 (67)')
                    assert frame.locator('body').evaluate('()=>window.__previewHardwareRequests')==0
                    page.set_viewport_size({'width':390,'height':844})
                    card.locator('iframe').scroll_into_view_if_needed()
                    page.wait_for_timeout(150)
                    assert frame.locator('body').evaluate('()=>document.documentElement.scrollWidth<=innerWidth && document.body.scrollHeight<=innerHeight')
                    page.set_viewport_size({'width':1440,'height':1000})
                elif name=='tutor':
                    expect(frame.locator('header')).to_contain_text('Simulated practice')
                    expect(frame.locator('#play')).to_have_text('Pause')
                    cube=frame.locator('#cube')
                    sliders=frame.locator('input[type=range]')
                    expect(sliders).to_have_count(3)
                    before=cube.evaluate('el=>el.toDataURL()')
                    initial=sliders.evaluate_all('els=>els.map(el=>el.value)')
                    page.wait_for_timeout(940)
                    assert before!=cube.evaluate('el=>el.toDataURL()')
                    assert initial!=sliders.evaluate_all('els=>els.map(el=>el.value)')
                    frame.locator('#play').click()
                    expect(frame.locator('#play')).to_have_text('Play')
                    sessions=frame.locator('#session-buttons button')
                    expect(sessions).to_have_count(6)
                    sessions.first.click()
                    expect(frame.locator('.stat b')).to_have_text(['53%','60%','72%'])
                    frame.locator('#notes button').nth(4).click()
                    expect(frame.locator('#position')).to_have_text('G4 · 5/16')
                    expect(frame.locator('#keyboard .down')).to_have_attribute('data-midi','67')
                    sessions.last.click()
                    expect(frame.locator('#position')).to_have_text('G4 · 5/16')
                    expect(frame.locator('.stat b')).to_have_text(['92%','85%','96%'])
                    frame.locator('#dynamics').fill('16');expect(frame.locator('#dynamics-value')).to_have_text('+16')
                    frame.locator('#reset').click();expect(frame.locator('output')).to_have_text(['0','0 ms','0%'])
                    expect(frame.locator('.stat b')).to_have_text(['92%','85%','96%'])
                    frame.locator('#play').click()
                    expect(frame.locator('#play')).to_have_text('Pause')
                    pause_and_reopen()
                    expect(frame.locator('#play')).to_have_text('Next note')
                    before=cube.evaluate('el=>el.toDataURL()')
                    page.wait_for_timeout(250)
                    assert before==cube.evaluate('el=>el.toDataURL()')
                    frame.locator('#play').click()
                    assert before!=cube.evaluate('el=>el.toDataURL()')
                    assert frame.locator('body').evaluate('()=>window.__previewHardwareRequests')==0
                    page.set_viewport_size({'width':390,'height':844});card.scroll_into_view_if_needed();page.wait_for_timeout(150)
                    assert frame.locator('body').evaluate('()=>document.documentElement.scrollWidth<=innerWidth && document.body.scrollHeight<=innerHeight')
                    page.set_viewport_size({'width':1440,'height':1000})
                elif name=='tesserakt':
                    for index,label in enumerate(['Operators','Bridges','Morphisms','Agents']):
                        control=frame.locator(f'[data-layer="{index}"]')
                        control.click();expect(control).to_have_attribute('aria-pressed','true')
                        expect(frame.locator('[data-layer-title]')).to_contain_text(label)
                    pause_and_reopen()
                    page.wait_for_timeout(150)
                    canvas=frame.locator('canvas')
                    paused=canvas.evaluate('el=>el.toDataURL()')
                    page.wait_for_timeout(150)
                    assert paused==canvas.evaluate('el=>el.toDataURL()'), 'Tesserakt did not pause'
                    frame.locator('[data-layer="2"]').press('Enter')
                    assert paused!=canvas.evaluate('el=>el.toDataURL()'), 'Layer selection should work when paused'
                    assert card.locator('.project-actions a.text-link').get_attribute('href')==urljoin(entry['manifest'],'../site/')
                elif name=='klavier':
                    assert card.locator('.project-actions a.text-link').get_attribute('href')==urljoin(entry['manifest'],metadata['project'])
                    assert frame.locator('body').evaluate('()=>window.__previewHardwareRequests')==0
                    expect(frame.locator('#notes button')).to_have_count(10)
                    frame.get_by_role('button',name='Note 5, G4',exact=True).press('ArrowRight')
                    expect(frame.locator('#position')).to_have_text('Note 6 · C5')
                    expect(frame.locator('.reading .first')).to_have_text(['92','+24 ms','278 ms'])
                    expect(frame.locator('.reading .other')).to_have_text(['109','+10 ms','302 ms'])
                    parameter=frame.get_by_role('combobox',name='Parameter to vary')
                    gain=frame.get_by_role('slider')
                    expect(parameter).to_have_value('timing')
                    gain.fill('0')
                    expect(frame.locator('.reading .other')).to_have_text(['109','0 ms','302 ms'])
                    for measure in ['velocity','duration','timing']:
                        parameter.select_option(measure)
                        if measure=='timing':expect(gain).to_have_value('0')
                        gain.fill('1')
                    expect(frame.locator('.reading .other')).to_have_text(['92','+24 ms','278 ms'])
                    gain.press('End')
                    expect(frame.locator('.reading .other')).to_have_text(['92','+48 ms','278 ms'])
                    assert frame.locator('body').evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
                    assert frame.locator('body').evaluate('()=>document.body.scrollHeight<=innerHeight')
                elif name=='stargaze':
                    assert card.locator('.project-actions a.text-link').get_attribute('href')==urljoin(entry['manifest'],metadata['project'])
                    assert frame.locator('body').evaluate('()=>window.__previewHardwareRequests')==0
                    expect(frame.locator('header')).to_contain_text('Silent')
                    star=frame.get_by_role('button',name='Merope · 23 Tau')
                    star.hover()
                    expect(frame.locator('#name')).to_have_text('Merope')
                    expect(frame.locator('#size')).to_have_text('0.38 mas')
                    expect(frame.locator('#mode')).to_have_text('F♯ Lydian')
                    expect(frame.locator('#chance')).to_contain_text('% chance')
                    expect(frame.locator('#cursor')).to_be_visible()
                    expect(frame.locator('#piano .down').first).to_be_visible()
                    assert frame.locator('#events .note').count()>=5
                    assert frame.locator('#piano .used').count()>=2
                    assert frame.locator('#relation').get_attribute('d')
                    kind=frame.locator('#kind').inner_text()
                    star.press('Enter')
                    expect(frame.locator('#kind')).not_to_have_text(kind)
                    expect(frame.locator('#name')).to_have_text('Merope')
                    expect(frame.locator('#cursor')).to_be_hidden(timeout=5500)
                    expect(frame.locator('#piano .down')).to_have_count(0)
                    # Pausing keeps the static score and manual variations available.
                    pause_and_reopen()
                    field=frame.get_by_role('combobox',name='Star map')
                    field.select_option('Orion')
                    rigel=frame.get_by_role('button',name='Rigel · β Ori')
                    rigel.hover()
                    expect(frame.locator('#name')).to_have_text('Rigel')
                    expect(frame.locator('#size')).to_have_text('2.72 mas')
                    expect(frame.locator('#cursor')).to_be_hidden()
                    assert not frame.locator('#trace').get_attribute('points')
                    rigel.press('ArrowRight')
                    expect(frame.locator('#name')).not_to_have_text('Rigel')
                    response=frame.locator('#roll').get_attribute('aria-label')
                    assert frame.locator('body').evaluate('()=>window.__previewHardwareRequests')==0
                    page.set_viewport_size({'width':390,'height':844});card.scroll_into_view_if_needed();page.wait_for_timeout(150)
                    expect(field).to_have_value('Orion')
                    expect(frame.locator('#roll')).to_have_attribute('aria-label',response)
                    field.select_option('Andromeda')
                    frame.get_by_role('button',name='ν And').press('Enter')
                    expect(frame.locator('#mode')).to_have_text('E♭ Ionian')
                    assert frame.locator('#events .note').count()>=5
                    assert frame.locator('body').evaluate('()=>document.documentElement.scrollWidth<=innerWidth && document.body.scrollHeight<=innerHeight')
                    page.screenshot(path=str(OUTPUT/'stargaze-mobile-preview.png'),full_page=True)
                    page.set_viewport_size({'width':1440,'height':1000})
                elif name in ('sound2midi','virtualface','salta'):
                    card.locator('iframe').scroll_into_view_if_needed()
                    expect(frame.locator('main')).to_be_in_viewport(ratio=.99)
                    resource=entry.get('platform',{}).get('url',urljoin(entry['manifest'],metadata.get('project','../')))
                    expect(card.locator('.project-actions a.text-link')).to_have_attribute('href',resource)
                    expect(card.locator('.tool-details .repo-link',has_text='Documentation')).to_have_attribute('href',urljoin(entry['manifest'],metadata['documentation']))
                    if name=='sound2midi':
                        slider=frame.get_by_role('slider')
                        slider.press('Home')
                        quiet=frame.locator('#notes rect:visible').count()
                        slider.press('End')
                        expect(frame.locator('#value')).to_have_text('100%')
                        assert 0 < quiet < frame.locator('#notes rect:visible').count()
                        cursor=frame.locator('#cursor')
                        expect(cursor).to_have_css('animation-play-state','running')
                        frame.get_by_role('button',name='Pause',exact=True).press('Enter')
                        expect(frame.locator('body')).to_have_attribute('data-running','false')
                        expect(cursor).to_have_css('animation-play-state','paused')
                        frame.get_by_role('button',name='Resume',exact=True).press('Enter')
                        expect(frame.locator('body')).to_have_attribute('data-running','true')
                        expect(cursor).to_have_css('animation-play-state','running')
                    elif name=='virtualface':
                        layout=frame.locator('#layout')
                        expect(frame.locator('.pad')).to_have_count(8)
                        expect(frame.locator('#play')).to_have_text('Pause')
                        frame.locator('#play').click()
                        link=card.locator('.play-layout')
                        expect(link).to_be_visible()
                        expect(link).to_have_attribute('target','_blank')
                        initial=link.get_attribute('href')
                        expect(frame.locator('#distance')).to_have_text('Path · 13.7 key widths')
                        layout.select_option('phrase')
                        expect(frame.locator('#distance')).to_have_text('Path · 6.1 key widths')
                        expect(link).not_to_have_attribute('href',initial)
                        key=frame.get_by_role('button',name='G4',exact=True)
                        key.press('ArrowLeft')
                        expect(layout).to_have_value('custom')
                        expect(frame.locator('#info')).to_contain_text('3/2')
                        moved=key.get_attribute('style')
                        layout.select_option('scale')
                        layout.select_option('custom')
                        expect(key).to_have_attribute('style',moved)
                        before=link.get_attribute('href')
                        frame.locator('#tuning').select_option('19')
                        expect(key).to_have_attribute('style',moved)
                        expect(link).not_to_have_attribute('href',before)
                        href=link.get_attribute('href')
                        assert href.startswith(resource+'#controller=')
                        encoded=href.split('#controller=')[1]
                        keys=json.loads(gzip.decompress(base64.urlsafe_b64decode(encoded+'===')))['keys']
                        assert len(keys)==8 and keys[4]['x']==126
                        assert abs(keys[4]['ratio']-2**(11/19))<1e-10
                        pause_and_reopen()
                        expect(frame.locator('#play')).to_have_text('Next')
                        expect(frame.locator('.now b')).to_have_text('C4')
                        frame.locator('#play').press('Enter')
                        expect(frame.locator('.now b')).to_have_text('G4')
                    elif name=='salta':
                        slider=frame.get_by_role('slider',name='Time in take')
                        slider.press('Home')
                        expect(frame.locator('#midi')).to_have_text('Rest')
                        expect(frame.locator('#audio')).to_have_text('0% level')
                        sensor_start=frame.locator('#sensor').inner_text()
                        slider.fill('1')
                        expect(frame.locator('#sensor')).not_to_have_text(sensor_start)
                        expect(frame.locator('#audio')).not_to_have_text('0% level')
                        expect(frame.locator('#video')).to_have_text('Leaning')
                        expect(frame.locator('#midi')).to_have_text('C4 E4 G4')
                        expect(frame.locator('#film .current')).to_have_count(1)
                        frame.get_by_role('button',name='Next segment').press('Enter')
                        expect(frame.locator('#time')).to_have_text('2.00 s')
                        expect(frame.locator('#midi')).to_have_text('F4')
                        expect(frame.locator('#video')).to_have_text('Reaching')
                        slider.press('End')
                        frame.get_by_role('button',name='First segment').click()
                        expect(frame.locator('#time')).to_have_text('0.20 s')
                        expect(frame.get_by_role('button',name='Next segment')).to_be_visible()
                    assert frame.locator('body').evaluate('()=>window.__previewHardwareRequests')==0
                    page.set_viewport_size({'width':390,'height':844})
                    card.locator('iframe').scroll_into_view_if_needed()
                    expect(frame.locator('main')).to_be_in_viewport(ratio=.99)
                    assert frame.locator('body').evaluate('()=>document.documentElement.scrollWidth<=innerWidth')
                    page.set_viewport_size({'width':1440,'height':1000})
                assert 180 <= card.locator('iframe').evaluate('(el)=>el.getBoundingClientRect().height') <= 520
            except Exception:
                print('PREVIEW DIAGNOSTICS:',name,errors,card.locator('.embed-region p').all_text_contents(),flush=True)
                page.screenshot(path=str(OUTPUT/f'{name}-failure.png'),full_page=True)
                raise
            page.screenshot(path=str(OUTPUT/f'{name}-live-preview.png'),full_page=True)
            card.get_by_role('button',name='Interactive',exact=True).click()
            expect(card.locator('iframe')).to_have_count(0)
            expect(card.locator('.interactive-hint')).to_be_hidden()
            if entry.get('intro'):
                expect(card.locator('.project-content > .project-summary')).to_be_visible()
                expect(card.locator('.project-content > .project-summary')).to_have_text(entry['intro'])
            expect(card.locator('.project-number')).to_have_text(f'{position:02d} / EXPLORE')
            if metadata.get('preview'):
                expect(card.locator('.project-visual img')).to_be_visible()
                expect(card.locator('.project-visual img')).to_have_attribute('src',urljoin(entry['manifest'],metadata['preview']))
            expect(card.locator('.preview-toggle')).to_have_attribute('aria-expanded','false')
            if name=='virtualface':
                expect(card.locator('.play-layout')).to_have_count(0)
            if name in ('tesserakt','stargaze','tutor','lightkeys','virtualface'):
                page.get_by_role('button',name='Enable generative graphics',exact=True).click()
        page.locator('.site-header').scroll_into_view_if_needed();page.wait_for_timeout(100)
        page.screenshot(path=str(OUTPUT/'desktop.png'),full_page=True)
        page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(150)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(OUTPUT/'mobile.png'),full_page=True)
        assert not errors,errors
        (OUTPUT/'summary.json').write_text(json.dumps({'passed':True,'project_ids':IDS,'count':COUNT,'page_errors':errors,
            'checks':['public manifests and thumbnails','registry order and numbering','sandboxed previews','Stargaze gaze mapping and keyboard controls','Tutor trace and session review','LightKeys MIDI dynamics and lamp movement','PianoRules video overlay and resource sharing','sound2midi sensitivity and motion','VirtualFace keyboard design and controller links','SALTA multimodal timeline','desktop/mobile','opt-in microphone','filters and MUK events']},indent=2)+'\n')
        context.close();browser.close()
    server.shutdown()
print(f'PASS: {COUNT} project-owned cards in registry order {IDS}; sandboxed sketches; desktop/mobile; keyboard and motion controls; microphone opt-in/stop/denial; reduced motion; disabled storage; safe metadata; category filters and MUK events.')
