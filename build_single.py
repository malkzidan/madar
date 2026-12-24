#!/usr/bin/env python3
"""Bundle index.html + css + fonts + data + app.js into one self-contained madar.html."""
import re, base64, os

html = open('index.html').read()
fonts_css = open('assets/fonts.css').read()
style_css = open('assets/style.css').read()
fonts_inline = re.sub(
    r"url\((fonts/[^)]+\.woff2)\)",
    lambda m: "url(data:font/woff2;base64,%s)" % base64.b64encode(open('assets/' + m.group(1), 'rb').read()).decode(),
    fonts_css)
out = html.replace(
    '<link rel="stylesheet" href="assets/fonts.css">\n<link rel="stylesheet" href="assets/style.css">',
    '<style>\n' + fonts_inline + '\n' + style_css + '\n</style>')
out = out.replace(
    '<script src="data/site.js"></script>\n<script src="assets/app.js"></script>',
    '<script>\n' + open('data/site.js').read() + '\n</script>\n<script>\n' + open('assets/app.js').read() + '\n</script>')
open('madar.html', 'w').write(out)
print('madar.html', round(os.path.getsize('madar.html') / 1024), 'KB')
