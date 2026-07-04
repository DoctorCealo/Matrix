"""
face_display.py
จำลองหน้า AI 64x64 บนคอม (สไตล์ Cozmo/Vector)
- แสดงหน้าต่าง pygame ขนาด 384x384 (64x64 x6)
- Flask server รันควบคู่ รอรับคำสั่งจาก ESP32 ในอนาคต
- voice_chat.py เรียก set_emotion() เพื่อเปลี่ยนหน้า

วิธีรัน: python face_display.py
"""

import pygame
import threading
import math
import random
import time
from flask import Flask, jsonify, request

PIXEL = 6
W, H = 64, 64
WIN_W, WIN_H = W * PIXEL, H * PIXEL

BG       = (10, 10, 10)
EYE_COL  = (0, 207, 255)
EYE_SHIN = (255, 255, 255)
MOUTH_C  = (255, 255, 255)
CHEEK_C  = (255, 80, 80, 80)
THINK_C  = (255, 204, 68)
LISTEN_C = (0, 207, 255)

emotion       = "idle"
anim_frame    = 0
blink_timer   = random.randint(80, 160)
blinking      = False
blink_phase   = 0
running       = True

app = Flask(__name__)

def set_emotion(em: str):
    global emotion
    emotion = em

@app.route("/emotion", methods=["POST"])
def api_set_emotion():
    data = request.get_json(silent=True) or {}
    em = data.get("emotion", "idle")
    set_emotion(em)
    return jsonify({"ok": True, "emotion": em})

@app.route("/emotion", methods=["GET"])
def api_get_emotion():
    return jsonify({"emotion": emotion})

def run_flask():
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)

def px(x, y, w, h, color, surf):
    pygame.draw.rect(surf, color, (x*PIXEL, y*PIXEL, w*PIXEL, h*PIXEL))

def draw_eye(surf, cx, cy, squint, blink, happy):
    if blink:
        px(cx-3, cy+1, 7, 1, EYE_COL, surf)
        return
    if happy:
        pygame.draw.ellipse(surf, EYE_COL,
            ((cx-3)*PIXEL, (cy+1)*PIXEL, 7*PIXEL, 3*PIXEL))
        px(cx-3, cy, 7, 1, EYE_COL, surf)
    else:
        pygame.draw.circle(surf, EYE_COL,
            ((cx)*PIXEL, (cy+2)*PIXEL), 3*PIXEL)
        if squint:
            pygame.draw.rect(surf, BG,
                ((cx-3)*PIXEL, cy*PIXEL, 7*PIXEL, 2*PIXEL))
        px(cx, cy+1, 1, 1, EYE_SHIN, surf)

def draw_mouth(surf, em, frame):
    y = 45
    if em == "happy":
        pygame.draw.ellipse(surf, MOUTH_C, (24*PIXEL, y*PIXEL, 16*PIXEL, 8*PIXEL))
        pygame.draw.rect(surf, BG, (24*PIXEL, y*PIXEL, 16*PIXEL, 4*PIXEL))
        px(24, y, 16, 1, MOUTH_C, surf)
    elif em == "sad":
        pygame.draw.ellipse(surf, MOUTH_C, (24*PIXEL, (y+2)*PIXEL, 16*PIXEL, 8*PIXEL))
        pygame.draw.rect(surf, BG, (24*PIXEL, (y+2)*PIXEL, 16*PIXEL, 4*PIXEL))
        px(24, y+6, 16, 1, MOUTH_C, surf)
    elif em == "talking":
        openness = abs(math.sin(frame * 0.25))
        mh = max(1, int(openness * 5))
        px(26, y, 12, 1, MOUTH_C, surf)
        if mh > 1:
            px(26, y+mh, 12, 1, MOUTH_C, surf)
        px(26, y+1, 1, mh-1, MOUTH_C, surf)
        px(37, y+1, 1, mh-1, MOUTH_C, surf)
        if mh > 2:
            pygame.draw.rect(surf, (180, 40, 40),
                (27*PIXEL, (y+1)*PIXEL, 10*PIXEL, (mh-1)*PIXEL))
    elif em == "thinking":
        px(26, y+2, 8, 1, MOUTH_C, surf)
        px(34, y, 2, 1, MOUTH_C, surf)
        px(35, y+1, 2, 1, MOUTH_C, surf)
    elif em == "listening":
        lw = 8 + int(math.sin(frame * 0.15) * 3)
        px(32 - lw//2, y+1, lw, 1, MOUTH_C, surf)
    else:
        px(26, y+1, 12, 1, MOUTH_C, surf)
        px(24, y, 2, 1, MOUTH_C, surf)
        px(38, y, 2, 1, MOUTH_C, surf)

def draw_think_dots(surf, frame):
    for i in range(3):
        alpha = int(80 + 175 * abs(math.sin(frame * 0.05 - i * 1.0)))
        alpha = min(255, max(0, alpha))
        col = (THINK_C[0], THINK_C[1], THINK_C[2])
        s = pygame.Surface((2*PIXEL, 2*PIXEL), pygame.SRCALPHA)
        s.fill((*col, alpha))
        surf.blit(s, ((48+i*4)*PIXEL, 20*PIXEL))

def draw_cheeks(surf):
    s = pygame.Surface((10*PIXEL, 6*PIXEL), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (255, 100, 100, 80), s.get_rect())
    surf.blit(s, (9*PIXEL, 36*PIXEL))
    surf.blit(s, (45*PIXEL, 36*PIXEL))

def draw_listen_arc(surf, frame):
    pulse = 0.4 + 0.6 * abs(math.sin(frame * 0.1))
    alpha = int(pulse * 180)
    for r in [4, 7]:
        s = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        pygame.draw.arc(s, (*LISTEN_C, alpha),
            ((6-r)*PIXEL, (32-r)*PIXEL, 2*r*PIXEL, 2*r*PIXEL),
            -0.6, 0.6, PIXEL)
        surf.blit(s, (0, 0))

def draw_sad_brows(surf):
    for i in range(8):
        c = (80, 80, 80)
        px(13+i, 22 + (7-i)//4, 1, 1, c, surf)
        px(43+i, 22 + i//4,     1, 1, c, surf)

def render(surf, frame, blink):
    surf.fill(BG)
    em    = emotion
    happy = em == "happy"
    sad   = em == "sad"
    squint = em == "thinking"
    eye_y = 25 if happy else (27 if sad else 24)

    draw_eye(surf, 18, eye_y, squint, blink, happy)
    draw_eye(surf, 40, eye_y, squint, blink, happy)

    if happy or em == "idle":
        draw_cheeks(surf)
    if sad:
        draw_sad_brows(surf)
    if em == "thinking":
        draw_think_dots(surf, frame)
    if em == "listening":
        draw_listen_arc(surf, frame)

    draw_mouth(surf, em, frame)

def main():
    global anim_frame, blink_timer, blinking, blink_phase, running

    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()

    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("AI Face (64×64 preview)")
    clock = pygame.time.Clock()
    surf  = pygame.Surface((WIN_W, WIN_H))

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        anim_frame += 1
        blink_timer -= 1

        if blink_timer <= 0 and not blinking:
            blinking   = True
            blink_phase = 0
            blink_timer = random.randint(80, 200)

        if blinking:
            blink_phase += 1
            if blink_phase > 6:
                blinking   = False
                blink_phase = 0

        render(surf, anim_frame, blinking)
        screen.blit(surf, (0, 0))
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()

if __name__ == "__main__":
    main()
