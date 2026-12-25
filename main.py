"""Grandpa naps through his surprise party.

A pure-standard-library rasterizer paints the whole scene into a
1024x1024 RGB buffer and encodes it as a PNG with zlib + struct.
No third-party imaging package is involved at any point.
"""

import math
import os
import struct
import zlib

W = H = 1024
INK = (43, 32, 48)


class Canvas:
    def __init__(self, width, height, backdrop):
        self.width = width
        self.height = height
        self.pixels = bytearray(backdrop * (width * height))

    def put(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            at = (y * self.width + x) * 3
            self.pixels[at:at + 3] = bytes(colour)

    def blend(self, x, y, colour, alpha):
        if 0 <= x < self.width and 0 <= y < self.height:
            at = (y * self.width + x) * 3
            for i in range(3):
                self.pixels[at + i] = int(
                    self.pixels[at + i] * (1 - alpha) + colour[i] * alpha)

    def box(self, x0, y0, x1, y1, colour):
        for y in range(max(0, y0), min(self.height, y1)):
            row = y * self.width * 3
            for x in range(max(0, x0), min(self.width, x1)):
                at = row + x * 3
                self.pixels[at:at + 3] = bytes(colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            span = 1.0 - ((y - cy) / ry) ** 2
            if span < 0:
                continue
            half = rx * math.sqrt(span)
            for x in range(int(cx - half), int(cx + half) + 1):
                self.put(x, y, colour)

    def disc(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def ring(self, cx, cy, rx, ry, thick, colour):
        steps = max(48, int(2 * math.pi * max(rx, ry)))
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            self.disc(cx + rx * math.cos(a), cy + ry * math.sin(a),
                      thick, colour)

    def polygon(self, points, colour):
        top = int(min(p[1] for p in points))
        bottom = int(max(p[1] for p in points))
        edges = list(zip(points, points[1:] + points[:1]))
        for y in range(top, bottom + 1):
            crossings = []
            for (ax, ay), (bx, by) in edges:
                if (ay <= y < by) or (by <= y < ay):
                    crossings.append(ax + (y - ay) * (bx - ax) / (by - ay))
            crossings.sort()
            for i in range(0, len(crossings) - 1, 2):
                for x in range(int(crossings[i]), int(crossings[i + 1]) + 1):
                    self.put(x, y, colour)

    def stroke(self, points, thick, colour):
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            length = max(abs(bx - ax), abs(by - ay), 1)
            for i in range(int(length) + 1):
                t = i / length
                self.disc(ax + (bx - ax) * t, ay + (by - ay) * t,
                          thick, colour)

    def outline_ellipse(self, cx, cy, rx, ry, colour, thick=5):
        self.ring(cx, cy, rx, ry, thick, colour)


def balloon(c, cx, cy, colour, string_to):
    c.ellipse(cx, cy, 58, 72, colour)
    c.ellipse(cx - 20, cy - 26, 16, 26, (255, 255, 255))
    c.polygon([(cx - 10, cy + 70), (cx + 10, cy + 70), (cx, cy + 88)], colour)
    sway = [(cx, cy + 88), (cx - 18, cy + 150), (cx + 14, cy + 215),
            string_to]
    c.stroke(sway, 2, (90, 70, 90))


def party_hat(c, cx, cy, tilt, colour, dot):
    tip = (cx + tilt, cy - 118)
    c.polygon([(cx - 46, cy), (cx + 46, cy), tip], colour)
    c.stroke([(cx - 46, cy), (cx + 46, cy)], 6, dot)
    for fx, fy in ((-16, -34), (10, -58), (-2, -84)):
        c.disc(cx + fx + tilt * (-fy) / 118, cy + fy, 9, dot)
    c.disc(tip[0], tip[1], 16, dot)


def face(c, cx, cy, skin, hair, mood):
    c.ellipse(cx, cy, 62, 70, skin)
    c.ring(cx, cy, 62, 70, 4, INK)
    if mood == "shush":
        c.ellipse(cx, cy - 46, 64, 34, hair)
        c.box(cx - 64, cy - 52, cx + 64, cy - 30, skin)
        c.ellipse(cx, cy - 58, 66, 30, hair)
        for dx in (-26, 26):
            c.disc(cx + dx, cy - 6, 7, INK)
            c.stroke([(cx + dx - 14, cy - 26), (cx + dx + 14, cy - 30)],
                     4, INK)
        c.ellipse(cx, cy + 34, 13, 17, (120, 50, 55))
        c.ring(cx, cy + 34, 13, 17, 3, INK)
    elif mood == "gasp":
        c.ellipse(cx, cy - 52, 60, 30, hair)
        for dx in (-25, 25):
            c.ellipse(cx + dx, cy - 8, 13, 16, (255, 255, 255))
            c.disc(cx + dx, cy - 4, 6, INK)
            c.stroke([(cx + dx - 15, cy - 34), (cx + dx + 15, cy - 38)],
                     5, INK)
        c.ellipse(cx, cy + 36, 17, 22, (110, 45, 50))
        c.ellipse(cx, cy + 46, 10, 8, (225, 120, 130))
    else:  # giggle
        c.ellipse(cx, cy - 50, 58, 32, hair)
        for dx in (-24, 24):
            c.stroke([(cx + dx - 13, cy - 4), (cx + dx, cy - 14),
                      (cx + dx + 13, cy - 4)], 5, INK)
        c.stroke([(cx - 22, cy + 28), (cx, cy + 44), (cx + 22, cy + 28)],
                 6, (140, 60, 60))
    c.ellipse(cx - 40, cy + 22, 13, 8, (244, 160, 150))
    c.ellipse(cx + 40, cy + 22, 13, 8, (244, 160, 150))


def draw_scene():
    c = Canvas(W, H, (255, 232, 196))
    # wall shading and floor boards
    for y in range(H):
        if y > 760:
            shade = (196 - (y - 760) // 6, 132 - (y - 760) // 8, 88)
        else:
            shade = (255 - y // 14, 232 - y // 16, 196 - y // 22)
        c.box(0, y, W, y + 1, shade)
    for x in range(0, W, 128):
        c.stroke([(x, 768), (x - 70, H)], 3, (160, 104, 66))
    c.box(0, 752, W, 770, (150, 96, 60))
    # rug under the chair
    c.ellipse(512, 918, 392, 88, (178, 62, 84))
    c.ellipse(512, 918, 330, 66, (214, 96, 104))
    c.ellipse(512, 918, 252, 46, (240, 150, 120))

    # bunting across the top, two sagging strings
    flag_colours = [(232, 84, 96), (250, 190, 70), (84, 176, 190),
                    (140, 200, 110), (170, 120, 220)]
    for row, (y0, sag) in enumerate(((36, 96), (118, 74))):
        points = []
        for i in range(41):
            x = i * W / 40
            y = y0 + sag * math.sin(math.pi * i / 40)
            points.append((x, y))
        c.stroke(points, 3, (110, 80, 70))
        for i in range(9):
            fx = 56 + i * 114 + row * 40
            fy = y0 + sag * math.sin(math.pi * fx / W)
            c.polygon([(fx - 34, fy), (fx + 34, fy), (fx, fy + 78)],
                      flag_colours[(i + row * 2) % len(flag_colours)])

    # balloons bunched in both corners
    balloon(c, 92, 300, (232, 84, 96), (150, 560))
    balloon(c, 178, 238, (250, 190, 70), (172, 540))
    balloon(c, 66, 452, (84, 176, 190), (140, 590))
    balloon(c, 932, 300, (140, 200, 110), (874, 560))
    balloon(c, 846, 232, (170, 120, 220), (852, 540))
    balloon(c, 960, 452, (250, 140, 90), (884, 590))

    # frozen confetti everywhere except over grandpa's face
    confetti = [(232, 84, 96), (250, 190, 70), (84, 176, 190),
                (140, 200, 110), (255, 120, 170)]
    seed = 1234567
    for i in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = 120 + seed % 620
        if 400 < x < 630 and 250 < y < 560:
            continue
        c.box(x, y, x + 13, y + 6, confetti[i % len(confetti)])

    # ---- the armchair, centre stage ----
    chair = (146, 92, 150)
    chair_dark = (116, 66, 122)
    c.ellipse(512, 520, 196, 238, chair)
    c.ring(512, 520, 196, 238, 6, INK)
    c.ellipse(512, 520, 158, 198, chair_dark)
    for bx, by in ((430, 400), (512, 378), (594, 400), (430, 500),
                   (594, 500)):
        c.disc(bx, by, 9, (92, 50, 98))
    c.ellipse(330, 660, 62, 128, chair)
    c.ring(330, 660, 62, 128, 6, INK)
    c.ellipse(694, 660, 62, 128, chair)
    c.ring(694, 660, 62, 128, 6, INK)
    c.box(368, 716, 656, 806, chair_dark)
    c.stroke([(368, 716), (656, 716), (656, 806), (368, 806), (368, 716)],
             6, INK)
    for lx in (392, 612):
        c.box(lx, 806, lx + 22, 852, (90, 58, 40))

    # ---- grandpa, blissfully out cold ----
    skin = (246, 198, 160)
    # cardigan torso slumped into the chair
    c.polygon([(420, 560), (604, 560), (640, 760), (384, 760)],
              (92, 140, 120))
    c.stroke([(420, 560), (384, 760), (640, 760), (604, 560)], 6, INK)
    c.polygon([(478, 560), (546, 560), (512, 660)], (250, 244, 226))
    for by in (676, 716):
        c.disc(512, by, 8, (60, 92, 76))
    # blanket over his knees
    c.polygon([(392, 724), (632, 724), (656, 846), (368, 846)],
              (232, 120, 92))
    c.stroke([(392, 724), (368, 846), (656, 846), (632, 724)], 6, INK)
    for sx in (440, 512, 584):
        c.stroke([(sx, 730), (sx - 8, 842)], 7, (250, 196, 110))
    # slippers poking out under the blanket
    for sx in (438, 560):
        c.ellipse(sx, 876, 52, 24, (96, 120, 196))
        c.ring(sx, 876, 52, 24, 5, INK)
        c.disc(sx - 30, 858, 15, (240, 240, 246))
    # arms resting on the chair arms, hands limp
    c.stroke([(432, 596), (352, 668)], 34, (92, 140, 120))
    c.stroke([(592, 596), (672, 668)], 34, (92, 140, 120))
    c.ellipse(344, 684, 30, 22, skin)
    c.ellipse(680, 684, 30, 22, skin)
    # head tipped back, bald with white side tufts
    c.ellipse(512, 452, 88, 96, skin)
    c.ring(512, 452, 88, 96, 5, INK)
    c.ellipse(426, 452, 22, 46, (242, 242, 240))
    c.ellipse(598, 452, 22, 46, (242, 242, 240))
    c.ellipse(512, 392, 52, 26, (252, 216, 182))
    # ears, nose, bushy brows over closed eyes
    c.ellipse(424, 470, 16, 24, skin)
    c.ellipse(600, 470, 16, 24, skin)
    c.ellipse(512, 482, 20, 28, (240, 182, 140))
    for dx in (-40, 40):
        # brows lifted in sleep, eyelids shut in two calm arcs
        c.stroke([(512 + dx - 26, 422), (512 + dx + 26, 418)], 11,
                 (238, 238, 236))
        c.stroke([(512 + dx - 25, 452), (512 + dx, 466),
                  (512 + dx + 25, 452)], 7, INK)
    # spectacles slipped down his nose, askew
    c.ring(468, 492, 34, 30, 5, (70, 60, 80))
    c.ring(560, 502, 34, 30, 5, (70, 60, 80))
    c.stroke([(502, 490), (526, 496)], 5, (70, 60, 80))
    # big white moustache and an open snoring mouth
    c.ellipse(474, 532, 44, 20, (244, 244, 242))
    c.ellipse(550, 532, 44, 20, (244, 244, 242))
    c.ellipse(512, 562, 24, 30, (116, 52, 56))
    c.ellipse(512, 578, 14, 12, (226, 128, 136))
    # party hat someone balanced on him, sliding sideways
    party_hat(c, 566, 372, 44, (250, 190, 70), (232, 84, 96))
    # snore bubbles drifting up
    for bx, by, br in ((566, 548, 12), (606, 506, 17), (654, 452, 23)):
        c.ring(bx, by, br, br, 4, (150, 200, 225))
        c.disc(bx - br // 3, by - br // 3, max(3, br // 4),
               (235, 248, 255))
    # three Z letters, growing as they float away
    for zx, zy, zs in ((648, 372, 26), (706, 306, 38), (778, 224, 54)):
        c.stroke([(zx, zy), (zx + zs, zy), (zx, zy + zs),
                  (zx + zs, zy + zs)], max(4, zs // 7), (96, 110, 190))

    # ---- daughter on the left, cake in hand, shushing ----
    dress = (84, 150, 196)
    c.polygon([(196, 560), (292, 560), (322, 856), (166, 856)], dress)
    c.stroke([(196, 560), (166, 856), (322, 856), (292, 560)], 6, INK)
    c.polygon([(196, 560), (292, 560), (306, 660), (182, 660)],
              (64, 122, 168))
    face(c, 244, 472, (250, 206, 172), (96, 58, 40), "shush")
    c.ellipse(182, 520, 24, 78, (96, 58, 40))
    c.ellipse(306, 520, 24, 78, (96, 58, 40))
    party_hat(c, 244, 404, -16, (232, 84, 96), (250, 220, 120))
    # one arm holds the cake tray out, the other presses a finger to her lips
    c.stroke([(286, 606), (372, 640)], 26, dress)
    c.ellipse(378, 642, 20, 15, (250, 206, 172))
    c.stroke([(206, 606), (238, 522)], 24, dress)
    c.stroke([(244, 524), (244, 492)], 11, (250, 206, 172))
    # the birthday cake, candles still lit
    c.ellipse(404, 636, 86, 16, (210, 214, 224))
    c.box(338, 576, 470, 632, (250, 238, 222))
    c.box(338, 576, 470, 600, (244, 150, 170))
    c.box(356, 528, 452, 578, (250, 238, 222))
    c.box(356, 528, 452, 548, (244, 150, 170))
    c.stroke([(338, 632), (338, 576), (470, 576), (470, 632)], 5, INK)
    c.stroke([(356, 578), (356, 528), (452, 528), (452, 578)], 5, INK)
    for cx in (378, 404, 430):
        c.box(cx - 4, 492, cx + 4, 528, (120, 190, 220))
        c.ellipse(cx, 480, 8, 14, (252, 176, 60))
        c.ellipse(cx, 484, 4, 8, (255, 226, 140))
    for cx, cy in ((362, 612), (404, 618), (446, 612)):
        c.disc(cx, cy, 9, (214, 62, 84))

    # ---- son on the right, party popper frozen mid-pop ----
    shirt = (240, 150, 70)
    c.polygon([(736, 560), (832, 560), (848, 856), (720, 856)], shirt)
    c.stroke([(736, 560), (720, 856), (848, 856), (832, 560)], 6, INK)
    c.box(720, 760, 848, 856, (76, 88, 128))
    face(c, 784, 472, (238, 186, 146), (52, 40, 36), "gasp")
    party_hat(c, 784, 404, 18, (84, 176, 190), (250, 220, 120))
    # both arms thrown up, popper in the left hand aimed at the ceiling
    c.stroke([(742, 596), (668, 486)], 27, shirt)
    c.stroke([(826, 596), (896, 500)], 27, shirt)
    c.ellipse(662, 478, 20, 17, (238, 186, 146))
    c.ellipse(902, 492, 20, 17, (238, 186, 146))
    c.polygon([(640, 470), (684, 452), (668, 404), (626, 424)],
              (232, 84, 96))
    c.stroke([(640, 470), (626, 424), (668, 404), (684, 452)], 5, INK)
    for ang in (-70, -45, -20, 5, 30):
        ex = 648 + 92 * math.cos(math.radians(ang - 90))
        ey = 404 + 92 * math.sin(math.radians(ang - 90))
        c.stroke([(648, 404), (ex, ey)], 5, (250, 190, 70))
        c.disc(ex, ey, 8, confetti[ang % len(confetti)])

    # ---- grandkid in front, hands clamped over a giggle ----
    c.polygon([(806, 806), (892, 806), (912, 986), (786, 986)],
              (140, 200, 110))
    c.stroke([(806, 806), (786, 986), (912, 986), (892, 806)], 6, INK)
    face(c, 849, 726, (252, 214, 182), (70, 48, 34), "giggle")
    party_hat(c, 849, 658, -22, (170, 120, 220), (250, 220, 120))
    c.stroke([(816, 838), (830, 772)], 22, (140, 200, 110))
    c.stroke([(882, 838), (868, 772)], 22, (140, 200, 110))
    c.ellipse(836, 762, 24, 18, (252, 214, 182))
    c.ellipse(864, 762, 24, 18, (252, 214, 182))

    # ---- the dog, also wearing a hat, also being very quiet ----
    dog = (206, 158, 104)
    c.ellipse(196, 934, 96, 52, dog)
    c.ring(196, 934, 96, 52, 5, INK)
    c.disc(104, 896, 46, dog)
    c.ring(104, 896, 46, 46, 5, INK)
    c.ellipse(72, 862, 18, 38, (150, 104, 62))
    c.ellipse(86, 916, 30, 20, (232, 196, 152))
    c.disc(64, 906, 10, INK)
    c.disc(116, 886, 7, INK)
    c.stroke([(100, 868), (128, 862)], 5, INK)
    c.stroke([(282, 916), (330, 872)], 15, dog)
    for lx in (146, 238):
        c.box(lx, 962, lx + 24, 1000, dog)
        c.stroke([(lx, 1000), (lx + 24, 1000)], 5, INK)
    party_hat(c, 118, 856, 12, (84, 176, 190), (232, 84, 96))

    # soft vignette so the sleeper stays the calm centre
    for y in range(H):
        for x in range(0, W, 4):
            d = math.hypot(x - 512, y - 512) / 724
            if d > 0.78:
                c.blend(x, y, (70, 40, 60), min(0.30, (d - 0.78) * 0.9))
                c.blend(x + 1, y, (70, 40, 60), min(0.30, (d - 0.78) * 0.9))
                c.blend(x + 2, y, (70, 40, 60), min(0.30, (d - 0.78) * 0.9))
                c.blend(x + 3, y, (70, 40, 60), min(0.30, (d - 0.78) * 0.9))
    return c


def encode_png(canvas):
    raw = bytearray()
    stride = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)
        raw += canvas.pixels[y * stride:(y + 1) * stride]

    def chunk(tag, payload):
        body = tag + payload
        return (struct.pack(">I", len(payload)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", canvas.width, canvas.height,
                         8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    picture = draw_scene()
    data = encode_png(picture)
    assert len(data) <= 1024 * 1024, "PNG must stay under 1 MiB"
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as handle:
        handle.write(data)
    os.chmod("/output/entry.png", 0o644)
    print("wrote /output/entry.png", len(data), "bytes")


if __name__ == "__main__":
    main()
