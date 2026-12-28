#!/usr/bin/env python3
"""在 photos/ 底下的車輛照片打上「車輛寶庫 MOTOCAR」浮水印。

已處理過的檔案記在 photos/.watermarked.json（檔名 → 檔案大小），
重複執行不會重複疊加。新上架的車照片放進 photos/<id>/ 之後再跑一次即可：

    python3 tools/watermark.py
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'photos')
MANIFEST = os.path.join(ROOT, '.watermarked.json')
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
CENTER = '車輛寶庫 MOTOCAR'
CORNER = '車輛寶庫 MOTOCAR｜LINE @381zscej'


def font(size):
    try:
        return ImageFont.truetype(FONT, size, index=2)  # Noto Sans CJK TC
    except OSError:
        return ImageFont.load_default()


def mark(path):
    im = Image.open(path)
    exif = im.info.get('exif')
    icc = im.info.get('icc_profile')
    im = im.convert('RGB')
    w, h = im.size
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # 中央淡淡的大字，裁不掉
    f = font(max(14, int(w * 0.085)))
    box = d.textbbox((0, 0), CENTER, font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    x, y = (w - tw) // 2 - box[0], (h - th) // 2 - box[1]
    d.text((x + 2, y + 2), CENTER, font=f, fill=(0, 0, 0, 40))
    d.text((x, y), CENTER, font=f, fill=(255, 255, 255, 70))

    # 右下角清楚的店名＋LINE
    f2 = font(max(10, int(w * 0.032)))
    box = d.textbbox((0, 0), CORNER, font=f2)
    tw, th = box[2] - box[0], box[3] - box[1]
    pad = max(6, int(w * 0.02))
    x, y = w - tw - pad - box[0], h - th - pad - box[1]
    d.rounded_rectangle((x + box[0] - pad // 2, y + box[1] - pad // 3,
                         x + box[2] + pad // 2, y + box[3] + pad // 3),
                        radius=pad // 2, fill=(0, 0, 0, 110))
    d.text((x, y), CORNER, font=f2, fill=(255, 255, 255, 230))

    out = Image.alpha_composite(im.convert('RGBA'), layer).convert('RGB')
    kw = {'quality': 82}
    if icc:
        kw['icc_profile'] = icc
    if exif:
        kw['exif'] = exif
    out.save(path, **kw)


def main():
    done = {}
    if os.path.exists(MANIFEST):
        done = json.load(open(MANIFEST))
    n = 0
    for dp, _, fs in os.walk(ROOT):
        for fn in sorted(fs):
            if not fn.lower().endswith('.jpg') or fn == 't.jpg':
                continue  # 縮圖由 build.py 從已加浮水印的 1.jpg 產生
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, ROOT)
            if rel.startswith('sold' + os.sep) and rel not in done:
                done[rel] = os.path.getsize(p)  # 已售縮圖取自已加浮水印的照片
                continue
            if rel in done and done[rel] == os.path.getsize(p):
                continue
            mark(p)
            done[rel] = os.path.getsize(p)
            n += 1
    # 移除已經不存在的檔案
    done = {k: v for k, v in done.items() if os.path.exists(os.path.join(ROOT, k)) and not k.endswith('t.jpg')}
    json.dump(done, open(MANIFEST, 'w'), ensure_ascii=False, indent=0, sort_keys=True)
    print(f'watermarked {n} file(s)')


if __name__ == '__main__':
    if len(sys.argv) > 1:  # 只處理單張（預覽用）
        mark(sys.argv[1])
    else:
        main()
