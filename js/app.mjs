import { fetchJSON, normaliseProject, safeURL, sourceLabel } from './core.mjs';
import { mountField } from './field.mjs';
const $ = selector => document.querySelector(selector);
const base = new URL('../', import.meta.url);
const registryURL = new URL('data/projects.json', base);
let projects = [];
let selectedUse='all';
const frames = new Map();
let motion = !matchMedia('(prefers-reduced-motion: reduce)').matches;
try { const p=localStorage.getItem('prl:motion'); if(p!==null)motion=p==='on'; } catch {}
const element = (tag, className, content) => { const node=document.createElement(tag); if(className)node.className=className;if(content!=null)node.textContent=content;return node; };
function link(label, href, className='text-link') { const a=element('a',className,label);a.href=href;return a; }
function message(host, title, copy) { host.replaceChildren();const p=element('p','empty-state');if(title)p.append(element('strong','',title));p.append(document.createTextNode(copy));host.append(p);return p; }
function notifyFrames() {
  for (const [frame, record] of frames) {
    const rect=frame.getBoundingClientRect();
    const visible=rect.bottom>0 && rect.top<innerHeight && rect.right>0 && rect.left<innerWidth;
    frame.contentWindow?.postMessage({type:'prl:visibility',token:record.token,active:visible&&!document.hidden&&motion},'*');
  }
}
window.addEventListener('prl:motion', e=>{motion=e.detail.running;notifyFrames();});
document.addEventListener('visibilitychange',notifyFrames);
window.addEventListener('message',e=>{
  for(const [frame,record] of frames){
    if(e.source!==frame.contentWindow||e.data?.token!==record.token)continue;
    if(e.data.type==='prl:ready'){
      clearTimeout(record.timer);
      record.note.hidden=true;
      record.note.textContent='';
      frame.parentElement.setAttribute('aria-busy','false');
    }
    if(e.data.type==='prl:resize'&&Number.isFinite(e.data.height))frame.style.height=`${Math.max(180,Math.min(520,e.data.height))}px`;
  }
});
function removeFrame(frame) {
  const record=frames.get(frame);
  record.observer.disconnect();
  clearTimeout(record.timer);
  frames.delete(frame);
  frame.remove();
}
function togglePreview(project, card, button, visual) {
  const existing=card.querySelector('.embed-region');
  button.setAttribute('aria-expanded',String(!existing));
  button.title=existing?'Show interactive view':'Return to the static image';
  if(existing){
    removeFrame(existing.querySelector('iframe'));
    existing.replaceWith(visual);
    card.scrollIntoView({block:'nearest',behavior:'instant'});
    return;
  }
  const region=element('div','embed-region'), frame=document.createElement('iframe');
  region.setAttribute('aria-busy','true');
  const token=crypto.randomUUID(), url=new URL(project.embed);
  url.searchParams.set('prlToken',token);url.searchParams.set('motion',motion?'on':'off');url.searchParams.set('embed','1');
  frame.title=`${project.title} — interactive view`;
  // Opaque origin, no parent access, no popups, forms, navigation or hardware permissions.
  frame.setAttribute('sandbox','allow-scripts');
  frame.setAttribute('allow',"camera 'none'; microphone 'none'; geolocation 'none'; midi 'none'; autoplay 'none'");
  frame.referrerPolicy='no-referrer';frame.loading='lazy';frame.src=url.href;
  const observer=new IntersectionObserver(notifyFrames);
  const note=element('p','','Loading the interactive view…');
  note.setAttribute('role','status');
  const timer=setTimeout(()=>{
    region.setAttribute('aria-busy','false');
    note.textContent='If the interactive view is blank, use the project link below.';
  },10000);
  frames.set(frame,{token,observer,note,timer});observer.observe(frame);frame.addEventListener('load',notifyFrames);
  region.append(frame,note);
  visual.replaceWith(region);
  card.scrollIntoView({block:'start',behavior:'instant'});
}
function renderProjects() {
  for(const frame of frames.keys())removeFrame(frame);
  const grid=$('#projects-grid');grid.replaceChildren();
  const shown=projects.filter(p=>{
    const uses=[p.category,...p.tags,...p.uses].map(value=>value.toLowerCase());
    return selectedUse==='all'||uses.includes(selectedUse);
  });
  $('#project-count').textContent=`${String(shown.length).padStart(2,'0')} result${shown.length===1?'':'s'}`;
  for(const p of shown){
    const card=element('article','project-card');card.id=`tool-${p.id}`;card.tabIndex=-1;card.dataset.project=p.id;card.dataset.source=p.source||'manifest';
    const visual=element('div','project-visual');
    if(p.preview){const img=document.createElement('img');img.src=p.preview;img.alt=p.previewAlt;img.width=600;img.height=380;img.loading='lazy';img.addEventListener('error',()=>img.remove(),{once:true});visual.append(img);}
    visual.append(element('span','project-number',`${String(projects.indexOf(p)+1).padStart(2,'0')} / EXPLORE`),element('span','project-format',p.format));
    const content=element('div','project-content');
    const details=element('details','tool-details');
    details.append(element('summary','','Setup, credits & research'));
    const intro=p.intro||p.description.split(/(?<=[.!?])\s/)[0];
    if(intro!==p.description)details.append(element('p','project-summary',p.description));
    content.append(element('p','project-category',p.category+(p.status?` / ${p.status}`:'')),element('h3','',p.title),element('p','project-summary',intro));
    if(p.embed && p.interactiveHint)content.append(element('p','interactive-hint',p.interactiveHint));
    const tags=element('div','project-tags');for(const t of p.tags)tags.append(element('span','',t));details.append(tags);
    if(p.setup)details.append(element('p','project-setup',p.setup));
    if(p.people.length){
      const people=element('p','project-people');
      for(const person of p.people){
        if(p.collaborator==='margulis' && person==='Based on an idea by Jura Margulis')continue;
        if(people.childNodes.length)people.append(' · ');
        people.append(person==='Adrián Artacho'
          ?link(person+' ↗',p.profile||'https://muk.ac.at/studienangebot/lehrende/details/adrian-artacho.html','faculty')
          :person);
      }
      details.append(people);
    }
    for(const id of p.research){
      const study=document.getElementById(id);
      const title=study?.closest('.area')?.querySelector('.area-title')||study?.querySelector('h2');
      if(!title)continue;
      const credit=element('p','research-credit');
      const area=study.closest('.area');
      const siblings=p.research.filter(key=>area?.contains(document.getElementById(key)));
      const label=siblings.length>1?study.querySelector('h2').textContent:title.textContent;
      credit.append(link('Related research · '+label+' →','#'+study.id));
      const collaborator=document.getElementById(p.collaborator);
      if(collaborator?.href && study.contains(collaborator))credit.append(element('br'),p.role+' · ',link(collaborator.textContent,collaborator.href));
      const history=study.querySelector('.history');
      if(history && [...history.querySelectorAll('a')].some(a=>a.hash==='#tool-'+p.id)){
        credit.append(element('br'),link('Project history & Zenodo releases ↓','#'+history.id));
      }
      details.append(credit);
    }
    const actions=element('div','project-actions');
    const action=p.platform ? 'Open '+p.title : p.project ? 'Open details' : sourceLabel(p.repository);
    actions.append(link(action+' ↗',p.project||p.repository));
    if(!p.platform&&p.project&&p.repository&&p.repository!==p.project){
      details.append(link(sourceLabel(p.repository)+' ↗',p.repository,'repo-link'));
    }
    if(p.documentation)details.append(link('Documentation ↗',p.documentation,'repo-link'));
    if(p.publication)details.append(link('Publication ↗',p.publication,'repo-link'));
    if(p.embed){
      const button=element('button','preview-toggle','Interactive');
      button.type='button';
      button.title='Show interactive view';
      button.setAttribute('aria-expanded','false');
      const icon=element('span','preview-icon');
      icon.setAttribute('aria-hidden','true');
      button.append(icon);
      button.addEventListener('click',event=>{
        togglePreview(p,card,button,visual);
        // The frame comes before the toggle. Tab from the card enters its controls.
        if(event.detail===0 && button.getAttribute('aria-expanded')==='true')card.focus({preventScroll:true});
      });
      actions.prepend(button);
    }
    content.append(actions,details);card.append(visual,content);addShareLink(card,actions,'tool');grid.append(card);
  }
  if(!shown.length)message(grid,'More explorations to come.','No projects match this filter yet.');
  grid.setAttribute('aria-busy','false');
}
async function loadProjects(){
  const grid=$('#projects-grid'),notice=$('#project-notice');
  try{
    const registry=await fetchJSON(registryURL);
    if(!Array.isArray(registry.projects)||registry.projects.length>100)throw new Error('Invalid project registry');
    const ids=new Set(),active=registry.projects.filter(e=>e.enabled!==false);
    for(const e of active){if(!/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/.test(e.id)||ids.has(e.id))throw new Error('Project ids must be valid and unique');ids.add(e.id);}
    const failures=[];
    const resolved=await Promise.all(active.map(async entry=>{
      const strings=value=>Array.isArray(value)?value.filter(item=>typeof item==='string'):[];
      const details={
        intro:typeof entry.intro==='string'?entry.intro:'',
        interactiveHint:typeof entry.interactiveHint==='string'?entry.interactiveHint:'',
        role:entry.role||'Collaborator',research:strings([].concat(entry.research)),collaborator:entry.collaborator,uses:strings(entry.uses),setup:typeof entry.setup==='string'?entry.setup:''};
      const manifest=safeURL(entry.manifest,registryURL);
      if(manifest)try{
        const raw=await fetchJSON(manifest,{timeout:6500,maxBytes:65536});
        const p=normaliseProject(raw,manifest,entry.id);
        // A recorder can supply an illustration while its parent platform owns the workflow.
        const platform=safeURL(entry.platform?.url,registryURL);
        if(platform){
          details.platform=true;
          details.project=platform;
          details.profile=safeURL(entry.platform.profile,registryURL);
          if(typeof entry.platform.description==='string')details.description=entry.platform.description;
        }
        return {...p,...details,documentation:safeURL(entry.documentation || raw.documentation,manifest),source:'manifest'};
      }catch(error){console.info(`[portal] ${entry.id}: ${error.message}`);}
      failures.push(entry);
      try{return {...normaliseProject(entry.fallback,registryURL,entry.id),...details,source:'fallback'};}catch{return null;}
    }));
    projects=resolved.filter(Boolean);renderProjects();
    if(location.hash.startsWith('#tool-'))navigate();
    if(!projects.length&&active.length)message(grid,'The collection is temporarily unavailable.','Please reload, or open the projects directly below.');
    if(failures.length){
      notice.hidden=false;notice.replaceChildren(document.createTextNode('Some project metadata could not be loaded. '));
      for(const e of failures){const manifest=safeURL(e.manifest,registryURL);if(manifest)notice.append(link(`Open ${e.id} ↗`,new URL('../',manifest).href),document.createTextNode('  '));}
    }
  }catch(error){message(grid,'The collection could not be loaded.','Please reload the page or open the source repository linked below.');grid.setAttribute('aria-busy','false');console.warn(error);}
}
$('#filters').addEventListener('click',event=>{
  const button=event.target.closest('button[data-filter]');
  if(!button)return;
  selectedUse=button.dataset.filter;
  button.parentElement.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  renderProjects();
});
function revealLinkedTool(){
  if(!location.hash.startsWith('#tool-'))return;
  const id=location.hash.slice(6);
  if(!projects.some(p=>p.id===id))return;
  if(!document.getElementById('tool-'+id)){
    selectedUse='all';
    document.querySelectorAll('#filters button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter==='all')));
    renderProjects();
  }
  const card=document.getElementById('tool-'+id);
  card.querySelector('.preview-toggle[aria-expanded="false"]')?.click();
  card.focus({preventScroll:true});
  card.scrollIntoView({block:'start',behavior:'instant'});
}
function addShareLink(target,host,kind){
  const button=element('button','share-link','Copy '+kind+' link');
  button.type='button';
  const label=button.textContent;
  const name=target.querySelector('.area-title,h2,h3').textContent.trim();
  button.setAttribute('aria-label',label+' for '+name);
  const status=element('span','share-status');
  status.setAttribute('role','status');
  let timer;
  button.addEventListener('click',async()=>{
    const url=new URL(location.pathname,location.origin);
    url.hash=target.id;
    try{
      await navigator.clipboard.writeText(url.href);
      clearTimeout(timer);
      status.textContent='Copied';
      timer=setTimeout(()=>{status.textContent='';},2200);
    }catch{
      window.prompt('Copy this '+kind+' link',url.href);
    }
  });
  const row=element('div','share-row');
  row.append(button,status);
  host.append(row);
  return row;
}
for(const area of document.querySelectorAll('.area')){
  area.tabIndex=-1;
  const summary=area.querySelector('summary');
  summary.after(addShareLink(area,area,'area'));
  // Keep the address bar useful when visitors expand an area by hand.
  summary.addEventListener('click',()=>{
    const current=document.getElementById(location.hash.slice(1));
    if(!area.open)history.replaceState(null,'','#'+area.id);
    else if(area.contains(current))history.replaceState(null,'','#research');
  });
  for(const study of area.querySelectorAll('.research')){
    study.tabIndex=-1;
    addShareLink(study,study.querySelector('h2').parentElement,'project');
  }
}
function navigate(){
  const hash=location.hash;
  const target=document.getElementById(hash.slice(1));
  const tools=!target?.closest('#research');
  $('#projects').hidden=!tools;
  $('#research').hidden=tools;
  for(const a of document.querySelectorAll('.switcher a')){
    if(a.hash===(tools?'#projects':'#research'))a.setAttribute('aria-current','true');
    else a.removeAttribute('aria-current');
  }
  if(hash.startsWith('#tool-')){
    revealLinkedTool();
    return;
  }
  if(!target)return;
  const area=target.closest('.area');
  if(area)area.open=true;
  if(target.matches('.area,.research'))target.focus({preventScroll:true});
  target.scrollIntoView({block:'start',behavior:'instant'});
}
window.addEventListener('hashchange',navigate);
document.addEventListener('click',event=>{
  const a=event.target.closest('a[href^="#"]');
  if(a && a.hash===location.hash && !event.metaKey && !event.ctrlKey){
    event.preventDefault();
    navigate();
  }
});
navigate();
mountField($('#signal-field'),$('#field'),$('#motion-toggle'));
loadProjects();
