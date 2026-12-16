#!/usr/bin/env python3
"""Turn one finished job (job.json + photos) into a project page on the static site.

Usage:  python3 _autopilot/build_project.py <job.json> <photos_dir>
Run from the repo root. Writes:
  projects/<slug>/index.html, img/*.webp, projects/index.html (hub),
  sitemap.xml entry, "Recent projects" block on the city + service page.
Then runs check.py on everything it touched; exits non-zero if a rule is broken.

job.json fields (the agent writes this from the owner's note; only facts from the note):
  slug          url slug, e.g. "landscape-lighting-boca-raton-1"
  service       key from config.services
  city          key from config.cities, or null when the owner did not name a city
  title         short page name, e.g. "Landscape lighting"
  property      e.g. "Luxury residence"   (no client names, no addresses)
  summary       2-3 sentences
  scope         list of short bullets (only what the owner said)
  faqs          list of [question, answer] (2-3, general knowledge + the job)
  photos        list of {"file": "<name in photos_dir>", "alt": "<what is visible>"}; first = hero
  date          "YYYY-MM"  (optional)
"""
import json, os, re, sys, hashlib, html
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
try:
    import pillow_heif; pillow_heif.register_heif_opener()
except ImportError:
    pass

ROOT = os.getcwd()
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'config.json')))
SITE = CFG['site']
E = html.escape
CITY_NAMES = {}


def city_name(slug):
    if slug in CITY_NAMES: return CITY_NAMES[slug]
    p = os.path.join(ROOT, 'areas', slug, 'index.html')
    m = re.search(r'<span aria-current="page">([^<]+)</span>', open(p).read())
    CITY_NAMES[slug] = m.group(1) if m else slug.replace('-', ' ').title()
    return CITY_NAMES[slug]


def save_img(src, R, eager=False, alt=''):
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')   # re-encode = EXIF/GPS dropped
    im.thumbnail((1400, 1400), Image.LANCZOS)
    h = hashlib.sha1(im.tobytes()[:200000]).hexdigest()[:10]
    name = 'img/p%s.webp' % h
    im.save(os.path.join(ROOT, name), quality=78)
    w, hh = im.size
    half = 'img/p%s-%d.webp' % (h, w // 2)
    im.resize((w // 2, hh * (w // 2) // w), Image.LANCZOS).save(os.path.join(ROOT, half), quality=78)
    tag = '<img src="%s%s" srcset="%s%s %dw, %s%s %dw" sizes="(max-width:860px) 100vw, 40vw" alt="%s" width="%d" height="%d" %s>' % (
        R, name, R, half, w // 2, R, name, w, E(alt), w, hh,
        'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"')
    return tag, name, (R + half)


def save_bg(src, R):
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB'); im.thumbnail((900, 900), Image.LANCZOS)
    im = ImageEnhance.Color(ImageEnhance.Brightness(im.filter(ImageFilter.GaussianBlur(6))).enhance(.55)).enhance(.75)
    name = 'img/p%s-bg.webp' % hashlib.sha1(im.tobytes()[:100000]).hexdigest()[:10]
    im.save(os.path.join(ROOT, name), quality=55)
    return R + name


def shell():
    t = open(os.path.join(ROOT, CFG['shell_page'])).read()
    head_top = t[:t.find('<title>')]
    header = t[t.find('</head>'):t.find('<main>')]
    foot = t[t.find('</main>'):]
    return head_top, header, foot


def page(R, path, title, desc, ld, body):
    head_top, header, foot = shell()
    # shell links are relative to areas/<city>/ (../../); our pages sit at the same depth
    meta = ('<title>%s</title><meta name="description" content="%s">\n<link rel="canonical" href="%s%s">\n'
            '<meta property="og:type" content="website"><meta property="og:site_name" content="%s"><meta property="og:url" content="%s%s">'
            '<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:image" content="%sog.jpg">'
            '<meta name="twitter:card" content="summary_large_image">\n') % (E(title), E(desc), SITE, path, CFG['business'], SITE, path, E(title), E(desc), SITE)
    t = open(os.path.join(ROOT, CFG['shell_page'])).read()
    links = t[t.find('<link rel="icon"'):t.find('<script type="application/ld+json">')]
    out = head_top + meta + links + '<script type="application/ld+json">%s</script>\n' % json.dumps(ld, separators=(',', ':')) + header + '<main>\n' + body + '\n' + foot
    if R != '../../':
        out = out.replace('../../', R)
    return out


def crumbs(R, items):
    return '<nav class="crumbs" aria-label="Breadcrumb">' + ' <span>/</span> '.join(
        ('<a href="%s%s">%s</a>' % (R, u, E(n)) if u is not None else '<span aria-current="page">%s</span>' % E(n)) for n, u in items) + '</nav>'


def build(job, pdir):
    R = '../../'
    slug = job['slug']; svc = job['service']; city = job.get('city')
    assert re.fullmatch(r'[a-z0-9-]+', slug), 'bad slug'
    assert svc in CFG['services'], 'unknown service ' + svc
    assert city is None or city in CFG['cities'], 'unknown city ' + str(city)
    cname = city_name(city) if city else None
    path = 'projects/%s/' % slug
    h1 = job['title'] + (' in %s, FL' % cname if cname else '')
    title = '%s | %s Project | %s' % (h1, job.get('property', 'Recent'), CFG['business'])
    desc = re.sub(r'\s+', ' ', job['summary'])[:155]
    photos = job['photos']; assert photos, 'no photos'
    hero_tag, hero_name, hero_small = save_img(os.path.join(pdir, photos[0]['file']), R, True, photos[0]['alt'])
    bg = save_bg(os.path.join(pdir, photos[min(1, len(photos) - 1)]['file']), R)
    gal = ''
    for p in photos[1:9]:
        tag, _, _ = save_img(os.path.join(pdir, p['file']), R, False, p['alt'])
        gal += '<figure>%s<figcaption>%s</figcaption></figure>' % (tag, E(p['alt']))
    scope = ''.join('<li>%s</li>' % E(s) for s in job['scope'])
    faq = ''.join('<details><summary>%s</summary><p>%s</p></details>' % (E(q), E(a)) for q, a in job['faqs'])
    eb = ' · '.join(x for x in [job.get('property'), CFG['services'][svc], cname] if x)
    bcs = [('Home', ''), ('Projects', 'projects/'), (h1, None)]
    rel = '<a class="slink rv" href="%sservices/%s/"><b>%s</b><span>Service details</span></a>' % (R, svc, E(CFG['services'][svc]))
    if city:
        rel += '<a class="slink rv" href="%sareas/%s/"><b>Electrician in %s</b><span>Local service area</span></a>' % (R, city, E(cname))
    rel += '<a class="slink rv" href="%sprojects/"><b>All projects</b><span>More of our work</span></a>' % R
    body = f'''<section class="phero bgx" style="--bg:url({bg})"><i class="glow"></i><div class="w phg">
  <div class="phc">{crumbs(R, bcs)}
    <span class="eb">{E(eb)}</span><h1>{E(job['title'])}{' in <span class="slab" style="color:var(--or)">%s</span>' % E(cname) if cname else ''}</h1><p class="lead">{E(job['summary'])}</p>
    <div class="cta2"><a class="btn c" href="{R}#book">Get started</a><a class="btn co" href="tel:+16469726950">Call (646)&nbsp;972-6950</a></div></div>
  <figure class="phi">{hero_tag}<figcaption>{E(photos[0]['alt'])}</figcaption></figure>
</div></section>
<section><div class="w why2"><div><h2>What we <span class="slab" style="color:var(--or)">did</span></h2><p class="mute">{E(job.get('property', ''))}{(' · ' + E(cname)) if cname else ''}</p></div><div class="cols3"><div class="rv"><h3>Scope</h3><ul>{scope}</ul></div></div></div></section>
{'<section><div class="w"><div class="head"><h2>Project <span class="slab" style="color:var(--or)">photos</span></h2></div><div class="gal4">' + gal + '</div></div></section>' if gal else ''}
<section><div class="w"><div class="head"><h2>Related</h2></div><div class="slinks s4">{rel}</div></div></section>
<section><div class="w why2"><div><h2>Questions</h2><p class="mute">Not seeing yours? Call (646)&nbsp;972-6950.</p></div><div class="faq">{faq}</div></div></section>
<section class="band bgx" style="--bg:url({bg})"><i class="glow"></i><div class="w"><h2>Planning something similar?</h2><div class="cta2"><a class="btn c" href="{R}#book">Get started</a><a class="btn co" href="tel:+16469726950">Call (646)&nbsp;972-6950</a></div></div></section>'''
    biz = {"@type": "Electrician", "@id": SITE + "#business", "name": "V-PRO Electric LLC", "url": SITE}
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + (u if u is not None else path)} for i, (n, u) in enumerate(bcs)]},
        {"@type": "CreativeWork", "name": h1, "description": desc, "url": SITE + path, "image": [SITE + hero_name], "creator": biz,
         "about": {"@type": "Service", "name": CFG['services'][svc], "provider": {"@id": SITE + "#business"}, **({"areaServed": {"@type": "City", "name": cname + ", FL"}} if cname else {})},
         **({"dateCreated": job['date']} if job.get('date') else {})},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in job['faqs']]}]}
    os.makedirs(os.path.join(ROOT, path), exist_ok=True)
    open(os.path.join(ROOT, path, 'index.html'), 'w').write(page(R, path, title, desc, ld, body))
    return {'slug': slug, 'path': path, 'h1': h1, 'service': svc, 'city': city, 'thumb': hero_small.replace(R, ''), 'alt': photos[0]['alt'], 'property': job.get('property', '')}


def card(R, p):
    return '<a class="slink rv pcard" href="%s%s"><img src="%s%s" alt="%s" loading="lazy" style="width:100%%;aspect-ratio:4/3;object-fit:cover;margin-bottom:12px"><b>%s</b><span>%s</span></a>' % (
        R, p['path'], R, p['thumb'], E(p['alt']), E(p['h1']), E(p['property']))


def index_pages(state):
    pubs = [j['page'] for j in state['jobs'].values() if j.get('page') and j.get('status') in ('draft', 'published')]
    pubs.sort(key=lambda p: p['slug'])
    R = '../'
    cards = ''.join(card(R, p) for p in reversed(pubs))
    body = f'''<section class="phero"><div class="w"><div class="phc">{crumbs(R, [('Home', ''), ('Projects', None)])}
<span class="eb">Real work · Broward &amp; Palm Beach County</span><h1>Recent <span class="slab" style="color:var(--or)">projects</span></h1>
<p class="lead">Finished jobs by V-PRO Electric: luxury lighting, smart home, panel upgrades, renovations and commercial work. Every photo is our own installation.</p></div></div></section>
<section><div class="w"><div class="slinks s4">{cards}</div></div></section>'''
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Recent projects", "url": SITE + "projects/"}
    out = page('../../', 'projects/', 'Recent Electrical Projects in Broward & Palm Beach | V-PRO Electric',
               'Real electrical projects by V-PRO Electric: luxury lighting, smart home, panel upgrades and renovations across Broward and Palm Beach County.', ld, body)
    out = out.replace('../../', R).replace('href="../../', 'href="../')
    os.makedirs(os.path.join(ROOT, 'projects'), exist_ok=True)
    open(os.path.join(ROOT, 'projects/index.html'), 'w').write(out)
    # blocks on city + service pages
    targets = {}
    for p in pubs:
        targets.setdefault('services/%s/index.html' % p['service'], []).append(p)
        if p['city']:
            targets.setdefault('areas/%s/index.html' % p['city'], []).append(p)
    for f in set(targets) | set(state.get('block_pages', [])):
        fp = os.path.join(ROOT, f)
        t = open(fp).read()
        t = re.sub(r'<!--projects-->.*?<!--/projects-->', '', t, flags=re.S)
        ps = targets.get(f, [])
        if ps:
            blk = '<!--projects--><section><div class="w"><div class="head"><h2>Recent <span class="slab" style="color:var(--or)">projects</span></h2></div><div class="slinks s4">%s</div></div></section><!--/projects-->' % ''.join(card('../../', p) for p in reversed(ps[-4:]))
            anchor = '<section><div class="w why2">'
            t = t.replace(anchor, blk + anchor, 1) if anchor in t else t.replace('</main>', blk + '</main>', 1)
        open(fp, 'w').write(t)
    state['block_pages'] = sorted(set(targets) | set(state.get('block_pages', [])))
    # sitemap
    sm = open(os.path.join(ROOT, 'sitemap.xml')).read()
    for u in ['projects/'] + [p['path'] for p in pubs]:
        loc = '<url><loc>%s%s</loc></url>' % (SITE, u)
        if loc not in sm:
            sm = sm.replace('</urlset>', loc + '\n</urlset>')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w').write(sm)
    return sorted(set(targets)) + ['projects/index.html']


if __name__ == '__main__':
    jobf, pdir = sys.argv[1], sys.argv[2]
    job = json.load(open(jobf))
    stf = os.path.join(HERE, 'jobs.json'); state = json.load(open(stf))
    info = build(job, pdir)
    key = job.get('folder_id') or job['slug']
    state['jobs'].setdefault(key, {}).update({'slug': job['slug'], 'status': 'draft', 'page': info})
    touched = index_pages(state)
    json.dump(state, open(stf, 'w'), indent=1)
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(HERE, 'check.py'), info['path'] + 'index.html'] + touched)
    sys.exit(r.returncode)
