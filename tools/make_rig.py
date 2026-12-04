"""캐릭터 창 움직임(리깅) 시트 생성기

캐릭터 창에 쓰는 정면 원본(L, assets/chars/<id>_front.png 와 같은 그림)을 부위(발 · 몸통 · 팔)로 나눠
1~3도트씩만 움직여 프레임을 만든다. 도트를 돌리지 않고 옮기기만 해서 그림이 깨지지 않음.

  대기(0~15)  : 몸이 숨 쉬듯 1도트 오르내림 · 팔이 반 박자 늦게 따라옴 · 가끔 깜빡
  선택(16~31) : 오른손 흔들기(바깥쪽일수록 더 → 어깨 기준으로 도는 느낌) · 발 번갈아 콩콩 · 디딜 때 몸 눌림 · 깜빡
  반계쿵야는 꽃이 흔들흔들 (위쪽일수록 더 기울어짐)

실행:  python tools/make_rig.py            (모든 캐릭터)
       python tools/make_rig.py yk bk      (일부만)
출력:  assets/rig/<id>_rig.png  (32프레임 가로 시트, 프레임 크기 = 원본 폭 x (원본 높이 + 2))
       assets/rig/preview.html  (브라우저로 열면 대기 · 선택 움직임 재생)

원본 그림을 고치면 SPEC 의 씨앗 좌표(팔 · 발 안쪽 한 점)와 눈 상자를 같이 확인할 것.
"""
import os, sys, base64, io
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.join(ROOT, 'assets', 'chars')
OUT = os.path.join(ROOT, 'assets', 'rig')
N8 = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]

# 팔·발 = 안쪽 한 점(씨앗) + 찾을 줄 범위 · eyes = 눈 상자 (x0, x1, y0, y1) + 감은 눈 줄 · skin = 얼굴색 · line = 감은 눈 색
# arm_fix = 손 옆 잔 점 주변 외곽선까지 손과 같이 움직이고, 손을 들 때(어깨 기준 회전) 바깥쪽에 생기는 외곽선 틈을 외곽선 색으로 메움 (반계)
# foot_lift = 콩콩 때 발을 드는 높이 (기본 2 · 발이 짧으면 1: 몸통 뒤로 다 가려지지 않게 · 주먹밥)
# arm_x = 팔을 찾을 x 범위 (원본에서 팔과 몸 사이 외곽선이 끊겨 있으면 몸까지 번지지 않게) · feet_front = 발을 몸통 앞에 그림 (발이 몸 아래에 매달린 모양이면: 들거나 몸이 내려가도 발 모양 유지 · 주먹밥)
# flower = 꽃 흔들기: box 안의 꽃(분홍 꽃잎 · 가운데 · 꽃 외곽선)만 떼어 흔들고, 꽃 아래는 몸이 좌우 대칭이라 mirror 기준으로 반대쪽을 뒤집어 채움 (반계 껍질)
SPEC = {
    'yk': dict(name='양파쿵야', arms=[(2, 51), (48, 51)], arm_rows=(46, 57), feet=[(17, 61), (30, 61)], foot_rows=(58, 64),
               eyes=[(7, 20, 27, 41), (29, 43, 27, 41)], mid=35, skin=(255, 255, 217), line=(0, 32, 50)),
    'jm': dict(name='주먹밥쿵야', arms=[(7, 54), (45, 54)], arm_rows=(48, 58), arm_x=[(0, 12), (41, 53)], feet=[(21, 61), (32, 61)], foot_rows=(60, 64),
               eyes=[(15, 22, 35, 40), (33, 40, 35, 40)], mid=37, skin=(255, 255, 251), line=(0, 0, 0), foot_lift=1),
    'sk': dict(name='샐러리쿵야', arms=[(28, 41), (68, 41)], arm_rows=(37, 43), feet=[(41, 48), (54, 48)], foot_rows=(46, 51),
               eyes=[(32, 43, 17, 30), (52, 64, 17, 30)], mid=25, skin=(254, 240, 241), line=(0, 0, 0)),
    'mk': dict(name='무시쿵야', arms=[(2, 45), (39, 45)], arm_rows=(42, 49), feet=[(16, 54), (25, 54)], foot_rows=(52, 56),
               eyes=[(7, 16, 28, 36), (26, 35, 28, 36)], mid=32, skin=(244, 247, 221), line=(0, 0, 0)),
    'bk': dict(name='반계쿵야', arms=[(4, 46), (44, 46)], arm_rows=(42, 51), feet=[(20, 55), (29, 55)], foot_rows=(53, 57),
               eyes=[(9, 21, 25, 33), (29, 42, 25, 33)], mid=30, skin=(255, 244, 84), line=(0, 0, 0),
               flower=dict(box=(30, 47, 2, 16), pivot=16, mirror=25), arm_fix=True),
}


class Rig:
    def __init__(self, cid, s):
        self.s = s
        self.src = Image.open(os.path.join(SRC, f'{cid}_front.png')).convert('RGBA')
        self.W, self.H = self.src.size
        P = self.P = self.src.load()
        self.dark = lambda c: c[3] > 128 and sum(c[:3]) < 150
        self.opq = lambda c: c[3] > 128
        ax = s.get('arm_x', [(0, 9999), (0, 9999)])
        parts = [self.part(sd, *s['arm_rows'], xl) for sd, xl in zip(s['arms'], ax)] + [self.part(sd, *s['foot_rows']) for sd in s['feet']]
        used = set().union(*[a | b for a, b in parts])
        inner = {(x, y) for y in range(self.H) for x in range(self.W) if self.opq(P[x, y]) and not self.dark(P[x, y]) and (x, y) not in used}
        # 외곽선 바깥에 떨어진 작은 밝은 점(원본 그림의 잔 도트): 바로 옆 팔·발에 붙여 같이 움직임 (몸통에 혼자 남아 튀어나오지 않게)
        stray = {q for c in self.components(inner) if len(c) <= 3 for q in c}   # 3픽셀 이하 작은 점만 (분리된 큰 덩어리 = 몸통 일부)
        groups = [i | r for i, r in parts]
        body = {(x, y) for y in range(self.H) for x in range(self.W) if self.opq(P[x, y])}
        fix = s.get('arm_fix')
        if not fix:   # 경계 외곽선은 몸통도 가짐 → 팔·발을 들어도 몸통 선이 안 끊김
            for i, r in parts: body -= i | {q for q in r if not any((q[0] + dx, q[1] + dy) in inner for dx, dy in N8)}
        for q in stray:
            for gi, gset in enumerate(groups):
                if any((q[0] + dx, q[1] + dy) in gset for dx, dy in N8):
                    groups[gi] = gset | {q}; body.discard(q); inner.discard(q); break
        if fix:   # 잔 점을 손에 붙인 뒤 공유 외곽선 계산 → 잔 점 옆 외곽선도 손 몫 (손을 들어도 검은 점이 남지 않음)
            for (i, r), g in zip(parts, groups): body -= (g - r) | {q for q in r if not any((q[0] + dx, q[1] + dy) in inner for dx, dy in N8)}
        self.armIn = [parts[0][0], parts[1][0]]   # 팔 안쪽 (외곽선 틈 메우기용)
        lay = lambda pix: {q: P[q] for q in pix}
        self.body = lay(body)
        self.armL, self.armR, self.footL, self.footR = [lay(g) for g in groups]
        self.flower = self.flower_part() if s.get('flower') else None

    def components(self, pts):
        """4방향으로 이어진 덩어리들"""
        left, out = set(pts), []
        while left:
            st, comp = [next(iter(left))], set()
            while st:
                q = st.pop()
                if q in comp or q not in left: continue
                comp.add(q); st += [(q[0] + 1, q[1]), (q[0] - 1, q[1]), (q[0], q[1] + 1), (q[0], q[1] - 1)]
            left -= comp; out.append(comp)
        return out

    def flower_part(self):
        """꽃 = 상자 안 분홍 꽃잎에서 시작해 (어두운 외곽선을 넘지 않고) 퍼진 꽃잎 · 가운데 + 그 둘레 외곽선.
           꽃 아래 바탕 = mirror 기준 반대쪽 도트 (대칭 몸의 껍질 · 외곽선을 그대로 복원)"""
        f = self.s['flower']; x0, x1, y0, y1 = f['box']; P = self.P
        pink = lambda c: c[3] > 128 and c[0] > 200 and c[1] < 140 and c[2] > 150
        seeds = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if pink(P[x, y])]
        inner, st = set(), list(seeds)
        while st:   # 꽃잎 · 가운데(갈색 · 노랑): 분홍에 둘러싸인 비어둡지 않은 도트
            x, y = st.pop()
            if (x, y) in inner or not (x0 <= x <= x1 and y0 <= y <= y1): continue
            c = P[x, y]
            if not self.opq(c) or self.dark(c): continue
            if not pink(c) and not any(pink(P[x + dx, y + dy]) for dx, dy in N8 if x0 <= x + dx <= x1 and y0 <= y + dy <= y1): continue
            inner.add((x, y)); st += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        rim = {(x + dx, y + dy) for x, y in inner for dx, dy in N8 if x0 <= x + dx <= x1 and y0 <= y + dy <= y1 and self.dark(P[x + dx, y + dy])}
        pix = inner | rim
        m = f['mirror']
        under = {}
        for x, y in pix:
            mx = 2 * m - x
            under[(x, y)] = P[mx, y] if 0 <= mx < self.W else (0, 0, 0, 0)
        return dict(lay={q: P[q] for q in pix}, under=under)

    def part(self, seed, y0, y1, xl=(0, 9999)):
        """씨앗에서 외곽선을 넘지 않고 퍼진 안쪽 + 그 둘레 외곽선"""
        st, inner = [seed], set()
        while st:
            x, y = st.pop()
            if (x, y) in inner or not (0 <= x < self.W and y0 <= y <= y1 and xl[0] <= x <= xl[1]): continue
            c = self.P[x, y]
            if not self.opq(c) or self.dark(c): continue
            inner.add((x, y)); st += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        if not inner: raise SystemExit(f'씨앗 {seed} 가 비었음: SPEC 좌표 확인')
        rim = {(x + dx, y + dy) for x, y in inner for dx, dy in N8
               if 0 <= x + dx < self.W and 0 <= y + dy < self.H and self.dark(self.P[x + dx, y + dy])}
        return inner, rim

    def render(self, by=0, aL=0, aR=0, fL=0, fR=0, blink=False, fl=0):
        W, H, s = self.W, self.H, self.s
        im = Image.new('RGBA', (W, H + 2)); q = im.load()

        def put(lay, dy=0, arm=0, side=0):
            if arm:
                xs = [x for x, _ in lay]; x0, x1 = min(xs), max(xs)
            for (x, y), c in lay.items():
                yy = y + dy
                if arm:
                    u = (x1 - x) / max(1, x1 - x0) if side < 0 else (x - x0) / max(1, x1 - x0)   # 바깥 끝 = 1
                    yy -= round(arm * (.35 + .65 * u))
                if -1 <= yy <= H: q[x, yy + 1] = c

        front = s.get('feet_front')
        if not front: put(self.footL, -fL); put(self.footR, -fR)
        put(self.body, by)
        if front: put(self.footL, -fL); put(self.footR, -fR)
        if fl and self.flower:   # 꽃 흔들기: 꽃 자리를 반대쪽 껍질로 덮고(대칭 복원) 그 위에 꽃을 줄마다 옆으로 (위쪽일수록 많이)
            F = self.flower; top, pv = s['flower']['box'][2], s['flower']['pivot']
            for (x, y), c in F['under'].items():
                if -1 <= y + by <= H: q[x, y + by + 1] = c
            for (x, y), c in F['lay'].items():
                xx = x + round(fl * max(0, pv - y) / (pv - top))
                if 0 <= xx < W and -1 <= y + by <= H: q[xx, y + by + 1] = c
        put(self.armL, by, aL, -1); put(self.armR, by, aR, 1)
        if s.get('arm_fix'):   # 회전처럼 든 손: 옮긴 손 안쪽 도트 옆이 비면(외곽선 틈) 외곽선 색으로 메움
            for lay, ins, a, side in ((self.armL, self.armIn[0], aL, -1), (self.armR, self.armIn[1], aR, 1)):
                if not a: continue
                xs = [x for x, _ in lay]; x0, x1 = min(xs), max(xs)
                for x, y in ins:
                    u = (x1 - x) / max(1, x1 - x0) if side < 0 else (x - x0) / max(1, x1 - x0)
                    yy = y + by - round(a * (.35 + .65 * u)) + 1
                    for dx, dy in N8:
                        nx, ny = x + dx, yy + dy
                        if 0 <= nx < W and 0 <= ny < H + 2 and q[nx, ny][3] == 0: q[nx, ny] = (0, 0, 0, 255)
        # 몸 안쪽 1픽셀 구멍 메우기: 팔·발을 옮기면서 생긴 빈 칸 중 (원본에서 칠해져 있던 자리이고) 상하좌우 3곳 이상이 막힌 칸 → 옆의 밝은 색(외곽선 아닌 색)으로
        holes = [(x, y) for y in range(1, H + 1) for x in range(1, W - 1) if q[x, y][3] == 0 and 0 <= y - 1 - by < H and self.opq(self.P[x, y - 1 - by]) and sum(q[x + dx, y + dy][3] > 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 3]
        for x, y in holes:
            nb = [q[x + dx, y + dy] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if q[x + dx, y + dy][3] > 0]
            lite = [c for c in nb if sum(c[:3]) >= 150]
            q[x, y] = lite[0] if lite else nb[0]
        if blink:
            skin = s['skin'] + (255,); line = s['line'] + (255,)
            for x0, x1, y0, y1 in s['eyes']:
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        c = self.P[x, y]
                        if self.opq(c) and c[:3] != s['skin']: q[x, y + by + 1] = skin
                cx, hw = (x0 + x1) / 2, (x1 - x0) / 2
                for x in range(x0 + 1, x1):   # 감은 눈: 아래로 둥근 곡선(︶) 두 줄 두께
                    d = abs(x - cx) / hw
                    yy = s['mid'] + round(2 - 2 * d * d) + by + 1
                    q[x, yy] = line; q[x, yy + 1] = line
        return im

    def frames(self):
        flower = bool(self.s.get('flower'))
        FL = [0, 1, 1, 1, 0, -1, -1, -1]   # 꽃: 흔들흔들
        idle = []
        for i in range(16):
            b = 1 if (i // 4) % 2 else 0; a = 1 if ((i + 2) // 4) % 2 == 0 else 0
            idle.append(self.render(by=b, aL=a, aR=a, blink=i in (13, 14), fl=FL[(i // 2) % 8] if flower else 0))
        WAVE = [0, 2, 3, 3, 2, 3, 3, 2, 0, 0, 0, 0, 0, 0, 0, 0]
        sel = []
        for i in range(16):
            st = (i // 2) % 4
            fh = self.s.get('foot_lift', 2)
            sel.append(self.render(by=1 if st in (1, 3) else 0, aL=1 if st == 2 else 0, aR=WAVE[i], fL=fh if st == 0 else 0, fR=fh if st == 2 else 0,
                                   blink=i == 11, fl=(2 if FL[i % 8] > 0 else -2 if FL[i % 8] < 0 else 0) if flower else 0))
        return idle + sel


def main(ids):
    os.makedirs(OUT, exist_ok=True)
    prev = []
    for cid in ids:
        r = Rig(cid, SPEC[cid]); fr = r.frames(); w, h = fr[0].size
        sheet = Image.new('RGBA', (w * len(fr), h))
        for i, f in enumerate(fr): sheet.paste(f, (i * w, 0))
        p = os.path.join(OUT, f'{cid}_rig.png'); sheet.save(p)
        b = io.BytesIO(); sheet.save(b, 'PNG'); prev.append((cid, SPEC[cid]['name'], w, h, 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()))
        print(f'  ✔ {cid} ({SPEC[cid]["name"]}) {w}x{h} x {len(fr)}프레임 → {os.path.relpath(p, ROOT)}')
    rows = ''.join(f'<figure><canvas data-src="{src}" data-w="{w}" data-h="{h}" data-o="0"></canvas><canvas data-src="{src}" data-w="{w}" data-h="{h}" data-o="16" class="on"></canvas><figcaption>{nm} · 대기 / 선택</figcaption></figure>' for _, nm, w, h, src in prev)
    html = ('<!doctype html><meta charset="utf-8"><title>캐릭터 창 움직임 미리보기</title><style>body{margin:0;background:#0a8fc6;font:15px "Malgun Gothic",sans-serif;color:#fff;display:flex;flex-wrap:wrap;gap:24px;padding:24px}'
            'figure{margin:0;text-align:center}canvas{image-rendering:pixelated;background:#0a6e9c;border:3px solid #000;margin:0 4px}canvas.on{background:#064f75;outline:3px solid #fff419}</style>' + rows +
            '<script>const K=4;let f=0;const C=[...document.querySelectorAll("canvas")].map(c=>{const im=new Image();im.src=c.dataset.src;const w=+c.dataset.w,h=+c.dataset.h;c.width=w*K;c.height=h*K;const g=c.getContext("2d");g.imageSmoothingEnabled=false;return{im,g,w,h,o:+c.dataset.o};});'
            'setInterval(()=>{f=(f+1)%16;for(const c of C){if(!c.im.complete)continue;c.g.clearRect(0,0,c.w*K,c.h*K);c.g.drawImage(c.im,(c.o+f)*c.w,0,c.w,c.h,0,0,c.w*K,c.h*K);}},120);</script>')
    open(os.path.join(OUT, 'preview.html'), 'w', encoding='utf-8').write(html)


if __name__ == '__main__':
    main(sys.argv[1:] or list(SPEC))
