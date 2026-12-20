import pygame, math, random, os
from collections import deque

WIDTH, HEIGHT, FPS = 800, 600, 60
FOV, NUM_RAYS, MAX_DEPTH, TEX_SIZE = math.pi / 3, 160, 28, 128
SCALE = WIDTH // NUM_RAYS

WORLD_MAP = [
    "11111111111111111111111111111111",
    "1N0000010000000100000001000000N1",
    "10000001000N00010000000100000001",
    "111D111101111D110111D1110111D111",
    "10000000000000000000000000000001",
    "10000000000000000000000000000001",
    "111D111101111111011111110111D111",
    "10000001010000000000000101000001",
    "100N000101000000000000010100N001",
    "111111110101111D1111110101111111",
    "10000000000100000000010000000001",
    "100000000001000N0000010000000001",
    "10111111111111111111111111111101",
    "10000000000000000000000000000001",
    "10000000000000000000000000000001",
    "111D111101111D110111D1110111D111",
    "10000001010000010100000101000001",
    "100N0001010000010100N00101000001",
    "11111111011111110111111101111111",
    "10000000000000000000000000000001",
    "10000000000000000000000000000001",
    "10111111111111111111111111111101",
    "1N0000000000000000000000000000N1",
    "11111111111111111111111111111111",
]

os.chdir(os.path.dirname(os.path.abspath(__file__)))
pygame.init(); pygame.mixer.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Baldi's Basics Python - Classrooms")
clock = pygame.time.Clock()
font = pygame.font.SysFont("monospace", 22, bold=True)
big_font = pygame.font.SysFont("monospace", 42, bold=True)

slap_snd = pygame.mixer.Sound("ruler-slap.mp3") if os.path.exists("ruler-slap.mp3") else None
scare_snd = pygame.mixer.Sound("scare.mp3") if os.path.exists("scare.mp3") else None

def load_img(name, size, kind="bg", alpha=False):
    if os.path.exists(name):
        img = pygame.image.load(name)
        return pygame.transform.scale(img.convert_alpha() if alpha else img.convert(), size)
    s = pygame.Surface(size, pygame.SRCALPHA if alpha else 0)
    if kind == "baldi":
        pygame.draw.ellipse(s, (255, 220, 180), (40, 10, 80, 100)); pygame.draw.rect(s, (0, 180, 0), (30, 110, 100, 130))
    elif kind == "notebook":
        pygame.draw.rect(s, (20, 160, 40), (15, 10, 70, 90), border_radius=6)
    elif kind == "door":
        s.fill((30, 90, 190)); pygame.draw.rect(s, (15, 45, 100), (0, 0, size[0], size[1]), 6)
        pygame.draw.rect(s, (180, 220, 255), (24, 18, 80, 44)); pygame.draw.circle(s, (255, 215, 0), (105, 72), 6)
    else:
        s.fill((135, 206, 235) if kind == "bg" else (180, 180, 180))
    return s

baldi_spr = load_img("BaldiAngry.png", (160, 350), "baldi", True)
nb_spr = load_img("notebook.jpg", (100, 110), "notebook", False)
if os.path.exists("notebook.jpg"): nb_spr.set_colorkey(nb_spr.get_at((0, 0)))
bg_img = load_img("background.jpg", (WIDTH, HEIGHT // 2), "bg")
wall_tex = load_img("wall.jpg", (TEX_SIZE, TEX_SIZE), "wall")
door_tex = load_img("door.jpg", (TEX_SIZE, TEX_SIZE), "door")

nb_list = [[c + 0.5, r + 0.5] for r, row in enumerate(WORLD_MAP) for c, v in enumerate(row) if v == "N"]
open_doors = {}
px, py, p_ang, bx, by = 2.5, 4.5, 0.0, 16.5, 13.5
slap_t, slap_d, stam, anger, nbs, tot_nbs = 0.0, 0.0, 100.0, 0, 0, len(nb_list)
solving, q_txt, ans, u_in, over, win = False, "", 0, "", False, False

def new_math():
    global q_txt, ans, u_in
    a, b = random.randint(1, 9), random.randint(1, 9)
    q_txt, ans = (f"{a*17} + {b*39} x ??? =", -999999) if (nbs >= 1 and random.random() > 0.35) else (f"{a} + {b} =", a + b)
    u_in = ""

def get_tile(x, y):
    mx, my = int(x), int(y)
    if not (0 <= my < len(WORLD_MAP) and 0 <= mx < len(WORLD_MAP[0])): return "1"
    c = WORLD_MAP[my][mx]
    if c == "D": return "0" if (mx, my) in open_doors else "D"
    return "1" if c == "1" else "0"

def is_solid(x, y): return get_tile(x, y) in ("1", "D")

def next_step(sx, sy, gx, gy):
    ix, iy, tx, ty = int(sx), int(sy), int(gx), int(gy)
    if (ix, iy) == (tx, ty): return gx, gy
    q, vis = deque([(ix, iy, None)]), {(ix, iy)}
    while q:
        cx, cy, first = q.popleft()
        for dx, dy in [(1,0), (-1,0), (0,1), (0,-1)]:
            nx, ny = cx + dx, cy + dy
            if 0 <= ny < len(WORLD_MAP) and 0 <= nx < len(WORLD_MAP[0]) and (nx, ny) not in vis and WORLD_MAP[ny][nx] != "1":
                st = (nx, ny) if first is None else first
                if (nx, ny) == (tx, ty): return st[0] + 0.5, st[1] + 0.5
                vis.add((nx, ny)); q.append((nx, ny, st))
    return gx, gy
pygame.mouse.set_visible(False); pygame.event.set_grab(True)
run = True

while run:
    dt = clock.tick(FPS) / 1000.0
    bob = math.sin(pygame.time.get_ticks() * 0.005) * 10
    for r, row in enumerate(WORLD_MAP):
        for c, v in enumerate(row):
            if v == "D" and (math.hypot(px - (c + 0.5), py - (r + 0.5)) < 1.6 or (anger > 0 and math.hypot(bx - (c + 0.5), by - (r + 0.5)) < 1.6)):
                open_doors[(c, r)] = 2.5
    for kd in list(open_doors):
        open_doors[kd] -= dt
        if open_doors[kd] <= 0: del open_doors[kd]

    for e in pygame.event.get():
        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE): run = False
        elif e.type == pygame.KEYDOWN and solving:
            if e.key == pygame.K_RETURN:
                solving = False; pygame.event.set_grab(True)
                if u_in != str(ans): anger += 1
            elif e.key == pygame.K_BACKSPACE: u_in = u_in[:-1]
            elif e.unicode.isdigit() or e.unicode == "-": u_in += e.unicode

    if not solving and not over and not win:
        p_ang += pygame.mouse.get_rel()[0] * 0.003
        k = pygame.key.get_pressed()
        if k[pygame.K_LEFT]: p_ang -= 0.04
        if k[pygame.K_RIGHT]: p_ang += 0.04
        mov = k[pygame.K_w] or k[pygame.K_s] or k[pygame.K_a] or k[pygame.K_d]
        spr = (k[pygame.K_LSHIFT] or k[pygame.K_RSHIFT]) and stam > 1 and mov
        spd = 0.11 if spr else 0.06
        stam = max(0.0, stam - 0.5) if spr else min(100.0, stam + 0.25)
        ca, sa = math.cos(p_ang), math.sin(p_ang)
        dx = (ca if k[pygame.K_w] else 0) - (ca if k[pygame.K_s] else 0) + (sa if k[pygame.K_a] else 0) - (sa if k[pygame.K_d] else 0)
        dy = (sa if k[pygame.K_w] else 0) - (sa if k[pygame.K_s] else 0) - (ca if k[pygame.K_a] else 0) + (ca if k[pygame.K_d] else 0)
        if not is_solid(px + dx * 0.25, py): px += dx * spd
        if not is_solid(px, py + dy * 0.25): py += dy * spd
        for nb in nb_list[:]:
            if math.hypot(px - nb[0], py - nb[1]) < 0.7:
                nb_list.remove(nb); nbs += 1
                if nbs >= tot_nbs: win = True
                else: solving = True; pygame.event.set_grab(False); new_math()
                break
        if anger > 0:
            slap_t += dt
            if slap_t >= max(0.28, 1.3 - anger * 0.16):
                slap_t, slap_d = 0.0, 0.14
                if slap_snd:
                    slap_snd.set_volume(max(0.08, min(1.0, 1.0 - math.hypot(px - bx, py - by) / 22.0)))
                    slap_snd.play()
            if slap_d > 0:
                slap_d -= dt; tx, ty = next_step(bx, by, px, py); ab = math.atan2(ty - by, tx - bx)
                bx += math.cos(ab) * (0.12 + anger * 0.015); by += math.sin(ab) * (0.12 + anger * 0.015)
            if math.hypot(px - bx, py - by) < 0.65:
                over = True
                if scare_snd: scare_snd.play()

    screen.blit(bg_img, (0, 0)); pygame.draw.rect(screen, (90, 90, 90), (0, HEIGHT // 2, WIDTH, HEIGHT // 2))
    z_buf = [MAX_DEPTH] * NUM_RAYS
    for r in range(NUM_RAYS):
        ang = p_ang - FOV / 2 + r * (FOV / NUM_RAYS); sa, ca = math.sin(ang), math.cos(ang)
        for d in range(1, MAX_DEPTH * 25):
            dist = d * 0.04; tx, ty = px + ca * dist, py + sa * dist; tile = get_tile(tx, ty)
            if tile in ("1", "D"):
                hx, hy = tx - int(tx), ty - int(ty); off = hy if min(hx, 1 - hx) < min(hy, 1 - hy) else hx
                dist *= math.cos(p_ang - ang); z_buf[r] = dist; wh = min(HEIGHT * 2, int(HEIGHT / (dist + 0.0001)))
                tex = door_tex if tile == "D" else wall_tex
                col = pygame.transform.scale(tex.subsurface(int(off * TEX_SIZE) % TEX_SIZE, 0, 1, TEX_SIZE), (SCALE + 1, wh))
                sh = max(45, min(255, int(255 / (1 + dist * 0.14))))
                col.fill((sh, sh, sh), special_flags=pygame.BLEND_MULT)
                screen.blit(col, (r * SCALE, HEIGHT // 2 - wh // 2)); break

    sprs = [(math.hypot(bx - px, by - py), bx, by, baldi_spr, 1.0, 0.5, 0)] + [(math.hypot(n[0] - px, n[1] - py), n[0], n[1], nb_spr, 0.35, 0.35, bob) for n in nb_list]
    for ds, sx, sy, img, hs, ws, ys in sorted(sprs, key=lambda x: x[0], reverse=True):
        th = (math.atan2(sy - py, sx - px) - p_ang + math.pi) % (2 * math.pi) - math.pi
        if abs(th) < FOV / 1.4 and ds > 0.25:
            sxs = int((0.5 * (th / (FOV / 2)) + 0.5) * WIDTH)
            if ds < z_buf[max(0, min(NUM_RAYS - 1, sxs // SCALE))]:
                sh, sw = max(4, min(HEIGHT * 2, int(HEIGHT / ds * hs))), max(4, int(HEIGHT / ds * ws))
                screen.blit(pygame.transform.scale(img, (sw, sh)), (sxs - sw // 2, int(HEIGHT // 2 - sh // 2 + ys / ds)))

    ms, mx0, my0 = 6, WIDTH - len(WORLD_MAP[0]) * 6 - 12, 12
    for ri, row in enumerate(WORLD_MAP):
        for ci, c in enumerate(row):
            clr = (200, 200, 200) if c == "1" else ((40, 140, 255) if c == "D" and (ci, ri) not in open_doors else (35, 35, 35))
            pygame.draw.rect(screen, clr, (mx0 + ci * ms, my0 + ri * ms, ms - 1, ms - 1))
    for n in nb_list: pygame.draw.circle(screen, (255, 215, 0), (int(mx0 + n[0] * ms), int(my0 + n[1] * ms)), 2)
    pygame.draw.circle(screen, (0, 255, 0), (int(mx0 + px * ms), int(my0 + py * ms)), 3)
    pygame.draw.circle(screen, (255, 0, 0), (int(mx0 + bx * ms), int(my0 + by * ms)), 3)

    screen.blit(font.render(f"Notebooks: {nbs}/{tot_nbs} | Anger: {anger}", True, (255, 255, 0)), (15, 15))
    pygame.draw.rect(screen, (60, 60, 60), (15, 45, 200, 14)); pygame.draw.rect(screen, (0, 220, 255), (15, 45, int(stam * 2), 14))
    if solving:
        pygame.draw.rect(screen, (0, 150, 0), (150, 150, 500, 300)); pygame.draw.rect(screen, (255, 255, 255), (150, 150, 500, 300), 4)
        screen.blit(big_font.render(q_txt, True, (255, 255, 255)), (190, 200)); screen.blit(big_font.render(u_in + "_", True, (255, 255, 0)), (190, 270))
        screen.blit(font.render("Nhap dap an va nhan ENTER", True, (220, 220, 220)), (190, 360))
    if over:
        screen.blit(pygame.transform.scale(baldi_spr, (480, 620)), (WIDTH // 2 - 240 + random.randint(-15, 15), random.randint(-15, 15)))
        msg = big_font.render("BALDI CAUGHT YOU! (ESC)", True, (255, 0, 0))
        screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT - 70))
    elif win:
        msg = big_font.render("YOU ESCAPED! (ESC)", True, (0, 255, 0))
        screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2))
    pygame.display.flip()
pygame.quit()
