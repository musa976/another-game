"""
DESI KATTA FPS — 3D Raycasting Shooter
Weapon: Desi Katta (country-made pistol, 2018 style)
Enemies: Human-type walkers
Modes: Easy / Normal / Hard
"""

import pygame
import math
import random
import sys
import time

pygame.init()
pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)

# ─── Constants ───────────────────────────────────────────────
W, H = 1024, 640
HALF_H = H // 2
FOV = math.pi / 3
HALF_FOV = FOV / 2
NUM_RAYS = 160
HALF_RAYS = NUM_RAYS // 2
DELTA_ANGLE = FOV / NUM_RAYS
MAX_DEPTH = 20
TILE = 64
MINIMAP_SCALE = 4
MINIMAP_X, MINIMAP_Y = 10, H - 140

# Colors
BLACK    = (0,0,0)
WHITE    = (255,255,255)
RED      = (220, 50, 50)
DARK_RED = (120, 20, 20)
GREEN    = (50,200,80)
DARK_GREEN=(20,80,30)
BLUE     = (60,120,220)
YELLOW   = (240,200,50)
ORANGE   = (220,130,40)
GREY     = (100,100,110)
DARK_GREY= (40,40,45)
BROWN    = (120,80,50)
SKIN     = (210,160,110)
BLOOD_RED= (160,10,10)
SAND     = (190,160,100)
MUZZLE_YELLOW=(255,230,80)

WALL_COLORS = {
    1: [(90,70,50),(70,55,40)],   # brick
    2: [(55,55,75),(40,40,60)],   # dark concrete
    3: [(80,100,60),(60,75,45)],  # mossy
}

# Difficulty
DIFFICULTY = {
    'easy':   {'enemy_speed':0.3,'enemy_hp':60, 'enemy_count':5, 'player_hp':150,'damage':8},
    'normal': {'enemy_speed':0.6,'enemy_hp':100,'enemy_count':8, 'player_hp':100,'damage':15},
    'hard':   {'enemy_speed':0.9,'enemy_hp':150,'enemy_count':12,'player_hp':70, 'damage':22},
}

# ─── Map ─────────────────────────────────────────────────────
MAP_GRID = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,1],
    [1,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,1],
    [1,0,0,2,2,0,0,0,0,0,0,0,0,3,3,0,0,0,0,1],
    [1,0,0,2,0,0,0,0,0,0,0,0,0,3,0,0,0,0,0,1],
    [1,0,0,0,0,0,0,1,0,0,0,1,0,0,0,0,0,0,0,1],
    [1,0,0,0,0,0,0,1,0,0,0,1,0,0,0,0,0,0,0,1],
    [1,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,2,0,1],
    [1,0,0,3,0,0,0,0,0,1,0,0,0,0,0,0,0,2,0,1],
    [1,1,1,1,0,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,2,0,0,0,0,3,0,0,0,3,0,0,0,0,2,0,0,1],
    [1,0,2,0,0,0,0,3,0,0,0,3,0,0,0,0,2,0,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,0,0,1,1,0,0,0,2,2,0,0,0,1,1,0,0,0,1],
    [1,0,0,0,0,1,0,0,0,0,0,0,0,0,1,0,0,0,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]
MAP_H = len(MAP_GRID)
MAP_W = len(MAP_GRID[0])

def map_at(x, y):
    mx, my = int(x / TILE), int(y / TILE)
    if 0 <= mx < MAP_W and 0 <= my < MAP_H:
        return MAP_GRID[my][mx]
    return 1

# ─── Sound Generation ─────────────────────────────────────────
def make_sound(freq, duration, vol=0.5, wave='square', decay=True):
    sr = 22050
    n = int(sr * duration)
    buf = []
    for i in range(n):
        t = i / sr
        if wave == 'square':
            v = 1.0 if math.sin(2*math.pi*freq*t) > 0 else -1.0
        elif wave == 'noise':
            v = random.uniform(-1,1)
        else:
            v = math.sin(2*math.pi*freq*t)
        if decay:
            v *= max(0, 1 - i/n) ** 1.5
        v = int(v * vol * 32767)
        buf.extend([v & 0xFF, (v >> 8) & 0xFF])
    snd = pygame.sndarray.make_sound(
        pygame.sndarray.array(pygame.mixer.Sound(buffer=bytes(buf * 2)).get_raw()).reshape(-1,2)
        if False else pygame.mixer.Sound(buffer=bytes(buf + buf))
    )
    return snd

def make_gunshot():
    sr = 22050; dur = 0.18; n = int(sr*dur)
    buf = bytearray(n * 4)
    for i in range(n):
        t = i / n
        v = random.uniform(-1,1) * math.exp(-t * 12) * 0.95
        v += math.sin(2*math.pi*180*i/sr) * math.exp(-t*20) * 0.4
        vi = max(-32767, min(32767, int(v * 32767)))
        lo, hi = vi & 0xFF, (vi >> 8) & 0xFF
        buf[i*4], buf[i*4+1] = lo, hi
        buf[i*4+2], buf[i*4+3] = lo, hi
    return pygame.mixer.Sound(buffer=bytes(buf))

def make_hurt():
    sr = 22050; dur = 0.22; n = int(sr*dur)
    buf = bytearray(n * 4)
    freqs = [180, 220, 160]
    for i in range(n):
        t = i / n
        v = sum(math.sin(2*math.pi*f*i/sr) for f in freqs) / 3
        v *= math.exp(-t * 8) * 0.7
        v += random.uniform(-0.1,0.1)
        vi = max(-32767, min(32767, int(v * 32767)))
        lo, hi = vi & 0xFF, (vi >> 8) & 0xFF
        buf[i*4], buf[i*4+1] = lo, hi
        buf[i*4+2], buf[i*4+3] = lo, hi
    return pygame.mixer.Sound(buffer=bytes(buf))

def make_empty():
    sr = 22050; dur = 0.08; n = int(sr*dur)
    buf = bytearray(n*4)
    for i in range(n):
        t = i/n
        v = math.sin(2*math.pi*800*i/sr)*math.exp(-t*25)*0.4
        vi = max(-32767,min(32767,int(v*32767)))
        lo,hi=vi&0xFF,(vi>>8)&0xFF
        buf[i*4],buf[i*4+1]=lo,hi
        buf[i*4+2],buf[i*4+3]=lo,hi
    return pygame.mixer.Sound(buffer=bytes(buf))

print("Generating sounds...")
SND_SHOOT = make_gunshot()
SND_HURT  = make_hurt()
SND_EMPTY = make_empty()

# ─── Particle System ──────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color):
        self.x = x; self.y = y
        self.vx = random.uniform(-4, 4)
        self.vy = random.uniform(-6, -1)
        self.life = random.uniform(0.3, 0.7)
        self.t = 0
        self.r = random.randint(2, 5)
        self.color = color

    def update(self, dt):
        self.t += dt
        self.x += self.vx
        self.vy += 12 * dt
        self.y += self.vy
        return self.t < self.life

    def draw(self, surf):
        alpha = max(0, 1 - self.t / self.life)
        c = tuple(int(v * alpha) for v in self.color)
        pygame.draw.circle(surf, c, (int(self.x), int(self.y)), self.r)

# ─── Enemy ────────────────────────────────────────────────────
class Enemy:
    def __init__(self, x, y, cfg):
        self.x = x; self.y = y
        self.hp = cfg['enemy_hp']
        self.max_hp = self.hp
        self.speed = cfg['enemy_speed']
        self.damage = cfg['damage']
        self.angle = random.uniform(0, math.pi*2)
        self.alive = True
        self.state = 'patrol'  # patrol, chase, attack
        self.attack_timer = 0
        self.anim_frame = 0
        self.anim_timer = 0
        self.patrol_timer = random.uniform(1, 3)
        self.dist = 0
        self.screen_x = 0
        self.proj_h = 0
        self.hit_flash = 0

    def update(self, px, py, dt, deal_damage_fn):
        if not self.alive:
            return
        self.anim_timer += dt
        if self.anim_timer > 0.25:
            self.anim_frame = (self.anim_frame + 1) % 4
            self.anim_timer = 0
        dx = px - self.x; dy = py - self.y
        self.dist = math.sqrt(dx*dx + dy*dy)
        self.hit_flash = max(0, self.hit_flash - dt)

        if self.dist < TILE * 12:
            self.state = 'chase'
        if self.dist > TILE * 14:
            self.state = 'patrol'

        if self.state == 'chase':
            ang = math.atan2(dy, dx)
            nx = self.x + math.cos(ang) * self.speed * TILE * dt
            ny = self.y + math.sin(ang) * self.speed * TILE * dt
            if map_at(nx, ny) == 0:
                self.x = nx; self.y = ny

        elif self.state == 'patrol':
            self.patrol_timer -= dt
            if self.patrol_timer <= 0:
                self.angle = random.uniform(0, math.pi*2)
                self.patrol_timer = random.uniform(1, 3)
            nx = self.x + math.cos(self.angle) * self.speed * 0.4 * TILE * dt
            ny = self.y + math.sin(self.angle) * self.speed * 0.4 * TILE * dt
            if map_at(nx, ny) == 0:
                self.x = nx; self.y = ny
            else:
                self.angle = random.uniform(0, math.pi*2)

        # Attack
        if self.dist < TILE * 2.5:
            self.attack_timer += dt
            if self.attack_timer >= 1.5:
                deal_damage_fn(self.damage)
                self.attack_timer = 0

    def take_hit(self, dmg):
        self.hp -= dmg
        self.hit_flash = 0.2
        if self.hp <= 0:
            self.alive = False

    def draw_sprite(self, surf, zbuf):
        if not self.alive or self.dist < 10:
            return
        # Project
        proj_h = max(10, int(TILE * H / (self.dist + 0.0001)))
        top = HALF_H - proj_h // 2
        sx = self.screen_x
        sw = proj_h // 2

        if sx < -sw or sx > W + sw:
            return
        # Depth cull
        col = int(sx)
        if 0 <= col < W and zbuf[col] < self.dist:
            return

        # Draw human figure
        shade = max(0, min(255, int(255 * (1 - self.dist / (MAX_DEPTH * TILE)) * 1.4)))
        flash = self.hit_flash > 0

        # Body proportions
        head_r = max(4, proj_h // 8)
        body_h = proj_h // 2
        leg_h  = proj_h // 4
        arm_w  = proj_h // 8

        cx = sx
        head_y = top + head_r
        body_top = head_y + head_r
        body_bot = body_top + body_h
        leg_bot  = body_bot + leg_h

        # Leg animation
        leg_swing = math.sin(self.anim_frame * math.pi / 2) * arm_w
        if self.state == 'patrol':
            leg_swing *= 0.4

        # HP bar
        if self.dist < TILE * 8:
            bar_w = sw
            bar_x = cx - bar_w // 2
            bar_y = top - 12
            pygame.draw.rect(surf, (80,0,0), (bar_x, bar_y, bar_w, 5))
            fill = int(bar_w * self.hp / self.max_hp)
            pygame.draw.rect(surf, (0,200,50), (bar_x, bar_y, fill, 5))

        skin_c  = tuple(max(0, min(255, int(c * shade/255))) for c in SKIN)
        shirt_c = tuple(max(0, min(255, int(c * shade/255))) for c in (80,80,160))
        pant_c  = tuple(max(0, min(255, int(c * shade/255))) for c in (50,50,50))

        if flash:
            skin_c  = (255,100,100)
            shirt_c = (255,80,80)
            pant_c  = (220,60,60)

        # Legs
        lw = max(2, arm_w//2)
        pygame.draw.line(surf, pant_c, (cx - lw, body_bot), (cx - lw + int(leg_swing), leg_bot), lw)
        pygame.draw.line(surf, pant_c, (cx + lw, body_bot), (cx + lw - int(leg_swing), leg_bot), lw)

        # Body
        body_rect = pygame.Rect(cx - sw//2, body_top, sw, body_h)
        pygame.draw.rect(surf, shirt_c, body_rect, border_radius=2)

        # Arms
        arm_y1 = body_top + proj_h // 10
        arm_y2 = body_bot - proj_h // 10
        arm_swing = math.sin(self.anim_frame * math.pi / 2 + math.pi) * arm_w
        pygame.draw.line(surf, skin_c,
                         (cx - sw//2, arm_y1),
                         (cx - sw//2 - arm_w - int(arm_swing), arm_y2), max(2, lw))
        pygame.draw.line(surf, skin_c,
                         (cx + sw//2, arm_y1),
                         (cx + sw//2 + arm_w + int(arm_swing), arm_y2), max(2, lw))

        # Head
        pygame.draw.circle(surf, skin_c, (int(cx), head_y), head_r)
        # Eyes
        eye_off = max(1, head_r // 3)
        eye_r = max(1, head_r // 4)
        pygame.draw.circle(surf, (20,20,20), (int(cx) - eye_off, head_y - 1), eye_r)
        pygame.draw.circle(surf, (20,20,20), (int(cx) + eye_off, head_y - 1), eye_r)
        # Hair
        pygame.draw.arc(surf, (40,25,10),
                        (int(cx)-head_r, head_y-head_r, head_r*2, head_r*2),
                        0, math.pi, max(1, head_r//2))


# ─── Raycaster ────────────────────────────────────────────────
def cast_rays(px, py, angle, surf):
    zbuf = [MAX_DEPTH * TILE] * W
    ray_angle = angle - HALF_FOV
    col_w = W // NUM_RAYS

    for ray in range(NUM_RAYS):
        sin_a = math.sin(ray_angle)
        cos_a = math.cos(ray_angle)
        # DDA
        if cos_a == 0: cos_a = 1e-6
        if sin_a == 0: sin_a = 1e-6

        # Horizontal intersect
        y_hor, dy = (int(py / TILE) * TILE, -TILE) if sin_a < 0 else \
                    (int(py / TILE) * TILE + TILE, TILE)
        d_hor = (y_hor - py) / sin_a
        x_hor = px + d_hor * cos_a
        dx = dy / sin_a * cos_a
        h_wall = 0
        for _ in range(MAX_DEPTH):
            tx, ty = int(x_hor // TILE), int(y_hor // TILE) - (1 if sin_a < 0 else 0)
            if 0 <= tx < MAP_W and 0 <= ty < MAP_H:
                if MAP_GRID[ty][tx]:
                    h_wall = MAP_GRID[ty][tx]
                    break
            x_hor += dx; y_hor += dy
        h_dist = math.sqrt((x_hor - px)**2 + (y_hor - py)**2) if h_wall else MAX_DEPTH * TILE

        # Vertical intersect
        x_ver, dx2 = (int(px / TILE) * TILE, -TILE) if cos_a < 0 else \
                     (int(px / TILE) * TILE + TILE, TILE)
        d_ver = (x_ver - px) / cos_a
        y_ver = py + d_ver * sin_a
        dy2 = dx2 / cos_a * sin_a
        v_wall = 0
        for _ in range(MAX_DEPTH):
            tx, ty = int(x_ver // TILE) - (1 if cos_a < 0 else 0), int(y_ver // TILE)
            if 0 <= tx < MAP_W and 0 <= ty < MAP_H:
                if MAP_GRID[ty][tx]:
                    v_wall = MAP_GRID[ty][tx]
                    break
            x_ver += dx2; y_ver += dy2
        v_dist = math.sqrt((x_ver - px)**2 + (y_ver - py)**2) if v_wall else MAX_DEPTH * TILE

        if h_dist < v_dist:
            dist = h_dist; wall_type = h_wall; side = 0
        else:
            dist = v_dist; wall_type = v_wall; side = 1

        # Fix fisheye
        dist *= math.cos(ray_angle - angle)
        dist = max(dist, 1)

        wall_h = int(TILE * H / dist)
        wall_top = max(0, HALF_H - wall_h // 2)
        wall_bot = min(H, HALF_H + wall_h // 2)

        # Shade
        shade = min(1.0, 1.0 - dist / (MAX_DEPTH * TILE) * 0.85)
        wc = WALL_COLORS.get(wall_type, WALL_COLORS[1])
        c = wc[side]
        r = int(c[0] * shade); g = int(c[1] * shade); b = int(c[2] * shade)

        # Brickwork pattern
        brick_line = ((int(py / 12 if side == 0 else px / 12)) % 2 == 0)
        if brick_line:
            r = max(0, r - 8); g = max(0, g - 8); b = max(0, b - 8)

        x_pos = ray * col_w
        pygame.draw.rect(surf, (r, g, b), (x_pos, wall_top, col_w + 1, wall_bot - wall_top))

        # Store depth for zbuf (spread across columns)
        for c_off in range(col_w):
            ci = ray * col_w + c_off
            if 0 <= ci < W:
                zbuf[ci] = dist

        ray_angle += DELTA_ANGLE

    return zbuf


def draw_floor_ceiling(surf):
    # Sky gradient
    for y in range(HALF_H):
        t = y / HALF_H
        r = int(20 + t * 15)
        g = int(20 + t * 18)
        b = int(35 + t * 30)
        pygame.draw.line(surf, (r, g, b), (0, y), (W, y))
    # Floor
    for y in range(HALF_H, H):
        t = (y - HALF_H) / HALF_H
        r = int(35 + t * 20)
        g = int(28 + t * 15)
        b = int(20 + t * 10)
        pygame.draw.line(surf, (r, g, b), (0, y), (W, y))


# ─── Desi Katta Gun Drawing ───────────────────────────────────
def draw_desi_katta(surf, shoot_anim, reload_anim, ammo):
    t = time.time()
    bob_y = int(math.sin(t * 3) * 4)
    bob_x = int(math.sin(t * 1.5) * 2)

    base_x = W - 200 + bob_x
    base_y = H - 160 + bob_y

    # Shoot recoil
    if shoot_anim > 0:
        base_y -= int(shoot_anim * 30)
        base_x -= int(shoot_anim * 5)

    if reload_anim > 0:
        base_y += int(reload_anim * 20)

    # Draw wooden handle (katta style)
    handle_pts = [
        (base_x + 60, base_y + 60),
        (base_x + 80, base_y + 50),
        (base_x + 95, base_y + 90),
        (base_x + 70, base_y + 105),
        (base_x + 50, base_y + 95),
    ]
    pygame.draw.polygon(surf, (100, 65, 35), handle_pts)
    pygame.draw.polygon(surf, (80, 50, 25), handle_pts, 2)
    # Wood grain lines
    for i in range(3):
        gy = base_y + 60 + i * 12
        pygame.draw.line(surf, (70,45,20),
                         (base_x+60, gy), (base_x+85, gy+3), 1)

    # Barrel (long, pipe-like — katta style)
    barrel_pts = [
        (base_x + 0,  base_y + 20),
        (base_x + 100, base_y + 15),
        (base_x + 100, base_y + 32),
        (base_x + 0,  base_y + 38),
    ]
    pygame.draw.polygon(surf, (60, 60, 65), barrel_pts)
    pygame.draw.polygon(surf, (40, 40, 45), barrel_pts, 2)

    # Top of barrel (darker)
    pygame.draw.line(surf, (90,90,95),
                     (base_x, base_y+20), (base_x+100, base_y+15), 2)

    # Hammer/cock
    pygame.draw.polygon(surf, (55,55,60), [
        (base_x+70, base_y+15),
        (base_x+80, base_y+5),
        (base_x+88, base_y+10),
        (base_x+78, base_y+22),
    ])

    # Trigger guard (crude loop)
    pygame.draw.arc(surf, (55,55,60),
                    (base_x+50, base_y+35, 30, 25), math.pi, 2*math.pi, 3)

    # Trigger
    pygame.draw.line(surf, (50,50,55),
                     (base_x+62, base_y+42), (base_x+65, base_y+52), 3)

    # Barrel tip
    pygame.draw.rect(surf, (35,35,40),
                     (base_x-5, base_y+18, 10, 16), border_radius=2)

    # Muzzle flash
    if shoot_anim > 0.5:
        flash_alpha = int(shoot_anim * 255)
        fsize = int(shoot_anim * 35)
        for r_ in range(3, fsize, 4):
            a = max(0, flash_alpha - r_ * 6)
            c = (min(255, MUZZLE_YELLOW[0]), min(255, MUZZLE_YELLOW[1] - r_*2), 30)
            pygame.draw.circle(surf, c, (base_x-5, base_y+26), r_)

    # Ammo display
    font_sm = pygame.font.SysFont('monospace', 14, bold=True)
    ammo_txt = font_sm.render(f"AMMO  {ammo}", True, (200,180,100))
    surf.blit(ammo_txt, (W - 130, H - 50))


# ─── HUD ──────────────────────────────────────────────────────
def draw_hud(surf, hp, max_hp, score, kills, ammo, mode, enemies_left):
    font = pygame.font.SysFont('monospace', 16, bold=True)
    font_big = pygame.font.SysFont('monospace', 22, bold=True)

    # HP bar
    bar_w = 200
    hp_ratio = max(0, hp / max_hp)
    hp_color = (int(220*(1-hp_ratio)), int(200*hp_ratio), 30)
    pygame.draw.rect(surf, (40,40,40), (20, H-55, bar_w, 18), border_radius=4)
    pygame.draw.rect(surf, hp_color, (20, H-55, int(bar_w*hp_ratio), 18), border_radius=4)
    pygame.draw.rect(surf, (120,120,120), (20, H-55, bar_w, 18), 1, border_radius=4)
    hp_txt = font.render(f"HP  {hp}/{max_hp}", True, WHITE)
    surf.blit(hp_txt, (22, H-53))

    # Score / kills
    sc_txt = font_big.render(f"SCORE: {score}", True, YELLOW)
    surf.blit(sc_txt, (20, 15))
    k_txt = font.render(f"KILLS: {kills}   LEFT: {enemies_left}", True, (180,200,180))
    surf.blit(k_txt, (20, 42))

    # Crosshair
    cx, cy = W//2, H//2
    pygame.draw.line(surf, (255,255,255,180), (cx-14,cy), (cx-4,cy), 2)
    pygame.draw.line(surf, (255,255,255,180), (cx+4,cy), (cx+14,cy), 2)
    pygame.draw.line(surf, (255,255,255,180), (cx,cy-14), (cx,cy-4), 2)
    pygame.draw.line(surf, (255,255,255,180), (cx,cy+4), (cx,cy+14), 2)
    pygame.draw.circle(surf, (255,255,255), (cx,cy), 2)

    # Mode indicator
    mode_colors = {'easy':(50,220,80),'normal':YELLOW,'hard':(220,50,50)}
    mc = mode_colors.get(mode, WHITE)
    m_txt = font.render(mode.upper(), True, mc)
    surf.blit(m_txt, (W - 80, 15))


def draw_minimap(surf, px, py, angle, enemies):
    for my in range(MAP_H):
        for mx in range(MAP_W):
            c = (40,40,40) if MAP_GRID[my][mx] else (20,20,20)
            if MAP_GRID[my][mx]:
                c = (80,70,60)
            pygame.draw.rect(surf, c,
                             (MINIMAP_X + mx*MINIMAP_SCALE,
                              MINIMAP_Y + my*MINIMAP_SCALE,
                              MINIMAP_SCALE-1, MINIMAP_SCALE-1))
    for e in enemies:
        if e.alive:
            ex = MINIMAP_X + int(e.x / TILE * MINIMAP_SCALE)
            ey = MINIMAP_Y + int(e.y / TILE * MINIMAP_SCALE)
            pygame.draw.circle(surf, (220,50,50), (ex,ey), 2)
    ppx = MINIMAP_X + int(px / TILE * MINIMAP_SCALE)
    ppy = MINIMAP_Y + int(py / TILE * MINIMAP_SCALE)
    pygame.draw.circle(surf, (50,220,100), (ppx,ppy), 3)
    ex_ = ppx + int(math.cos(angle)*6)
    ey_ = ppy + int(math.sin(angle)*6)
    pygame.draw.line(surf, (100,255,150), (ppx,ppy),(ex_,ey_), 2)


# ─── Menu Screen ──────────────────────────────────────────────
def draw_menu(surf, selected):
    surf.fill((10,8,15))
    font_title = pygame.font.SysFont('monospace', 52, bold=True)
    font_sub   = pygame.font.SysFont('monospace', 18)
    font_mode  = pygame.font.SysFont('monospace', 26, bold=True)

    # Title
    t1 = font_title.render("DESI KATTA", True, (200,170,80))
    t2 = font_sub.render("Country-Made Pistol  |  2018  |  FPS", True, (120,100,60))
    surf.blit(t1, (W//2 - t1.get_width()//2, 100))
    surf.blit(t2, (W//2 - t2.get_width()//2, 165))

    # Draw katta silhouette on menu
    gx, gy = W//2 - 100, 220
    pts_barrel = [(gx,gy+20),(gx+200,gy+12),(gx+200,gy+28),(gx,gy+38)]
    pygame.draw.polygon(surf, (70,70,75), pts_barrel)
    pts_handle = [(gx+130,gy+40),(gx+155,gy+28),(gx+175,gy+70),(gx+145,gy+85),(gx+120,gy+72)]
    pygame.draw.polygon(surf, (100,65,35), pts_handle)
    pygame.draw.polygon(surf, (60,40,20), pts_handle, 2)
    pygame.draw.rect(surf, (40,40,45),(gx-5,gy+17,12,16),border_radius=2)

    modes = ['easy', 'normal', 'hard']
    colors = [(50,220,80),(240,200,50),(220,50,50)]
    descs  = ['Slow enemies · More HP · Fewer foes',
              'Normal speed · Standard HP · 8 enemies',
              'Fast enemies · Low HP · Many foes']

    for i,(m,c,d) in enumerate(zip(modes,colors,descs)):
        y = 360 + i * 80
        box_c = (30,30,40) if i != selected else (50,45,70)
        border_c = c if i == selected else (60,60,80)
        pygame.draw.rect(surf, box_c,   (W//2-220, y, 440, 58), border_radius=8)
        pygame.draw.rect(surf, border_c,(W//2-220, y, 440, 58), 2, border_radius=8)
        prefix = "▶  " if i==selected else "    "
        mt = font_mode.render(prefix + m.upper(), True, c)
        dt = font_sub.render(d, True, (150,140,160))
        surf.blit(mt, (W//2-200, y+8))
        surf.blit(dt, (W//2-200, y+36))

    hint = font_sub.render("↑↓  select       ENTER  start       ESC  quit", True, (80,80,100))
    surf.blit(hint, (W//2 - hint.get_width()//2, H-50))
    pygame.display.flip()


def draw_gameover(surf, win, score, kills):
    surf.fill((5,3,8))
    font_big = pygame.font.SysFont('monospace', 60, bold=True)
    font_med = pygame.font.SysFont('monospace', 24)
    font_sm  = pygame.font.SysFont('monospace', 18)
    msg = "MISSION COMPLETE!" if win else "YOU DIED"
    col = (50,220,80) if win else (220,50,50)
    t = font_big.render(msg, True, col)
    surf.blit(t, (W//2 - t.get_width()//2, H//2 - 120))
    for i,(label,val) in enumerate([("Score",score),("Kills",kills)]):
        lt = font_med.render(f"{label}:  {val}", True, YELLOW)
        surf.blit(lt, (W//2 - lt.get_width()//2, H//2 - 20 + i*50))
    hint = font_sm.render("Press ENTER to menu   ESC to quit", True, (100,100,120))
    surf.blit(hint, (W//2 - hint.get_width()//2, H-60))
    pygame.display.flip()


# ─── Game Class ───────────────────────────────────────────────
class Game:
    def __init__(self, mode='normal'):
        self.cfg = DIFFICULTY[mode]
        self.mode = mode
        self.px = TILE * 2.5
        self.py = TILE * 2.5
        self.angle = 0.0
        self.speed = TILE * 3.5
        self.rot_speed = 2.2
        self.hp = self.cfg['player_hp']
        self.max_hp = self.cfg['player_hp']
        self.score = 0
        self.kills = 0
        self.ammo = 12
        self.max_ammo = 12
        self.shoot_anim = 0.0
        self.reload_anim = 0.0
        self.reloading = False
        self.reload_time = 0.0
        self.particles = []
        self.hit_flash = 0.0
        self.last_time = time.time()

        # Spawn enemies
        self.enemies = []
        spawn_cells = []
        for row in range(2, MAP_H-2):
            for col in range(2, MAP_W-2):
                if MAP_GRID[row][col] == 0:
                    ex = col * TILE + TILE//2
                    ey = row * TILE + TILE//2
                    if math.hypot(ex - self.px, ey - self.py) > TILE * 4:
                        spawn_cells.append((ex, ey))
        random.shuffle(spawn_cells)
        for ex, ey in spawn_cells[:self.cfg['enemy_count']]:
            self.enemies.append(Enemy(ex, ey, self.cfg))

    def deal_damage(self, dmg):
        self.hp -= dmg
        self.hit_flash = 0.25
        SND_HURT.play()

    @property
    def alive_enemies(self):
        return [e for e in self.enemies if e.alive]

    def update(self, dt):
        keys = pygame.key.get_pressed()

        # Rotate
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: self.angle -= self.rot_speed * dt
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.angle += self.rot_speed * dt

        # Move
        move = 0
        if keys[pygame.K_UP]   or keys[pygame.K_w]: move =  self.speed * dt
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: move = -self.speed * dt * 0.6

        if move:
            nx = self.px + math.cos(self.angle) * move
            ny = self.py + math.sin(self.angle) * move
            if map_at(nx, self.py) == 0: self.px = nx
            if map_at(self.px, ny) == 0: self.py = ny

        # Reload
        if self.reloading:
            self.reload_time -= dt
            self.reload_anim = max(0, self.reload_time / 1.5)
            if self.reload_time <= 0:
                self.ammo = self.max_ammo
                self.reloading = False
                self.reload_anim = 0
        elif keys[pygame.K_r] and self.ammo < self.max_ammo:
            self.reloading = True
            self.reload_time = 1.5

        # Anims
        self.shoot_anim = max(0, self.shoot_anim - dt * 4)
        self.hit_flash  = max(0, self.hit_flash - dt * 3)

        # Enemies
        for e in self.enemies:
            e.update(self.px, self.py, dt, self.deal_damage)

        # Particles
        self.particles = [p for p in self.particles if p.update(dt)]

    def shoot(self):
        if self.reloading:
            return
        if self.ammo <= 0:
            SND_EMPTY.play()
            return
        self.ammo -= 1
        self.shoot_anim = 1.0
        SND_SHOOT.play()

        # Raycast for hit
        best_dist = MAX_DEPTH * TILE
        best_enemy = None
        for e in self.alive_enemies:
            if e.dist < best_dist and e.dist < TILE * 12:
                # Check if in FOV center ±8 degrees
                dx = e.x - self.px; dy = e.y - self.py
                a_to_e = math.atan2(dy, dx)
                da = (a_to_e - self.angle + math.pi*3) % (math.pi*2) - math.pi
                if abs(da) < 0.14:  # ~8 degrees
                    # Check screen x proximity to center
                    if abs(e.screen_x - W//2) < W//6:
                        best_dist = e.dist
                        best_enemy = e

        if best_enemy:
            # Damage falloff with distance
            base_dmg = random.randint(25, 45)
            dmg = max(8, int(base_dmg * (1 - best_enemy.dist / (TILE*10))))
            best_enemy.take_hit(dmg)
            # Spawn blood particles
            for _ in range(12):
                self.particles.append(
                    Particle(best_enemy.screen_x + random.randint(-20,20),
                             H//2 + random.randint(-30,30),
                             BLOOD_RED))
            if not best_enemy.alive:
                self.kills += 1
                self.score += 100 + int(100 * (1 - best_enemy.dist / (TILE*10)))

        # Auto reload when empty
        if self.ammo == 0 and not self.reloading:
            self.reloading = True
            self.reload_time = 1.5

    def project_enemies(self):
        """Calculate screen positions for enemies"""
        for e in self.enemies:
            if not e.alive:
                continue
            dx = e.x - self.px; dy = e.y - self.py
            a_to_e = math.atan2(dy, dx)
            da = (a_to_e - self.angle + math.pi*3) % (math.pi*2) - math.pi
            e.screen_x = int(W//2 + da / HALF_FOV * (W//2))

    def render(self, surf):
        draw_floor_ceiling(surf)
        zbuf = cast_rays(self.px, self.py, self.angle, surf)
        self.project_enemies()

        # Sort enemies by distance (far first)
        sorted_e = sorted(self.enemies, key=lambda x: x.dist, reverse=True)
        for e in sorted_e:
            e.draw_sprite(surf, zbuf)

        # Particles
        for p in self.particles:
            p.draw(surf)

        # Hit flash overlay
        if self.hit_flash > 0:
            flash_surf = pygame.Surface((W, H), pygame.SRCALPHA)
            alpha = int(self.hit_flash * 120)
            flash_surf.fill((200, 0, 0, alpha))
            surf.blit(flash_surf, (0,0))

        draw_desi_katta(surf, self.shoot_anim, self.reload_anim, self.ammo)
        draw_hud(surf, self.hp, self.max_hp, self.score, self.kills,
                 self.ammo, self.mode, len(self.alive_enemies))
        draw_minimap(surf, self.px, self.py, self.angle, self.enemies)

        if self.reloading:
            font = pygame.font.SysFont('monospace', 18, bold=True)
            rt = font.render("RELOADING...", True, ORANGE)
            surf.blit(rt, (W//2 - rt.get_width()//2, H//2 + 60))


# ─── Main ────────────────────────────────────────────────────
def main():
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Desi Katta FPS")
    clock = pygame.time.Clock()
    pygame.mouse.set_visible(False)
    pygame.event.set_grab(True)

    state = 'menu'
    menu_sel = 1
    modes = ['easy', 'normal', 'hard']
    game = None

    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if state == 'menu':
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()
                    if ev.key in (pygame.K_UP, pygame.K_w):
                        menu_sel = (menu_sel - 1) % 3
                    if ev.key in (pygame.K_DOWN, pygame.K_s):
                        menu_sel = (menu_sel + 1) % 3
                    if ev.key == pygame.K_RETURN:
                        game = Game(modes[menu_sel])
                        state = 'play'

            elif state == 'play':
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        state = 'menu'
                        pygame.mouse.set_visible(False)
                    if ev.key == pygame.K_SPACE:
                        game.shoot()
                if ev.type == pygame.MOUSEBUTTONDOWN:
                    if ev.button == 1:
                        game.shoot()

            elif state in ('win', 'dead'):
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_RETURN:
                        state = 'menu'
                    if ev.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()

        if state == 'menu':
            draw_menu(screen, menu_sel)
            clock.tick(30)

        elif state == 'play':
            dt = clock.tick(60) / 1000.0
            dt = min(dt, 0.05)

            # Mouse look
            mx, _ = pygame.mouse.get_rel()
            game.angle += mx * 0.003

            game.update(dt)
            game.render(screen)
            pygame.display.flip()

            if game.hp <= 0:
                state = 'dead'
            elif len(game.alive_enemies) == 0:
                state = 'win'

        elif state in ('win', 'dead'):
            draw_gameover(screen, state == 'win', game.score, game.kills)
            clock.tick(30)

if __name__ == '__main__':
    main()
