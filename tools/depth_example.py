import cv2, numpy as np, onnxruntime as ort, subprocess, math
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 1080, 1920, 30
T0, T1 = 4.35, 9.3   # face-time span
sess = ort.InferenceSession('/home/claude/ref/human.onnx', providers=['CPUExecutionProvider'])
inp = sess.get_inputs()[0].name
def mask_of(rgb):
    x = cv2.resize(rgb, (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    x = x.transpose(2, 0, 1)[None].astype(np.float32)
    m = sess.run(None, {inp: x})[0][0, 0]
    m = (m - m.min()) / (m.max() - m.min() + 1e-6)
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
    return np.clip((m - 0.35) / 0.3, 0, 1)
def font(sz, wt=700, path='/home/claude/InstrumentSans.ttf'):
    f = ImageFont.truetype(path, sz)
    try: f.set_variation_by_axes([wt])
    except Exception: pass
    return f
SERIF = None
for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf']:
    try: SERIF = ImageFont.truetype(p, 150); break
    except Exception: pass
SAF = (242, 169, 59); WHITE = (255, 255, 255); AUB = (42, 21, 51)
# words (face time, text, line, style)
lines = [
    [(4.56, 'CLEAN', 'big'), (5.20, 'EATING', 'big')],
    [(5.68, 'is a big reason', 'small')],
    [(6.64, 'why people', 'small')],
    [(7.20, 'fall off.', 'serif')],
]
def draw_text(t):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    im2 = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(im2)
    # line 1: huge stacked behind head
    y = 330
    for (s, txt, st) in lines[0]:
        if t >= s:
            k = min(1, (t - s) / 0.18); sz = int(230 * (0.85 + 0.15 * k))
            f = font(sz, 800)
            col = WHITE if txt == 'CLEAN' else SAF
            d.text((W / 2, y + (1 - k) * 40), txt, font=f, fill=col + (int(255 * k),), anchor='mm')
        y += 215
    # lower lines appear later, in front of body area (drawn behind too, below chin)
    y2 = 1260
    for li in lines[1:]:
        for (s, txt, st) in li:
            if t >= s:
                k = min(1, (t - s) / 0.15)
                f = SERIF if st == 'serif' and SERIF else font(92, 700)
                col = SAF if st == 'serif' else WHITE
                d2.text((W / 2, y2 + (1 - k) * 30), txt, font=f, fill=col + (int(255 * k),), anchor='mm', stroke_width=6, stroke_fill=AUB + (int(200 * k),))
        y2 += 150 if li[0][2] != 'serif' else 170
    return im, im2
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(T0), '-i', '/home/claude/w13/g14_face.mp4', '-t', str(T1 - T0),
                        '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-ss', str(T0), '-t', str(T1 - T0), '-i', '/home/claude/w13/G14_48.wav', '-map', '0:v', '-map', '1:a',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '/home/claude/ref/depth_test.mp4'], stdin=subprocess.PIPE)
prev = None; i = 0
while True:
    b = dec.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    t = T0 + i / FPS
    # slow push-in
    z = 1 + 0.06 * (i / ((T1 - T0) * FPS))
    cw, ch = int(W / z), int(H / z); x0 = (W - cw) // 2; y0 = int((H - ch) * 0.3)
    fr = cv2.resize(fr[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LINEAR)
    m = mask_of(fr) if i % 2 == 0 or prev is None else prev
    m = m if prev is None else 0.6 * m + 0.4 * prev
    prev = m
    bg = (fr.astype(np.float32) * 0.72)  # dim background so text pops
    back, front = draw_text(t)
    txt = np.asarray(back).astype(np.float32)
    a = txt[..., 3:4] / 255.
    comp = bg * (1 - a) + txt[..., :3] * a
    mm = m[..., None]
    out = comp * (1 - mm) + fr.astype(np.float32) * mm
    ft = np.asarray(front).astype(np.float32); fa = ft[..., 3:4] / 255.
    out = out * (1 - fa) + ft[..., :3] * fa
    enc.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes()); i += 1
enc.stdin.close(); enc.wait(); print('frames', i)
