"""쿵야 M 애니메이션 생성기

assets/anim/base/<id>_base.png (기본 프레임 1장, 1배 크기)를 읽어서
양파쿵야 M 규칙대로 6프레임 시트를 만든다.

  (양파쿵야는 base/yk_q.png = 게임 속 수작업 Q 시트에서 그대로 뽑음)
  0 기본 · 1 왼손 흔들기 · 2 오른손 흔들기 · 3 걷기1 · 4 걷기2 · 5 놀람
  손: 손 상자를 1도트 위로 / 걷기: 한쪽 발 상자 1도트 위로 + 반대쪽 손 1도트 위로 / 놀람: 웃는 입 → 작게 벌린 입

실행:  python tools/make_anim.py            (모든 캐릭터)
       python tools/make_anim.py sk mk      (일부만)
출력:  assets/anim/<id>_M.png (6프레임 시트)
       assets/anim/guide/<id>_guide.png (움직이는 영역 표시)

기본 프레임을 고칠 때 손 · 발 · 입 위치나 그림 크기가 바뀌면 아래 SPEC 좌표도 같이 고쳐야 한다.
"""
import os, sys
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'anim')
BASE = os.path.join(ROOT, 'base')
GUIDE = os.path.join(ROOT, 'guide')
T = (0, 0, 0, 0)
K = (0, 0, 0, 255)
RED = (255, 0, 0, 255)       # 놀람 입속 색 (양파쿵야 M 과 같은 색)

# 좌표는 기본 프레임(1배) 기준.  손 · 발 = (x 시작, x 끝, y 시작, y 끝) 끝 포함 / 입 = (웃는 입 왼쪽 끝 x, 오른쪽 끝 x, 입 윗줄 y)
SPEC = {
    # 쪼꼬미(1배) 기준. jm · mk · bk 는 아랫부분(팔 3줄 · 발 2줄) 모양이 양파쿵야 Q 와 같아서 같은 규칙
    'jm': dict(name='주먹밥쿵야', size=(15, 16), handL=(0, 2, 11, 13), handR=(12, 14, 11, 13), footL=(4, 7, 14, 15), footR=(8, 10, 14, 15), mouth=(6, 8, 8), skin=(7, 8)),
    'sk': dict(name='샐러리쿵야', size=(27, 16), handL=(7, 8, 11, 13), handR=(18, 19, 11, 13), footL=(10, 13, 14, 15), footR=(14, 16, 14, 15), mouth=(12, 14, 10)),
    'mk': dict(name='무시쿵야', size=(15, 17), handL=(0, 2, 12, 14), handR=(12, 14, 12, 14), footL=(4, 7, 15, 16), footR=(8, 10, 15, 16), mouth=(6, 8, 10), skin=(7, 10)),
    'bk': dict(name='반계쿵야', size=(15, 17), handL=(0, 2, 12, 14), handR=(12, 14, 12, 14), footL=(4, 7, 15, 16), footR=(8, 10, 15, 16), mouth=(6, 8, 8), skin=(7, 8)),
}


def lift(im, box):
    """상자 안 픽셀을 투명한 칸까지 그대로 1도트 위로 올림 (바로 위 줄을 덮고, 맨 아랫줄은 비움)
    → 양파쿵야 Q(수작업)처럼 들린 손 · 발 아래 외곽선이 한 줄 따라 올라감"""
    x0, x1, y0, y1 = box
    p = im.load()
    src = {(x, y): p[x, y] for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}
    for x in range(x0, x1 + 1):
        p[x, y1] = T
    for (x, y), c in src.items():
        p[x, y - 1] = c


def surprised(im, mouth, skin_at=None):
    """웃는 입(어두운 도트)을 지우고 같은 자리에 작게 벌린 입"""
    xl, xr, r = mouth
    p = im.load()
    skin = p[skin_at or (xl - 1, r)]
    for y in (r, r + 1):
        for x in range(xl, xr + 1):
            if p[x, y][3] and sum(p[x, y][:3]) < 120:
                p[x, y] = skin
    c = (xl + xr) // 2
    if (xr - xl) % 2:            # 입 너비가 짝수 → 4칸 입 ( KK / KRRK )
        p[c, r] = K; p[c + 1, r] = K
        p[c - 1, r + 1] = K; p[c, r + 1] = RED; p[c + 1, r + 1] = RED; p[c + 2, r + 1] = K
    else:                        # 홀수 → 가운데 맞춘 3칸 입 ( K / KRK )
        p[c, r] = K
        p[c - 1, r + 1] = K; p[c, r + 1] = RED; p[c + 1, r + 1] = K


def frames(base, s):
    f = [base.copy() for _ in range(6)]
    lift(f[1], s['handL'])
    lift(f[2], s['handR'])
    lift(f[3], s['handR']); lift(f[3], s['footL'])
    lift(f[4], s['handL']); lift(f[4], s['footR'])
    surprised(f[5], s['mouth'], s.get('skin'))
    return f


def check(cid, im, s):
    """고친 기본 프레임이 규칙을 지키는지 확인 (크기 · 반투명)"""
    ok = True
    if im.size != s['size']:
        print(f'  ! {cid}: 크기가 {im.size} 입니다 (예상 {s["size"]}). 크기를 바꿨다면 SPEC 의 size 와 좌표도 고쳐 주세요.')
        ok = False
    semi = sum(1 for a in im.getchannel('A').tobytes() if 0 < a < 255)
    if semi:
        print(f'  ! {cid}: 반투명 픽셀 {semi}개 → 완전 투명/불투명으로 바꿔 주세요 (지금은 불투명으로 처리).')
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                c = px[x, y]
                if 0 < c[3] < 255:
                    px[x, y] = c[:3] + ((255 if c[3] >= 128 else 0),)
    return ok


def guide(im, s, path, k=12):
    """움직이는 영역 표시: 손 = 파랑 · 발 = 초록 · 입 = 빨강, 5칸마다 굵은 격자"""
    b = Image.new('RGBA', im.size, (74, 134, 176, 255)); b.alpha_composite(im)
    b = b.resize((im.width * k, im.height * k), Image.NEAREST)
    d = ImageDraw.Draw(b)
    for x in range(im.width + 1):
        d.line([(x * k, 0), (x * k, b.height)], fill=(0, 0, 0, 70) if x % 5 else (255, 255, 255, 140))
    for y in range(im.height + 1):
        d.line([(0, y * k), (b.width, y * k)], fill=(0, 0, 0, 70) if y % 5 else (255, 255, 255, 140))
    for key, col in (('handL', (40, 120, 255)), ('handR', (40, 120, 255)), ('footL', (40, 220, 90)), ('footR', (40, 220, 90))):
        x0, x1, y0, y1 = s[key]
        d.rectangle([x0 * k, y0 * k, (x1 + 1) * k - 1, (y1 + 1) * k - 1], outline=col + (255,), width=3)
    xl, xr, r = s['mouth']
    d.rectangle([xl * k, r * k, (xr + 1) * k - 1, (r + 2) * k - 1], outline=(255, 50, 60, 255), width=3)
    b.save(path)


def yk_from_q():
    """양파쿵야는 게임에 들어 있는 수작업 Q 시트(7프레임)를 그대로 씀: 0~4 + 6(놀람). 5번은 기본과 같은 프레임이라 뺌"""
    src = os.path.join(BASE, 'yk_q.png')
    if not os.path.exists(src):
        print(f'  - yk: {src} 없음, 건너뜀'); return
    q = Image.open(src).convert('RGBA'); w, h = 15, q.height
    sheet = Image.new('RGBA', (w * 6, h))
    for i, f in enumerate((0, 1, 2, 3, 4, 6)):
        sheet.paste(q.crop((f * w, 0, f * w + w, h)), (i * w, 0))
    sheet.save(os.path.join(ROOT, 'yk_M.png'))
    print(f'  ✔ yk (양파쿵야) 수작업 Q → yk_M.png ({w * 6}x{h})')


def main(ids):
    for cid in ids:
        if cid == 'yk':
            yk_from_q(); continue
        s = SPEC[cid]
        src = os.path.join(BASE, f'{cid}_base.png')
        if not os.path.exists(src):
            print(f'  - {cid}: {src} 없음, 건너뜀'); continue
        base = Image.open(src).convert('RGBA')
        check(cid, base, s)
        fr = frames(base, s)
        w, h = base.size
        sheet = Image.new('RGBA', (w * 6, h))
        for i, f in enumerate(fr):
            sheet.paste(f, (i * w, 0))
        sheet.save(os.path.join(ROOT, f'{cid}_M.png'))
        os.makedirs(GUIDE, exist_ok=True)
        guide(base, s, os.path.join(GUIDE, f'{cid}_guide.png'))
        print(f'  ✔ {cid} ({s["name"]}) {w}x{h} → {cid}_M.png ({w * 6}x{h})')


if __name__ == '__main__':
    main(sys.argv[1:] or ['yk'] + list(SPEC))
