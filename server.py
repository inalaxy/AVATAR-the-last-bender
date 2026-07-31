import pygame
import math
import random

pygame.init()
WIDTH, HEIGHT = 1000, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Elemental Bending Sandbox")
clock = pygame.time.Clock()

alpha_overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

# --- COLOR PALETTES ---
BG_COLOR = (18, 22, 30)
GROUND_COLOR = (45, 35, 25)
EARTH_COLOR = (120, 85, 45)
EARTH_DARK = (80, 55, 30)

WATER_BODY = (25, 115, 195)
WATER_HIGHLIGHT = (80, 175, 235)
WATER_DARK = (15, 80, 145)

ICE_MAIN = (180, 235, 245)
ICE_DARK = (100, 180, 210)

AIR_DEBRIS = (140, 190, 170)
LEAF_COLOR = (80, 160, 90)

FIRE_CORE = (255, 240, 150)
FIRE_MID = (255, 140, 0)
FIRE_DARK = (210, 40, 0)

PLAYER_COLOR = (240, 240, 240)
TARGET_COLOR = (160, 50, 160)
TEXT_COLOR = (255, 255, 255)

PANEL_BG = (30, 36, 48)
HOVER_BORDER = (255, 215, 0)
CD_BG = (50, 50, 60)
CD_READY = (50, 220, 100)

GRAVITY = 0.55
GROUND_Y = 500

LAKE_X_START = 620
LAKE_X_END = 880
LAKE_RECT = pygame.Rect(LAKE_X_START, GROUND_Y, LAKE_X_END - LAKE_X_START, HEIGHT - GROUND_Y)


class CooldownTracker:
    def __init__(self):
        self.cooldowns = {}

    def set_cooldown(self, name, duration_ms):
        self.cooldowns[name] = {
            "duration": duration_ms,
            "last_used": pygame.time.get_ticks()
        }

    def is_ready(self, name):
        if name not in self.cooldowns:
            return True
        elapsed = pygame.time.get_ticks() - self.cooldowns[name]["last_used"]
        return elapsed >= self.cooldowns[name]["duration"]

    def get_progress(self, name):
        if name not in self.cooldowns:
            return 1.0
        elapsed = pygame.time.get_ticks() - self.cooldowns[name]["last_used"]
        duration = self.cooldowns[name]["duration"]
        return min(1.0, elapsed / duration)


class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 30, 50)
        self.vx = 0
        self.vy = 0
        self.is_grounded = False
        self.facing_right = True

    def update(self, keys, element, wind_ribbons, particles):
        if element == "AIR" and keys[pygame.K_SPACE] and not self.is_grounded and self.vy > 0:
            self.vy = 0.8
            if random.random() < 0.5:
                wind_ribbons.append(WindWisp(
                    self.rect.centerx + random.uniform(-15, 15),
                    self.rect.bottom + random.uniform(0, 5),
                    random.uniform(-0.8, 0.8), random.uniform(1.5, 3.5),
                    length=random.randint(12, 25)
                ))
        else:
            self.vy += GRAVITY

        self.rect.x += self.vx
        self.rect.y += self.vy
        self.is_grounded = False

        if self.rect.bottom >= GROUND_Y:
            self.rect.bottom = GROUND_Y
            self.vy = 0
            self.is_grounded = True

        if self.rect.left < 0:
            self.rect.left = 0
        elif self.rect.right > WIDTH:
            self.rect.right = WIDTH

    def draw(self, surface):
        pygame.draw.rect(surface, PLAYER_COLOR, self.rect, border_radius=4)


class DynamicParticle:
    def __init__(self, x, y, vx, vy, color, size, lifetime, gravity=0.2, fade=True):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.gravity = gravity
        self.fade = fade

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.lifetime -= 1

    def draw(self, surface):
        if self.lifetime <= 0: return
        r = max(1, int(self.size * (self.lifetime / self.max_lifetime))) if self.fade else int(self.size)
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), r)


class IceShield:
    def __init__(self, start_pos, orb_pos):
        self.x1, self.y1 = start_pos
        self.x2, self.y2 = orb_pos
        self.lifetime = 180
        self.max_lifetime = 180
        self.active = True

    def update(self, particles):
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.shatter(particles)

    def shatter(self, particles):
        self.active = False
        for _ in range(30):
            rx = random.uniform(self.x1, self.x2)
            ry = random.uniform(self.y1, self.y2)
            spd = random.uniform(2, 6)
            ang = random.uniform(0, math.pi * 2)
            particles.append(DynamicParticle(
                rx, ry, math.cos(ang) * spd, math.sin(ang) * spd,
                ICE_MAIN, random.randint(3, 7), 20, gravity=0.25
            ))

    def draw(self, surface):
        poly = [
            (self.x1 - 6, self.y1), (self.x1 + 6, self.y1),
            (self.x2 + 8, self.y2), (self.x2 - 8, self.y2)
        ]
        pygame.draw.polygon(surface, ICE_MAIN, poly)
        pygame.draw.polygon(surface, ICE_DARK, poly, width=2)


class IceSpear:
    def __init__(self, x, y, tx, ty):
        self.x = x
        self.y = y
        self.angle = math.atan2(ty - y, tx - x)
        speed = 30
        self.vx = math.cos(self.angle) * speed
        self.vy = math.sin(self.angle) * speed
        self.active = True

    def update(self, particles):
        self.x += self.vx
        self.y += self.vy

        particles.append(DynamicParticle(
            self.x, self.y, -self.vx * 0.1, -self.vy * 0.1,
            ICE_MAIN, random.randint(2, 4), 10, gravity=0.05
        ))

        if not (0 <= self.x <= WIDTH and 0 <= self.y <= HEIGHT) or self.y >= GROUND_Y:
            self.shatter(particles)

    def shatter(self, particles):
        self.active = False
        for _ in range(25):
            a = random.uniform(0, math.pi * 2)
            spd = random.uniform(3, 9)
            particles.append(DynamicParticle(
                self.x, self.y, math.cos(a) * spd, math.sin(a) * spd,
                ICE_MAIN, random.randint(3, 6), 18, gravity=0.2
            ))

    def draw(self, surface):
        length = 40
        width = 8
        cos_a = math.cos(self.angle)
        sin_a = math.sin(self.angle)
        perp_cos = math.cos(self.angle + math.pi / 2)
        perp_sin = math.sin(self.angle + math.pi / 2)

        tip = (self.x + cos_a * length, self.y + sin_a * length)
        left = (self.x - cos_a * 10 + perp_cos * width, self.y - sin_a * 10 + perp_sin * width)
        right = (self.x - cos_a * 10 - perp_cos * width, self.y - sin_a * 10 - perp_sin * width)

        pygame.draw.polygon(surface, ICE_MAIN, [tip, left, right])
        pygame.draw.polygon(surface, ICE_DARK, [tip, left, right], width=2)


class DynamicWaterOrb:
    def __init__(self, start_x, start_y):
        self.x = start_x
        self.y = start_y
        self.prev_x = start_x
        self.prev_y = start_y
        self.lake_anchor_x = start_x
        self.lake_anchor_y = GROUND_Y
        
        self.state = "HELD"
        self.created_time = pygame.time.get_ticks()
        self.tether_duration = 1500
        self.tether_active = True
        
        self.vx = 0
        self.vy = 0
        self.active = True
        self.num_points = 14
        self.base_radius = 20
        self.phase_offsets = [random.uniform(0, math.pi * 2) for _ in range(self.num_points)]

    def freeze_into_shield(self, ice_shields, particles):
        if self.state == "HELD" and self.tether_active:
            self.tether_active = False
            ice_shields.append(IceShield((self.lake_anchor_x, self.lake_anchor_y), (self.x, self.y)))
            for _ in range(20):
                rx = random.uniform(self.lake_anchor_x, self.x)
                ry = random.uniform(self.lake_anchor_y, self.y)
                particles.append(DynamicParticle(
                    rx, ry, random.uniform(-2, 2), random.uniform(-2, 2),
                    ICE_MAIN, random.randint(3, 6), 18, gravity=0.1
                ))

    def update_held(self, target_x, target_y, player, particles):
        self.prev_x = self.x
        self.prev_y = self.y
        self.x += (target_x - self.x) * 0.25
        self.y += (target_y - self.y) * 0.25

        if self.tether_active:
            if pygame.time.get_ticks() - self.created_time >= self.tether_duration:
                self.tether_active = False
            if random.random() < 0.7:
                t_rand = random.random()
                sx = (1 - t_rand) * self.lake_anchor_x + t_rand * self.x
                sy = (1 - t_rand) * self.lake_anchor_y + t_rand * self.y + math.sin(t_rand * math.pi) * -60
                particles.append(DynamicParticle(
                    sx, sy, random.uniform(-1, 1), random.uniform(-2, 0),
                    WATER_HIGHLIGHT, random.randint(2, 5), 15, gravity=0.15
                ))

        if math.hypot(self.x - player.rect.centerx, self.y - player.rect.centery) > 260:
            self.active = False
            return

        dx = self.x - self.prev_x
        dy = self.y - self.prev_y
        if math.hypot(dx, dy) > 0.5 and random.random() < 0.6:
            particles.append(DynamicParticle(
                self.x + random.uniform(-8, 8), self.y + random.uniform(-8, 8),
                -dx * 0.2, -dy * 0.2, WATER_HIGHLIGHT, random.randint(2, 4), 12, gravity=0.05
            ))

    def launch(self, target_x, target_y):
        self.angle = math.atan2(target_y - self.y, target_x - self.x)
        self.state = "LAUNCHED"
        self.tether_active = False
        speed = 24
        self.vx = math.cos(self.angle) * speed
        self.vy = math.sin(self.angle) * speed

    def update(self, particles):
        if self.state == "LAUNCHED":
            self.x += self.vx
            self.y += self.vy
            
            particles.append(DynamicParticle(
                self.x, self.y, -self.vx * 0.15 + random.uniform(-1, 1), -self.vy * 0.15 + random.uniform(-1, 1),
                WATER_HIGHLIGHT, random.randint(3, 6), 12, gravity=0.05
            ))

            if not (0 <= self.x <= WIDTH and 0 <= self.y <= HEIGHT) or self.y >= GROUND_Y:
                self.explode(particles)

    def explode(self, particles):
        self.active = False
        for _ in range(30):
            a = random.uniform(0, math.pi * 2)
            spd = random.uniform(3, 10)
            particles.append(DynamicParticle(
                self.x, self.y, math.cos(a) * spd, math.sin(a) * spd,
                WATER_BODY, random.randint(3, 7), 22, gravity=0.25
            ))

    def draw(self, surface):
        if self.state == "HELD":
            if self.tether_active:
                pygame.draw.line(surface, WATER_BODY, (self.lake_anchor_x, self.lake_anchor_y), (self.x, self.y), 6)
                pygame.draw.line(surface, WATER_HIGHLIGHT, (self.lake_anchor_x, self.lake_anchor_y), (self.x, self.y), 2)

            t = pygame.time.get_ticks() * 0.008
            points = []
            for i in range(self.num_points):
                a = (i / self.num_points) * math.pi * 2
                r = self.base_radius + math.sin(t * 3 + self.phase_offsets[i]) * 4
                points.append((self.x + math.cos(a) * r, self.y + math.sin(a) * r))
            pygame.draw.polygon(surface, WATER_BODY, points)
            pygame.draw.polygon(surface, WATER_HIGHLIGHT, points, width=2)

        elif self.state == "LAUNCHED":
            pygame.draw.circle(surface, WATER_BODY, (int(self.x), int(self.y)), 14)
            pygame.draw.circle(surface, WATER_HIGHLIGHT, (int(self.x), int(self.y)), 8)


class FloatingEarth:
    def __init__(self, owner):
        self.owner = owner
        self.x = owner.rect.centerx + (45 if owner.facing_right else -45)
        self.y = GROUND_Y
        self.state = "RISING"
        self.vx = 0
        self.vy = 0
        self.active = True
        
        self.base_points = [
            (math.cos((i / 8) * math.pi * 2) * (18 + random.uniform(-4, 4)),
             math.sin((i / 8) * math.pi * 2) * (18 + random.uniform(-4, 4)))
            for i in range(8)
        ]

    def launch(self, tx, ty):
        if self.state in ["HOVERING", "RISING"]:
            self.state = "LAUNCHED"
            angle = math.atan2(ty - self.y, tx - self.x)
            speed = 20
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed

    def update(self, particles):
        if self.state == "RISING":
            self.y -= 7
            for _ in range(2):
                particles.append(DynamicParticle(
                    self.x + random.uniform(-15, 15), GROUND_Y,
                    random.uniform(-1, 1), random.uniform(-3, -1),
                    EARTH_COLOR, random.randint(3, 5), 14, gravity=0.2
                ))
            if self.y <= self.owner.rect.centery - 30:
                self.state = "HOVERING"

        elif self.state == "HOVERING":
            target_x = self.owner.rect.centerx + (45 if self.owner.facing_right else -45)
            self.x += (target_x - self.x) * 0.15

        elif self.state == "LAUNCHED":
            self.x += self.vx
            self.y += self.vy
            
            particles.append(DynamicParticle(
                self.x, self.y, -self.vx * 0.1, -self.vy * 0.1,
                EARTH_DARK, random.randint(3, 6), 10, gravity=0.1
            ))

            if not (0 <= self.x <= WIDTH and 0 <= self.y <= HEIGHT) or self.y >= GROUND_Y:
                self.explode(particles)

    def explode(self, particles):
        self.active = False
        for _ in range(25):
            a = random.uniform(0, math.pi * 2)
            spd = random.uniform(2, 9)
            particles.append(DynamicParticle(
                self.x, self.y, math.cos(a) * spd, math.sin(a) * spd,
                EARTH_COLOR, random.randint(4, 8), 20, gravity=0.3
            ))

    def draw(self, surface):
        pts = [(self.x + px, self.y + py) for px, py in self.base_points]
        pygame.draw.polygon(surface, EARTH_COLOR, pts)
        pygame.draw.polygon(surface, EARTH_DARK, pts, width=3)


class Fireball:
    def __init__(self, x, y, tx, ty):
        self.x, self.y = x, y
        angle = math.atan2(ty - y, tx - x)
        speed = 22
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.active = True

    def explode(self, particles):
        self.active = False
        for _ in range(30):
            a = random.uniform(0, math.pi * 2)
            spd = random.uniform(3, 11)
            particles.append(DynamicParticle(
                self.x, self.y, math.cos(a) * spd, math.sin(a) * spd,
                random.choice([FIRE_CORE, FIRE_MID, FIRE_DARK]), random.randint(4, 9), 18, gravity=-0.08
            ))

    def update(self, particles):
        self.x += self.vx
        self.y += self.vy
        
        for _ in range(3):
            particles.append(DynamicParticle(
                self.x + random.uniform(-6, 6), self.y + random.uniform(-6, 6),
                -self.vx * 0.2 + random.uniform(-1, 1), -self.vy * 0.2 + random.uniform(-1, 1),
                random.choice([FIRE_CORE, FIRE_MID]), random.randint(3, 6), 12, gravity=-0.1
            ))

        if not (0 <= self.x <= WIDTH and 0 <= self.y <= HEIGHT) or self.y >= GROUND_Y:
            self.explode(particles)

    def draw(self, surface):
        pygame.draw.circle(surface, FIRE_DARK, (int(self.x), int(self.y)), 15)
        pygame.draw.circle(surface, FIRE_MID, (int(self.x), int(self.y)), 10)
        pygame.draw.circle(surface, FIRE_CORE, (int(self.x), int(self.y)), 5)


class FireBreatheStream:
    def __init__(self, x, y, facing_right):
        self.x = x
        self.y = y
        self.facing_right = facing_right
        self.lifetime = 35
        self.active = True

    def update(self, player, particles):
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.active = False
            return

        dir_x = 1 if self.facing_right else -1
        self.x = player.rect.centerx + dir_x * 20
        self.y = player.rect.centery - 10

        for _ in range(5):
            spread_angle = random.uniform(-0.35, 0.35)
            base_angle = 0 if self.facing_right else math.pi
            angle = base_angle + spread_angle
            speed = random.uniform(6, 16)
            
            particles.append(DynamicParticle(
                self.x, self.y,
                math.cos(angle) * speed,
                math.sin(angle) * speed + random.uniform(-0.5, 0.5),
                random.choice([FIRE_CORE, FIRE_MID, FIRE_DARK]),
                random.randint(5, 11),
                lifetime=random.randint(12, 22),
                gravity=-0.05
            ))

    def draw(self, surface):
        pass


class WindWisp:
    def __init__(self, x, y, vx, vy, length=28, width=2):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.length = length
        self.width = width
        self.lifetime = random.randint(12, 20)
        self.max_lifetime = self.lifetime
        self.offset_phase = random.uniform(0, math.pi * 2)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.95
        self.vy *= 0.95
        self.lifetime -= 1

    def draw(self, surface):
        if self.lifetime <= 0: return
        alpha = int(160 * (self.lifetime / self.max_lifetime))
        
        angle = math.atan2(self.vy, self.vx)
        perp_angle = angle + math.pi / 2
        
        pts = []
        segments = 5
        for i in range(segments):
            progress = i / (segments - 1)
            dist = progress * self.length
            wave = math.sin(self.offset_phase + progress * 4) * (3.5 * (1 - progress))
            
            px = self.x - math.cos(angle) * dist + math.cos(perp_angle) * wave
            py = self.y - math.sin(angle) * dist + math.sin(perp_angle) * wave
            pts.append((px, py))

        if len(pts) >= 2:
            pygame.draw.lines(surface, (230, 245, 255, alpha), False, pts, self.width)


class RealisticAirBlast:
    def __init__(self, x, y, tx, ty):
        self.x, self.y = x, y
        self.angle = math.atan2(ty - y, tx - x)
        speed = 26
        self.vx = math.cos(self.angle) * speed
        self.vy = math.sin(self.angle) * speed
        self.active = True

    def explode(self, wind_wisps, particles):
        self.active = False
        for _ in range(16):
            a = random.uniform(0, math.pi * 2)
            spd = random.uniform(4, 12)
            wind_wisps.append(WindWisp(
                self.x, self.y, math.cos(a) * spd, math.sin(a) * spd,
                length=random.randint(22, 40), width=random.randint(1, 3)
            ))
        for _ in range(8):
            a = random.uniform(0, math.pi * 2)
            spd = random.uniform(2, 7)
            particles.append(DynamicParticle(
                self.x, self.y, math.cos(a) * spd, math.sin(a) * spd,
                random.choice([AIR_DEBRIS, LEAF_COLOR]), random.randint(2, 4), 16
            ))

    def update(self, wind_wisps, particles):
        self.x += self.vx
        self.y += self.vy

        perp_angle = self.angle + math.pi / 2
        for _ in range(2):
            offset = random.uniform(-20, 20)
            ox = self.x + math.cos(perp_angle) * offset
            oy = self.y + math.sin(perp_angle) * offset
            
            wind_wisps.append(WindWisp(
                ox, oy, self.vx * 0.4 + random.uniform(-1.5, 1.5), self.vy * 0.4 + random.uniform(-1.5, 1.5),
                length=random.randint(28, 50), width=random.randint(1, 2)
            ))

        if random.random() < 0.5:
            particles.append(DynamicParticle(
                self.x + random.uniform(-12, 12), self.y + random.uniform(-12, 12),
                self.vx * 0.2, self.vy * 0.2,
                random.choice([LEAF_COLOR, AIR_DEBRIS]), random.randint(2, 3), 14
            ))

        if not (0 <= self.x <= WIDTH and 0 <= self.y <= HEIGHT) or self.y >= GROUND_Y:
            self.explode(wind_wisps, particles)

    def draw(self, surface):
        perp_angle = self.angle + math.pi / 2
        cos_p, sin_p = math.cos(perp_angle), math.sin(perp_angle)
        cos_a, sin_a = math.cos(self.angle), math.sin(self.angle)

        length, width = 65, 16
        
        p_head = (self.x + cos_a * 12, self.y + sin_a * 12)
        p_left = (self.x - cos_a * length + cos_p * width, self.y - sin_a * length + sin_p * width)
        p_right = (self.x - cos_a * length - cos_p * width, self.y - sin_a * length - sin_p * width)

        pygame.draw.polygon(surface, (220, 240, 255, 45), [p_head, p_left, p_right])
        pygame.draw.polygon(surface, (255, 255, 255, 80), [
            (self.x + cos_a * 8, self.y + sin_a * 8),
            (self.x - cos_a * (length * 0.6) + cos_p * (width * 0.4), self.y - sin_a * (length * 0.6) + sin_p * (width * 0.4)),
            (self.x - cos_a * (length * 0.6) - cos_p * (width * 0.4), self.y - sin_a * (length * 0.6) - sin_p * (width * 0.4))
        ])


class TargetBlock:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 40, 40)
        self.active = True

    def draw(self, surface):
        if self.active:
            pygame.draw.rect(surface, TARGET_COLOR, self.rect, border_radius=4)
            pygame.draw.rect(surface, (210, 100, 210), self.rect, width=2, border_radius=4)


def select_element_screen(font_large, font_small):
    cards = [
        {"name": "WATER", "color": WATER_BODY, "rect": pygame.Rect(50, 200, 190, 260), "desc": "Grab Water from Lake\n[W] Freeze Ice Shield\n[E] Shoot Ice Spear"},
        {"name": "EARTH", "color": EARTH_COLOR, "rect": pygame.Rect(280, 200, 190, 260), "desc": "Summon Boulder Shields\n& Launch Earth Blasts"},
        {"name": "FIRE", "color": FIRE_MID, "rect": pygame.Rect(510, 200, 190, 260), "desc": "Hurl Fireballs,\n[SHIFT] Fire Breathe Stream"},
        {"name": "AIR", "color": (180, 225, 245), "rect": pygame.Rect(740, 200, 190, 260), "desc": "Realistic Wind Currents,\nBreeze Waves & Air Glide"}
    ]

    selected = None
    while selected is None:
        clock.tick(60)
        mx, my = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for card in cards:
                    if card["rect"].collidepoint(mx, my):
                        selected = card["name"]

        screen.fill(BG_COLOR)
        title = font_large.render("CHOOSE YOUR BENDING ELEMENT", True, TEXT_COLOR)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 80))

        for card in cards:
            is_hover = card["rect"].collidepoint(mx, my)
            pygame.draw.rect(screen, PANEL_BG, card["rect"], border_radius=12)
            border_c = HOVER_BORDER if is_hover else card["color"]
            pygame.draw.rect(screen, border_c, card["rect"], width=3, border_radius=12)
            name_surf = font_large.render(card["name"], True, card["color"])
            screen.blit(name_surf, (card["rect"].centerx - name_surf.get_width() // 2, card["rect"].y + 30))
            lines = card["desc"].split("\n")
            for i, line in enumerate(lines):
                line_surf = font_small.render(line, True, TEXT_COLOR)
                screen.blit(line_surf, (card["rect"].centerx - line_surf.get_width() // 2, card["rect"].y + 120 + i * 22))

        pygame.display.flip()

    return selected


def main():
    font_large = pygame.font.SysFont(None, 42)
    font_small = pygame.font.SysFont(None, 22)

    chosen_element = select_element_screen(font_large, font_small)

    player = Player(150, GROUND_Y - 50)
    cd = CooldownTracker()

    floating_rocks, water_orbs, ice_shields, ice_spears, fireballs, fire_breathes, airblasts, particles, wind_wisps = [], [], [], [], [], [], [], [], []
    targets = [TargetBlock(350 + i * 50, GROUND_Y - 40 - (i % 2) * 45) for i in range(4)]
    held_orb = None

    running = True
    while running:
        clock.tick(60)
        mx, my = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    chosen_element = select_element_screen(font_large, font_small)
                    held_orb = None
                    water_orbs.clear(); ice_shields.clear(); ice_spears.clear(); floating_rocks.clear(); fireballs.clear(); fire_breathes.clear(); airblasts.clear(); wind_wisps.clear(); particles.clear()

                if event.key == pygame.K_SPACE and player.is_grounded:
                    player.vy = -12

                elif chosen_element == "FIRE" and event.key in [pygame.K_LSHIFT, pygame.K_RSHIFT]:
                    if cd.is_ready("fire_breathe"):
                        cd.set_cooldown("fire_breathe", 1500)
                        fire_breathes.append(FireBreatheStream(player.rect.centerx, player.rect.centery, player.facing_right))

                elif chosen_element == "WATER":
                    if event.key == pygame.K_w and held_orb:
                        if held_orb.tether_active:
                            held_orb.freeze_into_shield(ice_shields, particles)
                    elif event.key == pygame.K_e and held_orb:
                        if cd.is_ready("ice_spear"):
                            cd.set_cooldown("ice_spear", 600)
                            ice_spears.append(IceSpear(held_orb.x, held_orb.y, mx, my))
                            held_orb.active = False
                            held_orb = None

                elif chosen_element == "EARTH" and event.key in [pygame.K_LSHIFT, pygame.K_RSHIFT]:
                    if cd.is_ready("earth_summon"):
                        if not any(r.state in ["RISING", "HOVERING"] for r in floating_rocks):
                            cd.set_cooldown("earth_summon", 1500)
                            floating_rocks.append(FloatingEarth(player))

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if chosen_element == "AIR" and event.button == 1:
                    if cd.is_ready("air_blast"):
                        cd.set_cooldown("air_blast", 400)
                        airblasts.append(RealisticAirBlast(player.rect.centerx, player.rect.centery, mx, my))

                elif chosen_element == "AIR" and event.button == 3:
                    if cd.is_ready("air_burst"):
                        cd.set_cooldown("air_burst", 800)
                        for _ in range(20):
                            a = random.uniform(0, math.pi * 2)
                            spd = random.uniform(4, 11)
                            wind_wisps.append(WindWisp(
                                player.rect.centerx, player.rect.centery,
                                math.cos(a) * spd, math.sin(a) * spd,
                                length=random.randint(20, 38)
                            ))

                elif chosen_element == "FIRE" and event.button == 1:
                    if cd.is_ready("fireball"):
                        cd.set_cooldown("fireball", 350)
                        fireballs.append(Fireball(player.rect.centerx, player.rect.centery, mx, my))

                elif chosen_element == "EARTH" and event.button == 1:
                    hovering_rocks = [r for r in floating_rocks if r.state in ["HOVERING", "RISING"]]
                    if hovering_rocks and cd.is_ready("earth_launch"):
                        cd.set_cooldown("earth_launch", 500)
                        hovering_rocks[0].launch(mx, my)

                elif chosen_element == "WATER" and event.button == 3:
                    if LAKE_RECT.collidepoint(mx, my) and math.hypot(mx - player.rect.centerx, my - player.rect.centery) < 260:
                        if cd.is_ready("water_grab"):
                            held_orb = DynamicWaterOrb(mx, my)
                            water_orbs.append(held_orb)

            elif event.type == pygame.MOUSEBUTTONUP:
                if chosen_element == "WATER" and event.button == 3 and held_orb:
                    if held_orb.active and held_orb.state == "HELD":
                        cd.set_cooldown("water_grab", 800)
                        held_orb.launch(mx, my)
                    held_orb = None

        keys = pygame.key.get_pressed()
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            player.vx = -5
            player.facing_right = False
        elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            player.vx = 5
            player.facing_right = True
        else:
            player.vx = 0

        player.update(keys, chosen_element, wind_wisps, particles)

        if held_orb:
            if held_orb.active and held_orb.state == "HELD":
                held_orb.update_held(mx, my, player, particles)
            else:
                held_orb = None

        for r in floating_rocks: r.update(particles)
        for wo in water_orbs: wo.update(particles)
        for shield in ice_shields: shield.update(particles)
        for spear in ice_spears: spear.update(particles)
        for fb in fireballs: fb.update(particles)
        for fbreathe in fire_breathes: fbreathe.update(player, particles)
        for a in airblasts: a.update(wind_wisps, particles)
        for w in wind_wisps: w.update()
        for p in particles: p.update()

        particles = [p for p in particles if p.lifetime > 0]
        wind_wisps = [w for w in wind_wisps if w.lifetime > 0]
        floating_rocks = [r for r in floating_rocks if r.active]
        water_orbs = [wo for wo in water_orbs if wo.active]
        ice_shields = [s for s in ice_shields if s.active]
        ice_spears = [s for s in ice_spears if s.active]
        fireballs = [fb for fb in fireballs if fb.active]
        fire_breathes = [fbreathe for fbreathe in fire_breathes if fbreathe.active]
        airblasts = [a for a in airblasts if a.active]

        # Collisions
        for target in targets:
            if not target.active: continue
            for a in airblasts:
                if target.rect.colliderect(pygame.Rect(a.x - 20, a.y - 20, 40, 40)):
                    target.active = False; a.explode(wind_wisps, particles)
            for fb in fireballs:
                if target.rect.colliderect(pygame.Rect(fb.x - 15, fb.y - 15, 30, 30)):
                    target.active = False; fb.explode(particles)
            for fbreathe in fire_breathes:
                if target.rect.colliderect(pygame.Rect(fbreathe.x - 10, fbreathe.y - 20, 60, 40)):
                    target.active = False
            for r in floating_rocks:
                if r.state == "LAUNCHED" and target.rect.colliderect(pygame.Rect(r.x - 18, r.y - 18, 36, 36)):
                    target.active = False; r.explode(particles)
            for wo in water_orbs:
                if wo.state == "LAUNCHED" and target.rect.colliderect(pygame.Rect(wo.x - 18, wo.y - 18, 36, 36)):
                    target.active = False; wo.explode(particles)
            for spear in ice_spears:
                if target.rect.colliderect(pygame.Rect(spear.x - 15, spear.y - 15, 30, 30)):
                    target.active = False; spear.shatter(particles)

        # RENDERING
        screen.fill(BG_COLOR)
        pygame.draw.rect(screen, GROUND_COLOR, (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))
        pygame.draw.rect(screen, WATER_DARK, LAKE_RECT)
        pygame.draw.rect(screen, WATER_HIGHLIGHT, LAKE_RECT, width=2)

        for target in targets: target.draw(screen)
        for r in floating_rocks: r.draw(screen)
        for wo in water_orbs: wo.draw(screen)
        for shield in ice_shields: shield.draw(screen)
        for spear in ice_spears: spear.draw(screen)
        for fb in fireballs: fb.draw(screen)

        alpha_overlay.fill((0, 0, 0, 0))
        for w in wind_wisps: w.draw(alpha_overlay)
        for a in airblasts: a.draw(alpha_overlay)
        screen.blit(alpha_overlay, (0, 0))

        for p in particles: p.draw(screen)
        player.draw(screen)

        # HUD & CONTROL GUIDES
        hud = [f"CURRENT ELEMENT: {chosen_element} (Press [TAB] to switch)"]
        if chosen_element == "WATER":
            hud += [
                "HOLD RIGHT-CLICK (on Lake): Grab Water Orb",
                "PRESS [W] (While Tethered): Freeze into Ice Shield",
                "PRESS [E] (While Holding Water): Shoot Ice Spear",
                "RELEASE RIGHT-CLICK: Launch Water Orb"
            ]
        elif chosen_element == "EARTH":
            hud += ["PRESS [SHIFT]: Summon Earth Shield", "LEFT-CLICK: Launch Earth Shield"]
        elif chosen_element == "FIRE":
            hud += ["LEFT-CLICK: Cast Fireball", "PRESS [SHIFT]: Fire Breathe Stream"]
        elif chosen_element == "AIR":
            hud += ["LEFT-CLICK: Fluid Wind Stream", "RIGHT-CLICK: Wind Blast Burst", "HOLD SPACE (In Air): Air Glide Cushion"]

        for i, text in enumerate(hud):
            txt_surf = font_small.render(text, True, HOVER_BORDER if i == 0 else TEXT_COLOR)
            screen.blit(txt_surf, (10, 10 + i * 20))

        # COOLDOWN UI
        cd_bars = []
        if chosen_element == "FIRE":
            cd_bars = [("Fireball", cd.get_progress("fireball")), ("Fire Breathe", cd.get_progress("fire_breathe"))]
        elif chosen_element == "EARTH":
            cd_bars = [("Summon Rock", cd.get_progress("earth_summon"))]
        elif chosen_element == "WATER":
            cd_bars = [("Water Launch", cd.get_progress("water_grab")), ("Ice Spear", cd.get_progress("ice_spear"))]
        elif chosen_element == "AIR":
            cd_bars = [("Wind Stream", cd.get_progress("air_blast")), ("Wind Burst", cd.get_progress("air_burst"))]

        ui_x = WIDTH - 210
        for idx, (label, prog) in enumerate(cd_bars):
            ui_y = 15 + idx * 30
            pygame.draw.rect(screen, PANEL_BG, (ui_x, ui_y, 190, 22), border_radius=4)
            pygame.draw.rect(screen, CD_BG, (ui_x + 80, ui_y + 4, 100, 14), border_radius=3)
            
            fill_width = int(100 * prog)
            fill_color = CD_READY if prog >= 1.0 else HOVER_BORDER
            if fill_width > 0:
                pygame.draw.rect(screen, fill_color, (ui_x + 80, ui_y + 4, fill_width, 14), border_radius=3)

            lbl_surf = font_small.render(label, True, TEXT_COLOR)
            screen.blit(lbl_surf, (ui_x + 5, ui_y + 3))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()