import { cp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { dirname, resolve } from 'node:path';
import { fetchText, parseCSV, normaliseEvents, safeURL } from '../js/core.mjs';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const publicBase = 'https://muk-labs.github.io/PORTAL/data/events.json';

/** Validate the editable registry without fixing its length or display order. */
export function validateRegistry(registry) {
  if (!registry || registry.version !== 1 || !Array.isArray(registry.projects))
    throw new Error('data/projects.json: expected version 1 and a projects array');
  const ids = new Set();
  for (const entry of registry.projects) {
    if (!entry || typeof entry.id !== 'string' || !/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/.test(entry.id))
      throw new Error('data/projects.json: every project needs a valid id');
    if (ids.has(entry.id)) throw new Error(`data/projects.json: duplicate project id ${entry.id}`);
    ids.add(entry.id);
    if (!safeURL(entry.manifest)) throw new Error(`data/projects.json: invalid manifest URL for ${entry.id}`);
    if (entry.enabled != null && typeof entry.enabled !== 'boolean')
      throw new Error(`data/projects.json: enabled must be a boolean for ${entry.id}`);
  }
  return registry;
}

/** The browser only reads a same-origin snapshot: no Google scripts, keys or CORS proxy. */
export async function resolveEventFeed(config, saved, fetcher = fetchText) {
  normaliseEvents(saved, publicBase); // A broken local fallback must fail the build.
  const checkedAt = new Date().toISOString();
  const feed = config?.eventsFeed;
  if (!feed?.url?.trim()) return { ...saved, feed:{ state:'local', checkedAt } };
  try {
    const url = safeURL(feed.url);
    if (!url || !url.startsWith('https://')) throw new Error('External event feed must use HTTPS');
    if (!['csv','json'].includes(feed.format)) throw new Error('Feed format must be csv or json');
    const source = await fetcher(url, { timeout:15000, maxBytes:1048576 });
    const parsed = feed.format === 'csv' ? parseCSV(source) : JSON.parse(source);
    const records = Array.isArray(parsed) ? parsed : parsed.events;
    normaliseEvents(records, url);
    const events = records.map(event => ({ ...event, url:safeURL(event.url,url) }));
    return { version:1, events, feed:{ state:'external', checkedAt } };
  } catch (error) {
    console.warn(`External events feed unavailable; using data/events.json. ${error.message}`);
    return { ...saved, feed:{ state:'fallback', checkedAt } };
  }
}

export async function build(previews=[]) {
  const target = resolve(root, '_site');
  let registry;
  try { registry = JSON.parse(await readFile(resolve(root,'data/projects.json'),'utf8')); }
  catch (error) { throw new Error(`Cannot read data/projects.json; check JSON commas and quoting. ${error.message}`); }
  validateRegistry(registry);
  await rm(target,{recursive:true,force:true});await mkdir(target,{recursive:true});
  // Explicit allow-list: never publish .git, workflows, tests or arbitrary local files.
  for(const name of ['index.html','privacy.html','tagung-2027','assets','js','templates','Reference'])
    await cp(resolve(root,name),resolve(target,name),{recursive:true});
  await writeFile(resolve(target,'.nojekyll'),'');
  await mkdir(resolve(target,'data'));
  for(const [previewId,previewDir] of previews){
    const entry=registry.projects.find(p=>p.id===previewId);
    if(!entry||!previewDir||process.env.CI)throw new Error('Local preview requires a registered ID and a portal directory outside CI');
    const folder=resolve(target,'local-preview',entry.id);
    await mkdir(folder,{recursive:true});
    for(const name of ['metadata.json','preview.svg','index.html']){
      await writeFile(resolve(folder,name),await readFile(resolve(previewDir,name)));
    }
    entry.manifest=`../local-preview/${entry.id}/metadata.json`;
  }
  await writeFile(resolve(target,'data/projects.json'),JSON.stringify(registry,null,2)+'\n');
  await writeFile(resolve(target,'data/build.json'),JSON.stringify({commit:process.env.GITHUB_SHA||'local',builtAt:new Date().toISOString()},null,2)+'\n');
  console.log(`Built _site/ · ${registry.projects.filter(p=>p.enabled!==false).length} project(s)`);
}
if(process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  const previews=[];
  for(let i=2;i<process.argv.length;i+=3){
    if(process.argv[i]!=='--preview'||!process.argv[i+2])throw new Error('Expected --preview <id> <portal directory>');
    previews.push([process.argv[i+1],process.argv[i+2]]);
  }
  await build(previews);
}
