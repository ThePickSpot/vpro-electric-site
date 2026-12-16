#!/usr/bin/env python3
"""Guardrail check for generated pages. Usage: check.py <file.html> [...]. Exit 1 on any violation."""
import json, os, re, sys
CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')))
bad = 0
for i, f in enumerate(sys.argv[1:]):
    t = open(f).read()
    main = t[t.find('<main>'):t.find('</main>')]
    # body text + alt text + json-ld, lowercased
    txt = (re.sub(r'<[^>]+>', ' ', main) + ' ' + ' '.join(re.findall(r'alt="([^"]*)"', main))
           + ' ' + ' '.join(re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S))
           + ' ' + ' '.join(re.findall(r'<(?:title|meta name="description" content=")([^<"]*)', t))).lower()
    for term, why in CFG['banned']:
        pat = r'\b' + re.escape(term) + r'\b' if term[0].isalnum() else re.escape(term)
        if re.search(pat, txt):
            print('FAIL %s: "%s" (%s)' % (f, term, why)); bad += 1
    if i == 0:  # the new page: license only in footer
        vis = re.sub(r'<script.*?</script>', '', t, flags=re.S)
        n = vis.count(CFG['license_string'])
        if n > CFG['license_max_count']:
            print('FAIL %s: license # appears %d times' % (f, n)); bad += 1
        if re.search(r'\b\d{2,5}\s+[A-Z][a-z]+\s+(St|Ave|Rd|Dr|Blvd|Ln|Ct|Way|Ter|Pl)\b', re.sub(r'<[^>]+>', ' ', main)):
            print('FAIL %s: looks like a street address' % f); bad += 1
print('check: %s' % ('OK' if not bad else '%d problem(s)' % bad))
sys.exit(1 if bad else 0)
