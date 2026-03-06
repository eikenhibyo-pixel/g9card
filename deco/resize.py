"""
動物コーナー画像のトリミング・リサイズ・反転スクリプト
白余白をカット → 指定サイズに縮小 → うさぎを左右反転
犬は淡すぎるのでコントラスト・彩度を強化
"""
from PIL import Image, ImageChops, ImageEnhance
import os

SAMPLE_DIR = '../../sample/proto'

# (ファイル名, 出力名, 左右反転, max_px, bbox閾値, contrast, color)
# 白背景はカード背景(#FFFCF8)とほぼ同色なので変換不要。クロップ＋リサイズのみ
IMAGES = [
    ('bird.jpg',   'deco-tl-bird.png',   False, 85, 8,  1.0, 1.0, None),
    ('rabbit.jpg', 'deco-tr-rabbit.png', True,  50, 8,  1.0, 1.0, None),
    ('dog.jpg',    'deco-bl-dog.png',    False, 55, 25, 1.0, 1.0, 220),  # チェッカー除去+小さめ
    ('cat.jpg',    'deco-br-cat.png',    False, 60, 8,  1.0, 1.0, None),
]

def find_animal_bbox(img, threshold=20):
    """白でない画素の外接矩形を返す"""
    rgb = img.convert('RGB')
    white = Image.new('RGB', rgb.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, white)
    diff = diff.point(lambda x: 255 if x > threshold else 0)
    return diff.getbbox()

def remove_white_to_alpha(img, threshold):
    """白背景をアルファ透過に変換（RGBA出力）"""
    rgba = img.convert('RGBA')
    r, g, b, a = rgba.split()
    # 各チャンネルをリスト化
    rp, gp, bp = list(r.getdata()), list(g.getdata()), list(b.getdata())
    new_a = []
    for rv, gv, bv in zip(rp, gp, bp):
        whiteness = (rv + gv + bv) / 3.0
        alpha = int(min(255, max(0, (255.0 - whiteness) * (255.0 / threshold))))
        new_a.append(alpha)
    a.putdata(new_a)
    return Image.merge('RGBA', (r, g, b, a))

def hard_cutoff_alpha(img, cutoff=220):
    """whiteness > cutoff のピクセルを完全透過（チェッカーボード除去用）"""
    rgba = img.convert('RGBA')
    pixels = rgba.load()
    w, h = rgba.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if (r + g + b) / 3.0 > cutoff:
                pixels[x, y] = (r, g, b, 0)
    return rgba

def process(src, dst, flip, max_px, bbox_thresh, contrast, color, alpha_cutoff=None):
    img = Image.open(src).convert('RGB')
    bbox = find_animal_bbox(img, bbox_thresh)
    if bbox:
        pad = 4
        w, h = img.size
        bbox = (max(0, bbox[0]-pad), max(0, bbox[1]-pad),
                min(w, bbox[2]+pad), min(h, bbox[3]+pad))
        img = img.crop(bbox)
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)
    if color != 1.0:
        img = ImageEnhance.Color(img).enhance(color)
    if alpha_cutoff is not None:
        img = hard_cutoff_alpha(img, alpha_cutoff)
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    img.thumbnail((max_px, max_px), Image.LANCZOS)
    img.save(dst, 'PNG')
    print(f'  {os.path.basename(dst)}: {img.size}')

script_dir = os.path.dirname(os.path.abspath(__file__))
out_dir = script_dir  # deco/ 直下に直接出力

for src_name, dst_name, flip, max_px, bbox_thresh, contrast, color, *opts in IMAGES:
    src = os.path.join(script_dir, SAMPLE_DIR, src_name)
    dst = os.path.join(out_dir, dst_name)
    alpha_cutoff = opts[0] if opts else None
    process(src, dst, flip, max_px, bbox_thresh, contrast, color, alpha_cutoff)

print('完了。')
