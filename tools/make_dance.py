"""리듬게임(003 집 보내줘 댄스) 캐릭터 시트 생성기

assets/dance/base/<id>_base.png (새 정면 도트, 1배)를 읽어서 8프레임 시트를 만들고 index.html 에 넣는다.
  0 기본 · 1 왼팔 들기 · 2 오른팔 들기 · 3 걷기1(왼발+오른팔) · 4 걷기2(오른발+왼팔)
  5 시무룩(눈 감고 처진 눈) · 6 눈 깜빡임 · 7 두 팔 만세
팔 · 발: 상자 안 도트를 1도트 위로 / 눈: 눈 상자를 피부색으로 덮고 감은 눈 선을 그림

실행:  python tools/make_dance.py
출력:  assets/dance/<id>_D.png (시트) · assets/dance/preview.png (확대 미리보기) · index.html 의 CHS.<id>.D

그림을 바꿔 팔 · 발 · 눈 위치가 달라지면 아래 SPEC 좌표(1배, 끝 포함: x0, x1, y0, y1)를 같이 고친다.
"""
import os, re, base64, io
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
D = os.path.join(ROOT, 'assets', 'dance')
T = (0, 0, 0, 0)
K = (0, 0, 0, 255)
SPEC = {
    'yk': dict(name='양파쿵야', armL=(0, 3, 24, 28), armR=(22, 25, 24, 28), footL=(7, 11, 29, 31), footR=(14, 18, 29, 31), eyeL=(4, 10, 13, 19), eyeR=(15, 21, 13, 19), skin=(12, 16)),
    'jm': dict(name='주먹밥쿵야', armL=(1, 3, 18, 21), armR=(19, 21, 18, 21), footL=(7, 10, 22, 24), footR=(12, 15, 22, 24), eyeL=(6, 8, 10, 12), eyeR=(13, 16, 10, 12), skin=(11, 12), out=2),   # 팔이 몸과 같은 흰색 → 더 바깥으로
    'sk': dict(name='샐러리쿵야', armL=(11, 13, 17, 20), armR=(28, 30, 17, 20), footL=(16, 19, 21, 23), footR=(22, 25, 21, 23), eyeL=(13, 18, 8, 13), eyeR=(23, 28, 8, 13), skin=(20, 14)),   # 눈 아래 빨간 테두리(y=13)까지 덮어야 감은 눈에 빨간 줄이 안 남음
    'mk': dict(name='무시쿵야', armL=(0, 2, 22, 25), armR=(18, 20, 22, 25), footL=(6, 9, 26, 28), footR=(11, 14, 26, 28), eyeL=(4, 7, 14, 17), eyeR=(13, 16, 14, 17), skin=(10, 13)),
    'bk': dict(name='반계쿵야', armL=(3, 5, 20, 22), armR=(16, 18, 20, 22), footL=(7, 10, 25, 26), footR=(11, 14, 25, 26), eyeL=(4, 8, 11, 15), eyeR=(13, 17, 11, 15), skin=(10, 13), noarm=True),   # 팔(회색 소매)이 두건 띠와 얼굴 사이 몸 안쪽 → 옮기면 구멍 · 겹침으로 깨짐 → 팔 들기 없음 (발 · 눈만)
}


def dark(c):
    return c[3] and sum(c[:3]) < 90


def body_mask(im, seed):
    """몸 안쪽: 얼굴 한 점에서 외곽선(어두운 도트)을 넘지 않고 이어진 칸"""
    W, H = im.size
    p = im.load()
    seen, st = set(), [seed]
    while st:
        x, y = st.pop()
        if (x, y) in seen or not (0 <= x < W and 0 <= y < H):
            continue
        c = p[x, y]
        if not c[3] or dark(c):
            continue
        seen.add((x, y))
        st += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return seen


def part(im, box, body):
    """상자 안의 부품(팔 · 발): 몸 안쪽과 이어지지 않은 색 칸 + 그 칸을 둘러싼 외곽선 (몸과 맞닿은 외곽선은 몸에 남김)"""
    x0, x1, y0, y1 = box
    p = im.load()
    inner = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if p[x, y][3] and not dark(p[x, y]) and (x, y) not in body}
    nb = lambda x, y, d: [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and (d == 8 or not (i and j))]
    line = {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if dark(p[x, y])
            and any(q in inner for q in nb(x, y, 8)) and not any(q in body for q in nb(x, y, 4))}
    return {q: p[q] for q in inner | line}


def move(im, px, dx, dy, keep=False):
    p = im.load()
    if not keep:
        for q in px:
            p[q] = T
    for (x, y), c in px.items():
        p[x + dx, y + dy] = c


def shut(im, box, skin, sad, side):
    """눈 감기: 눈 상자를 피부색으로 덮고 그림 (깜빡임 = 일자 선 / 시무룩 = 꾹 감은 > < 눈)"""
    x0, x1, y0, y1 = box
    p = im.load()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if p[x, y][3]:
                p[x, y] = skin
    w = x1 - x0 + 1
    r = y0 + (y1 - y0 + 1) * 3 // 5
    if not sad:
        a, b = (x0 + 1, x1 - 1) if w >= 5 else (x0, x1)
        for x in range(a, b + 1):
            p[x, r] = K
        return
    n = 2 if w <= 4 else 3           # > < 의 길이 (끝에서 꼭짓점까지)
    cx = (x0 + x1) // 2 - (n - 1) // 2 if side < 0 else (x0 + x1 + 1) // 2 + (n - 1) // 2
    for i in range(n):               # 왼눈 = ">" (꼭짓점이 안쪽), 오른눈 = "<"
        x = cx + i if side < 0 else cx - i
        for y in {r - (n - 1 - i), r + (n - 1 - i)}:
            p[x, y] = K


PAD_X, PAD_Y, UP = 2, 4, 3   # 들어 올린 팔이 들어갈 여유 (양옆 · 위) · 팔을 드는 높이


def frames(id):
    S = SPEC[id]
    src = Image.open(os.path.join(D, 'base', id + '_base.png')).convert('RGBA')
    W, H = src.width + PAD_X * 2, src.height + PAD_Y
    base = Image.new('RGBA', (W, H)); base.paste(src, (PAD_X, PAD_Y))
    sh = lambda b: (b[0] + PAD_X, b[1] + PAD_X, b[2] + PAD_Y, b[3] + PAD_Y)
    seed = (S['skin'][0] + PAD_X, S['skin'][1] + PAD_Y)
    body = body_mask(base, seed)
    skin = base.getpixel(seed)
    P = {k: part(base, sh(S[k]), body) for k in ('armL', 'armR', 'footL', 'footR')}
    out = []
    for f in range(8):
        im = base.copy()
        o = S.get('out', 1)
        if f in (1, 4, 7) and not S.get('noarm'): move(im, P['armL'], -o, -UP)
        if f in (2, 3, 7) and not S.get('noarm'): move(im, P['armR'], o, -UP)
        if f == 3: move(im, P['footL'], 0, -1, True)
        if f == 4: move(im, P['footR'], 0, -1, True)
        if f in (5, 6):
            shut(im, sh(S['eyeL']), skin, f == 5, -1); shut(im, sh(S['eyeR']), skin, f == 5, 1)
        out.append(im)
    sheet = Image.new('RGBA', (W * 8, H))
    for i, im in enumerate(out):
        sheet.paste(im, (i * W, 0))
    return sheet, W, H


def main():
    html_p = os.path.join(ROOT, 'index.html')
    html = open(html_p, encoding='utf-8').read()
    lines, prev = [], []
    for id in SPEC:
        sh, w, h = frames(id)
        sh.save(os.path.join(D, id + '_D.png'))
        buf = io.BytesIO(); sh.save(buf, 'PNG')
        lines.append(f'CHS.{id}.D={{"w":{w},"h":{h},"src":"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"}};')
        prev.append(sh.resize((sh.width * 6, sh.height * 6), Image.NEAREST))
    pv = Image.new('RGBA', (max(p.width for p in prev), sum(p.height + 12 for p in prev)), (40, 30, 70, 255))
    y = 0
    for p in prev:
        pv.paste(p, (0, y), p); y += p.height + 12
    pv.save(os.path.join(D, 'preview.png'))
    block = '/* @DANCE 리듬게임 캐릭터 (tools/make_dance.py 로 생성 · 8프레임: 기본 · 왼팔 · 오른팔 · 걷기1 · 걷기2 · 시무룩 · 깜빡임 · 만세) */\n' + '\n'.join(lines) + '\n/* @DANCE 끝 */\n'
    if '/* @DANCE ' in html:
        html = re.sub(r'/\* @DANCE 리듬게임.*?/\* @DANCE 끝 \*/\n', lambda m: block, html, flags=re.S)
    else:
        i = html.index('const CHS=')
        j = html.index('\n', i) + 1
        html = html[:j] + block + html[j:]
    open(html_p, 'w', encoding='utf-8').write(html)
    print('완료:', ', '.join(SPEC), '→ index.html · assets/dance/')


if __name__ == '__main__':
    main()
