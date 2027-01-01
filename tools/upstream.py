"""Project a pinned school-building revision into editable model sources.

Everything below is a positive list. The source tree is read as Git blobs only.
Use the same projection on both sides of a three-way merge.
"""
from pathlib import Path
import re


SECTIONS = {
    'core': [
        ('const schema=', 'let cfg='),
        ('let rng=', 'function trackHit('),
        ('const extraLobbies=', None),
    ],
    'building': [
        ('function plan(', 'function clearDrape59('),
        ('function cloth(', 'function inClass('),
        ('function schoolMat(', 'function focusRooms('),
        ('function plaque(', 'function toggleChairs('),
        ('function westOffice(', 'function focusOffices('),
        ('function room(', 'function swingHit('),
    ],
    'stairs': [
        ('function stairs(', 'function inStore('),
        ('let toilets=', 'const reflections='),
        ('function mirrorWC(', 'function reflectWC('),
        ('function swingWC(', 'function toggleWC('),
        ('const LT=', 'function approachView('),
        ('function lectureAccess(', 'function sideMap('),
        ('function hallLevel(', 'function auditorium('),
        ('function lectureFinish(', None),
    ],
    'terrace': [
        ('function activityTop(', 'function mapAnnex('),
        ('const bayRise=', 'function frontMap('),
        ('function sideFill(', 'function sideMap('),
        ('function stairWorks(', 'function overheadAt85('),
        ('function stone89(', 'function pondVault76('),
    ],
    'grounds': [
        ('function groundHeight(', 'function officeSeat80('),
        ('let first=', 'function lowerMove('),
    ],
    'landscape': [
        ('const qu52=', 'function pondPlan54('),
        ('function pool52(', 'function map65('),
        ('function northLevel64(', 'function plan64('),
        ('function inYard63(', 'function plan63('),
        ('function garden63(', 'function updateTurf76('),
        ('function disk(', 'const sky='),
        ('function autumn(', 'function index68('),
        ('function channel68(', 'function riverVault68('),
    ],
    'figure': [('function carve52(', None)],
}
ASSETS = {'assets/forms.sculta': 'model/forms.sculta', 'assets/ao.bin': 'model/ao.bin'}
PATHS = {**{'src/'+key+'.js': 'model/main/'+key+'.js' for key in SECTIONS}, **ASSETS}


def project(path, data):
    if path == 'assets/ao.bin':
        return data
    text = data.decode('utf-8').replace('\r\n', '\n')
    if path in ASSETS:
        return text.encode()
    name = Path(path).stem
    chunks = []
    cursor = 0
    for first, last in SECTIONS[name]:
        def marker(prefix):
            if prefix is None:
                return len(text)
            matches = list(re.finditer('^'+re.escape(prefix), text, re.M))
            if len(matches) != 1:
                raise ValueError(f'{path}: expected exactly one model boundary {prefix!r}')
            return matches[0].start()
        start, end = marker(first), marker(last)
        if not cursor <= start < end:
            raise ValueError(f'{path}: model boundaries moved')
        chunks.append(text[start:end].rstrip())
        cursor = end
    out = '\n'.join(chunks)
    if name == 'core':
        out = out.replace("document.createElement('canvas');c.width=w;c.height=h", 'createCanvas(w,h)')
        out = out.replace("document.createElement('canvas');c.width=c.height=n", 'createCanvas(n,n)')
        out = out.replace('renderer.capabilities.getMaxAnisotropy()', '8')
        out = out.replace('renderer.capabilities.isWebGL2', 'true')
        out = out.replace("Uint8Array.from(atob('@@forms.glb@@'),c=>c.charCodeAt(0))", 'forms')
    elif name == 'building':
        # Keep the books and spine artwork without distributing cover photographs.
        out = re.sub(r',"@@covers/\d+\.jpg@@"', '', out)
        out = out.replace(',url]', ']')
        out = re.sub(r'const map=new T\.TextureLoader\(\)\.load\(url,.*?;map\.anisotropy=8;',
                     'const map=bookCover(subject,volume);', out)
    elif name == 'landscape':
        out = out.replace("matchMedia('(pointer:coarse)').matches?28:39",'39')
        out = out.replace("Uint8Array.from(atob('@@ao.bin@@'),c=>c.charCodeAt(0))", 'occlusion')
    elif name == 'stairs':
        out = out.replace('mirrorsFX[i]', 'mirrorFinish').replace(';dirty=true', '')
    out = re.sub(r'console\.debug\(\x27\[(?:fit|yard)\].*?\)\);?', '', out)
    out = re.sub(r'const _[fy]t0=performance\.now\(\);', '', out)
    out = '\n'.join(line.rstrip() for line in out.splitlines())
    out = re.sub(r'\n{3,}', '\n\n', out).strip()+'\n'
    if match := re.search(r'\b(?:document|window|navigator|localStorage|location|renderer|camera)\s*\.[ \t]*[A-Za-z_$]|\b(?:matchMedia|requestAnimationFrame|fetch|addEventListener|setTimeout|require|import|eval|Function)\s*\(|\b(?:globalThis|process|WebGLRenderer)\b|@@|\$\(', out):
        raise ValueError(f'{path}: unexpected runtime dependency in model source {out[match.start()-48:match.end()+48]}')
    return out.encode()
