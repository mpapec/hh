import sys, zipfile, re, html
z = zipfile.ZipFile(sys.argv[1]); opf = z.read('OEBPS/content.opf').decode()
print(re.findall(r'<dc:(title|creator|description)[^>]*>(.*?)</dc', opf, re.S)[:3], file=sys.stderr)
man = dict(re.findall(r'<item[^>]*id="([^"]+)"[^>]*href="([^"]+)"', opf))
man.update({i:h for h,i in re.findall(r'<item[^>]*href="([^"]+)"[^>]*id="([^"]+)"', opf)})
out = open(sys.argv[2], 'w')
for idref in re.findall(r'<itemref[^>]*idref="([^"]+)"', opf):
    t = z.read('OEBPS/' + man[idref]).decode()
    t = re.sub(r'</(p|h\d|div)>', '\n', t); t = html.unescape(re.sub(r'<[^>]+>', '', t))
    out.write(f'\n#### {man[idref]}\n' + re.sub(r'\n\s*\n+', '\n', t))
