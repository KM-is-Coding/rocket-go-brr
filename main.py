import json
import sys
from os.path import dirname, exists, join
from random import randint

import raylib as rl
from pyray import *

def asset_path(*parts):
    base = getattr(sys, "_MEIPASS", dirname(__file__))
    return join(base, *parts)

from pathlib import Path

def get_highscore_path() -> str:
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "RocketBrrr"
    elif getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent
    base.mkdir(parents=True, exist_ok=True)
    return str(base / "highscore.json")

HIGHSCORE_FILE = get_highscore_path()
APP_DIR = dirname(sys.executable) if getattr(sys, "frozen", False) else dirname(__file__)

def load_highscore():
    if exists(HIGHSCORE_FILE):
        try:
            with open(HIGHSCORE_FILE, "r") as f:
                return json.load(f).get("highscore", 0)
        except (json.JSONDecodeError, OSError):
            return 0
    return 0

def save_highscore(new_score):
    with open(HIGHSCORE_FILE, "w") as f:
        json.dump({"highscore": new_score}, f)

game_on = True
paused = False

screen_width, screen_height = 800, 800
bullets = []
meteors = []

score = 0
lives = 3
high_score = load_highscore()

init_window(screen_width, screen_height, "haha rocket go brrr")
init_audio_device()

start_time = get_time()
speed_multiplier = 1.0

class Timer:
    def __init__(self, duration:float, self_start = False, repeats=False, funcs=None) -> None:
        self.duration = duration
        self.self_start = self_start
        self.repeats = repeats
        self.funcs = funcs
        self.activated = False
        self.start_time = 0

        if self_start:
           self.activate()

    def activate(self):
        self.activated = True
        self.start_time = get_time()

    def deactivate(self):
        self.activated = False
        self.start_time = 0
        if self.repeats:
            self.activate()

    def update(self):
        if get_time() - self.start_time > self.duration and self.activated:
            if self.funcs and self.activated:
                self.funcs()
            self.deactivate()

class Player:
    def __init__(self, pos) -> None:
        self.pos = pos
        self.dirn = Vector2()
        self.shot = 0

        self.exploded = False
        self.explosion_done = False

        self.speed = 200
        self.dim = 75

        self.texture = load_texture(asset_path("sprites", "rocket_brrr-haha.png"))
        self.texture_source = Rectangle(0, 0, self.texture.width, self.texture.height)
        self.rect = Rectangle(pos.x, pos.y, self.dim, self.dim)
        self.test = []

        self.frame_num = 0
        self.hitbox = Rectangle(self.pos.x+10, self.pos.y+10, self.dim-23, self.dim-23)

    def draw(self):
        if not self.explosion_done:
            draw_texture_pro(self.texture, self.texture_source, self.rect, Vector2(), 0, WHITE)

    def update(self, dt):
        self.dirn.x = int(is_key_down(rl.KEY_RIGHT)) - int(is_key_down(rl.KEY_LEFT))
        self.dirn.y = int(is_key_down(rl.KEY_DOWN)) - int(is_key_down(rl.KEY_UP))
        self.dirn = vector2_normalize(self.dirn)

        self.pos.x += self.dirn.x * self.speed * dt
        self.pos.y += self.dirn.y * self.speed * dt

        self.rect = Rectangle(self.pos.x, self.pos.y, self.dim, self.dim)
        self.hitbox = Rectangle(self.pos.x+20, self.pos.y+10, self.dim-40, self.dim-23)

        self.shot = int(is_key_pressed(rl.KEY_SPACE))
        if self.shot == 1:
            self.shoot(self.pos.x, self.pos.y)

        if self.pos.x > screen_width + 30 or self.pos.x < 0 - 30 or self.pos.y > screen_height + 30 or self.pos.y < 0 - 30:
            self.crash()



    def shoot(self, x, y):
        self.test = [x, y]
        bull = Bullet(Vector2(x + self.rect.width//2 - 5, y))
        play_sound(powpow_sound)
        bullets.append(bull)

    def check_crash(self, meteors:list):
        global lives
        for meteor in meteors:
            if not meteor.exploded and check_collision_recs(self.hitbox, meteor.hitbox):
                meteor.go_boom(False)
                play_sound(hurt)
                lives -= 1
                if lives <= 0:
                    lives = 0
                    self.crash()

    def crash(self):
        play_sound(boom)
        global paused, high_score
        paused = True
        self.exploded = True
        self.explode()
        if score > high_score:
            high_score = score
            save_highscore(high_score)


    def explode(self):
        if self.exploded:
            dt = get_frame_time()
            frame_size = 75
            animate_speed = 20
            explode_pos = self.pos

            self.frame_num += animate_speed * dt
            current_frame = int(self.frame_num)

            if current_frame >= 7:
                self.explosion_done = True
                return

            source_rec = Rectangle(
                current_frame * frame_size,
                0,
                frame_size,
                frame_size
            )
            dest = Rectangle(explode_pos.x + 50, explode_pos.y + 50, 100, 100)
            draw_texture_pro(boomboom_spritesheet, source_rec, dest, Vector2(50, 50), 0, WHITE)

rocket = Player(Vector2(350, 490))

bullet_texture = load_texture(asset_path("sprites", "peow.png"))
heart = load_texture(asset_path("sprites", "heart.png"))

class Bullet:
    def __init__(self, spaw_pos) -> None:
        self.spawn_pos = spaw_pos
        self.pos = spaw_pos
        self.offscreen = False
        self.alive = True

        self.speed = 300
        self.dim = Vector2(15, 40)

        self.texture = bullet_texture
        self.texture_source = Rectangle(0, 0, self.texture.width, self.texture.height)

        self.rect = Rectangle(self.pos.x, self.pos.y, self.dim.x, self.dim.y)
        self.hitbox = Rectangle(self.pos.x, self.pos.y, self.dim.x, self.dim.y)

    def draw(self):
        draw_texture_pro(self.texture, self.texture_source, self.rect, Vector2(), 0, WHITE)

    def update(self, dt):
        if not self.offscreen:
            self.pos.y -= self.speed * dt
        if self.pos.y < -100:
            self.offscreen = True
        self.rect = Rectangle(self.spawn_pos.x, self.pos.y, self.dim.x, self.dim.y)
        self.hitbox = Rectangle(self.spawn_pos.x, self.pos.y, self.dim.x, self.dim.y)

class Meteor:
    def __init__(self, speed_mult=1.0):
        self.pos = Vector2(randint(100, screen_width-200), -360)
        self.texture_num = randint(1, 3)
        self.texture = meteor_textures[self.texture_num-1]

        self.offscreen = False
        self.speed = Vector2(randint(0, 15), randint(130, 155)*speed_mult)
        self.dim = randint(200, 300)

        self.texture_source = Rectangle(0, 0, self.texture.width, self.texture.height)
        self.rect = Rectangle(self.pos.x, self.pos.y, self.dim, self.dim)

        self.hitbox = Rectangle(self.pos.x+25, self.pos.y+25, self.dim-50, self.dim-50)

        self.frame_num = 0
        self.exploded = False
        self.explosion_done = False

    def draw(self):
        if not self.offscreen and not self.exploded:
            draw_texture_pro(self.texture, self.texture_source, self.rect, Vector2(), 0, WHITE)

    def update(self, dt):
        if not self.offscreen:
            self.pos.x += self.speed.x * dt
            self.pos.y += self.speed.y * dt

            self.rect = Rectangle(self.pos.x, self.pos.y, self.dim, self.dim)
            self.hitbox = Rectangle(self.pos.x+70, self.pos.y+50, self.dim-(300//self.dim * 135), self.dim-(300//self.dim * 130))

            if self.pos.y > screen_height + self.dim:
                self.offscreen = True

    def go_boom(self, sound=True):
        self.exploded = True
        if sound:
            play_sound(boom)
        self.explode()

    def explode(self):
        if self.exploded:
            dt = get_frame_time()
            frame_size = 75
            animate_speed = 20
            explode_pos = self.pos

            self.frame_num += animate_speed * dt
            current_frame = int(self.frame_num)

            if current_frame >= 7:
                self.explosion_done = True
                return

            source_rec = Rectangle(
                current_frame * frame_size,
                0,
                frame_size,
                frame_size
            )
            dest = Rectangle(explode_pos.x + 80, explode_pos.y + 60, self.dim, self.dim)
            draw_texture_pro(boomboom_spritesheet, source_rec, dest, Vector2(50, 50), 0, WHITE)

def spawn_meteor():
    m = Meteor(speed_multiplier)
    meteors.append(m)

def check_shootrock():
    for bullet in bullets:
        for meteor in meteors:
            if not meteor.exploded and not bullet.offscreen and check_collision_recs(bullet.hitbox, meteor.hitbox):
                global score
                score += 1
                meteor.go_boom()
                bullet.offscreen = True

def draw_hearts():
    heart_size = 40

    pos = Vector2()
    pos.y = 30

    source_rect = Rectangle(0, 0, heart.width, heart.height)
    origin = Vector2(heart_size//2, heart_size//2)

    for i in range(1, lives+1):
        pos.x = screen_width - heart_size * i - 10
        dest_rect = Rectangle(pos.x, pos.y, heart_size, heart_size)
        draw_texture_pro(heart, source_rect, dest_rect, origin, 0, RED)

def reset_game():
    global paused, score, lives, bullets, meteors, start_time, speed_multiplier
    paused = False
    score = 0
    lives = 3
    bullets = []
    meteors = []
    start_time = get_time()
    speed_multiplier = 1.0

    rocket.pos = Vector2(350, 490)
    rocket.dirn = Vector2()
    rocket.rect = Rectangle(rocket.pos.x, rocket.pos.y, rocket.dim, rocket.dim)
    rocket.hitbox = Rectangle(rocket.pos.x+20, rocket.pos.y+10, rocket.dim-40, rocket.dim-23)
    rocket.exploded = False
    rocket.explosion_done = False
    rocket.frame_num = 0

    meteor_timer.duration = 1
    meteor_timer.activate()


meteor_textures = [
    load_texture(asset_path("sprites", f"{i}-aster.png")) for i in range(1, 4)
]
boomboom_spritesheet = load_texture(asset_path("sprites", "BOOMBOOM.png"))
bg = load_texture(asset_path("sprites", "bg.jpg"))
music = load_music_stream(asset_path("sprites", "bg go brrr.wav"))
powpow_sound = load_sound(asset_path("sprites", "powpow.wav"))
boom = load_sound(asset_path("sprites", "boom.wav"))
hurt = load_sound(asset_path("sprites", "hurt.wav"))


set_sound_volume(powpow_sound, 0.2)
play_music_stream(music)

#camera
cam = Camera2D()
cam.zoom = 1

#Timer for meteors
meteor_time = 1
meteor_timer = Timer(meteor_time, True, True, spawn_meteor)

#Replay button rectangle
replay_btn = Rectangle(screen_width // 2 - 90, screen_height // 2 + 65, 180, 50)

while not window_should_close() and game_on:
    #updates
    if not paused:
        dt = get_frame_time()
        elapsed = get_time() - start_time

        meteor_timer.duration = max(0.25, 1.0 - (elapsed * 0.02 ))
        speed_multiplier = min(2.5, 1.0 + elapsed * 0.02)

        rocket.update(dt)

        for bullet in bullets:
            bullet.update(dt)

        for meteor in meteors:
            if not meteor.exploded:
                meteor.update(dt)

        rocket.check_crash(meteors)
        check_shootrock()

        meteor_timer.update()
        #music
        update_music_stream(music)
    else:
        mouse_pos = get_mouse_position()
        if (check_collision_point_rec(mouse_pos, replay_btn) and is_mouse_button_pressed(rl.MOUSE_BUTTON_LEFT)) or is_key_pressed(rl.KEY_R):
            reset_game()

    #cleaning up
    bullets = [b for b in bullets if not b.offscreen]
    meteors = [m for m in meteors if not m.offscreen and not m.explosion_done]

    #drawing
    begin_drawing()
    begin_mode_2d(cam)
    clear_background(BLACK)
    draw_texture(bg, 0, 0, (176, 175, 174))


    for bullet in bullets:
        bullet.draw()

    for meteor in meteors:
        meteor.draw()
        meteor.explode()
        # draw_rectangle_lines_ex(meteor.hitbox, 10, RED)

    rocket.draw()
    rocket.explode()

    if not paused:
        draw_text(str("SCORE: " + str(score)), 10, 10, 25, WHITE)
        draw_hearts()
    if paused:
        draw_rectangle(0, 0, screen_width, screen_height, fade(BLACK, 0.4))
        draw_text(str("SCORE: " + str(score)), screen_width//2 - 100, screen_height//2 - 10, 25, WHITE)
        draw_text(f"HIGH SCORE: {high_score}", screen_width // 2 - 100, screen_height // 2 + 15, 25, YELLOW)

        btn_hovered = check_collision_point_rec(get_mouse_position(), replay_btn)
        btn_color = (255, 215, 0, 255) if btn_hovered else WHITE
        draw_rectangle_rec(replay_btn, btn_color)
        draw_rectangle_lines_ex(replay_btn, 3, BLACK)
        draw_text("REPLAY", int(replay_btn.x + 42), int(replay_btn.y + 13), 25, BLACK)
    #DEBUG
    # draw_text(str("   X:" + str(int(rocket.pos.x)) + "   Y:" + str(int(rocket.pos.y))), 0, 0, 20, WHITE)
    # if rocket.shot == 1:
    #     print("HAHAHAHA")
    # draw_text(str(rocket.test), 0, 0, 30, WHITE)
    end_mode_2d()
    end_drawing()

close_audio_device()
close_window()
