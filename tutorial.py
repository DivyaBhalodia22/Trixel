import os
import pygame
import json
import random
import re
import numpy as np
import pandas as pd
from os import listdir
from os.path import isfile, join
from datetime import datetime
import matplotlib.pyplot as plt
from io import BytesIO

pygame.init()
pygame.mixer.init()

# Constants
WIDTH, HEIGHT = 1500, 900
FPS = 60
PLAYER_VEL = 5
TILE_SIZE = 96

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
PURPLE = (128, 0, 128)
ORANGE = (255, 165, 0)
GRAY = (200, 200, 200)
LIGHT_BLUE = (173, 216, 230)

# Create window
window = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Data Platformer Adventure")

# Load sounds
try:
    jump_sound = pygame.mixer.Sound(join("assets", "Sounds", "jump.wav"))
    coin_sound = pygame.mixer.Sound(join("assets", "Sounds", "coin.wav"))
    hurt_sound = pygame.mixer.Sound(join("assets", "Sounds", "hurt.wav"))
    victory_sound = pygame.mixer.Sound(join("assets", "Sounds", "victory.wav"))
    game_over_sound = pygame.mixer.Sound(join("assets", "Sounds", "game_over.wav"))
except:
    # Create placeholder sounds if files not found
    def make_beep_sound(freq, duration):
        sample_rate = 44100
        samples = np.arange(duration * sample_rate)
        sound = np.sin(2 * np.pi * freq * samples / sample_rate)
        sound = np.clip(sound * 32767, -32768, 32767).astype(np.int16)
        return pygame.mixer.Sound(buffer=sound)
    
    jump_sound = make_beep_sound(523, 0.1)
    coin_sound = make_beep_sound(1046, 0.1)
    hurt_sound = make_beep_sound(220, 0.3)
    victory_sound = make_beep_sound(1046, 0.5)
    game_over_sound = make_beep_sound(110, 1.0)

# User data storage (simplified version - in a real game you'd use a database)
USER_DATA_FILE = "user_data.json"

class UserData:
    def __init__(self):
        self.data = self.load_data()
        
    def load_data(self):
        if os.path.exists(USER_DATA_FILE):
            with open(USER_DATA_FILE, 'r') as f:
                try:
                    return json.load(f)
                except:
                    return {}
        return {}
    
    def save_data(self):
        with open(USER_DATA_FILE, 'w') as f:
            json.dump(self.data, f, indent=2)
    
    def add_user(self, username):
        if username not in self.data:
            self.data[username] = {
                "created_at": datetime.now().isoformat(),
                "levels_completed": 0,
                "total_coins": 0,
                "play_time": 0,
                "level_progress": {
                    "level1": {"completed": False, "coins": 0, "time": 0},
                    "level2": {"completed": False, "coins": 0, "time": 0},
                    "level3": {"completed": False, "coins": 0, "time": 0},
                }
            }
            self.save_data()
            return True
        return False
    
    def update_user_stats(self, username, level, coins, time):
        if username in self.data:
            self.data[username]["total_coins"] += coins
            self.data[username]["play_time"] += time
            self.data[username]["level_progress"][f"level{level}"]["coins"] = coins
            self.data[username]["level_progress"][f"level{level}"]["time"] = time
            self.data[username]["level_progress"][f"level{level}"]["completed"] = True
            self.data[username]["levels_completed"] = sum(
                1 for lvl in self.data[username]["level_progress"].values() if lvl["completed"]
            )
            self.save_data()
            return True
        return False
    
    def get_user_stats(self, username):
        return self.data.get(username, None)
    
    def visualize_user_stats(self, username):
        if username not in self.data:
            return None
            
        stats = self.data[username]
        level_data = stats["level_progress"]
        
        # Create a figure
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        
        # Plot coins per level
        levels = sorted(level_data.keys())
        coins = [level_data[lvl]["coins"] for lvl in levels]
        ax1.bar(levels, coins, color=['blue', 'green', 'orange'])
        ax1.set_title('Coins Collected per Level')
        ax1.set_ylabel('Coins')
        
        # Plot time per level
        times = [level_data[lvl]["time"] for lvl in levels]
        ax2.bar(levels, times, color=['blue', 'green', 'orange'])
        ax2.set_title('Completion Time per Level')
        ax2.set_ylabel('Time (seconds)')
        
        plt.tight_layout()
        
        # Convert plot to pygame surface
        buf = BytesIO()
        plt.savefig(buf, format='png')
        buf.seek(0)
        plt.close()
        
        return pygame.image.load(buf)

user_data = UserData()

class Button:
    def __init__(self, x, y, width, height, text, color=BLUE, hover_color=LIGHT_BLUE, 
                 text_color=WHITE, font_size=24, rounded=True):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.is_hovered = False
        self.font = pygame.font.SysFont("Arial", font_size)
        self.rounded = rounded
        self.border_radius = 10 if rounded else 0
        
    def draw(self, win):
        color = self.hover_color if self.is_hovered else self.color
        pygame.draw.rect(win, color, self.rect, border_radius=self.border_radius)
        pygame.draw.rect(win, BLACK, self.rect, 2, border_radius=self.border_radius)
        
        text_surface = self.font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        win.blit(text_surface, text_rect)
        
    def check_hover(self, pos):
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered
        
    def is_clicked(self, pos, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self.rect.collidepoint(pos)
        return False

class TextInput:
    def __init__(self, x, y, width, height, placeholder="", font_size=24):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = WHITE
        self.text = ""
        self.placeholder = placeholder
        self.active = False
        self.font = pygame.font.SysFont("Arial", font_size)
        self.cursor_visible = False
        self.cursor_timer = 0
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_RETURN:
                self.active = False
            elif event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            else:
                # Validate username (letters, numbers, underscores only)
                if re.match(r'^[\w]+$', event.unicode):
                    self.text += event.unicode
                    
    def update(self):
        # Blink cursor
        self.cursor_timer += 1
        if self.cursor_timer > 30:
            self.cursor_visible = not self.cursor_visible
            self.cursor_timer = 0
            
    def draw(self, win):
        # Draw the input box
        pygame.draw.rect(win, self.color, self.rect, 0)
        pygame.draw.rect(win, BLACK, self.rect, 2)
        
        # Draw text or placeholder
        if self.text or self.active:
            text_surface = self.font.render(self.text, True, BLACK)
            win.blit(text_surface, (self.rect.x + 5, self.rect.y + 5))
            
            # Draw cursor if active
            if self.active and self.cursor_visible:
                cursor_x = self.rect.x + 5 + text_surface.get_width()
                pygame.draw.line(win, BLACK, (cursor_x, self.rect.y + 5), 
                                 (cursor_x, self.rect.y + self.rect.height - 5), 2)
        else:
            text_surface = self.font.render(self.placeholder, True, (100, 100, 100))
            win.blit(text_surface, (self.rect.x + 5, self.rect.y + 5))

def flip(sprites):
    return [pygame.transform.flip(sprite, True, False) for sprite in sprites]

def load_sprite_sheets(dir1, dir2, width, height, direction=False):
    path = join("assets", dir1, dir2)
    try:
        images = [f for f in listdir(path) if isfile(join(path, f))]
    except:
        return {}
    
    all_sprites = {}
    
    for image in images:
        try:
            sprite_sheet = pygame.image.load(join(path, image)).convert_alpha()
        except:
            continue
            
        sprites = []
        for i in range(sprite_sheet.get_width() // width):
            surface = pygame.Surface((width, height), pygame.SRCALPHA, 32)
            rect = pygame.Rect(i * width, 0, width, height)
            surface.blit(sprite_sheet, (0, 0), rect)
            sprites.append(pygame.transform.scale2x(surface))
            
        if direction:
            all_sprites[image.replace(".png", "") + "_right"] = sprites
            all_sprites[image.replace(".png", "") + "_left"] = flip(sprites)
        else:
            all_sprites[image.replace(".png", "")] = sprites
            
    return all_sprites

def get_block(size):
    try:
        path = join("assets", "Terrain", "Terrain.png")
        image = pygame.image.load(path).convert_alpha()
        surface = pygame.Surface((size, size), pygame.SRCALPHA, 32)
        rect = pygame.Rect(96, 0, size, size)
        surface.blit(image, (0, 0), rect)
        return pygame.transform.scale2x(surface)
    except:
        surface = pygame.Surface((size, size), pygame.SRCALPHA, 32)
        pygame.draw.rect(surface, (0, 255, 0), (0, 0, size, size))
        pygame.draw.rect(surface, (0, 200, 0), (0, 0, size, size), 3)
        return pygame.transform.scale2x(surface)

def get_trap(size):
    try:
        path = join("assets", "Traps", "Spikes", "Idle.png")
        image = pygame.image.load(path).convert_alpha()
        surface = pygame.Surface((size, size), pygame.SRCALPHA, 32)
        rect = pygame.Rect(0, 0, size, size)
        surface.blit(image, (0, 0), rect)
        return pygame.transform.scale2x(surface)
    except:
        surface = pygame.Surface((size, size), pygame.SRCALPHA, 32)
        points = [(size//2, 0), (0, size), (size, size)]
        pygame.draw.polygon(surface, (255, 0, 0), points)
        return pygame.transform.scale2x(surface)

def get_finish_flag():
    try:
        path = join("assets", "Items", "Checkpoints", "End", "Flag.png")
        image = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale2x(image)
    except:
        flag = pygame.Surface((64, 128), pygame.SRCALPHA, 32)
        pygame.draw.rect(flag, (100, 100, 100), (20, 0, 8, 128))
        pygame.draw.polygon(flag, (255, 0, 0), [(28, 0), (60, 60), (28, 120)])
        return flag

def get_coin():
    try:
        path = join("assets", "Items", "Fruits", "Apple.png")
        image = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(image, (30, 30))
    except:
        coin = pygame.Surface((30, 30), pygame.SRCALPHA, 32)
        pygame.draw.circle(coin, (255, 215, 0), (15, 15), 15)
        pygame.draw.circle(coin, (255, 255, 0), (15, 15), 12)
        return coin

def get_background(name):
    try:
        image = pygame.image.load(join("assets", "Background", name))
    except:
        image = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            color = (100, 100, 255 - int(y/HEIGHT * 100))
            pygame.draw.line(image, color, (0, y), (WIDTH, y))
    
    _, _, width, height = image.get_rect()
    tiles = []
    for i in range(WIDTH // width + 1):
        for j in range(HEIGHT // height + 1):
            pos = (i * width, j * height)
            tiles.append(pos)
    return tiles, image

class Player(pygame.sprite.Sprite):
    COLOR = (255, 0, 0)
    GRAVITY = 1
    SPRITES = load_sprite_sheets("MainCharacters", "MaskDude", 32, 32, True)
    ANIMATION_DELAY = 3
    
    def __init__(self, x, y, width, height):
        super().__init__()
        self.rect = pygame.Rect(x, y, width, height)
        self.x_vel = 0
        self.y_vel = 0
        self.mask = None
        self.direction = "left"
        self.animation_count = 0
        self.fall_count = 0
        self.jump_count = 0
        self.hit = False
        self.hit_count = 0
        self.lives = 3
        self.spawn_point = (x, y)
        self.coins = 0
        self.invincible = False
        self.invincible_count = 0
        self.start_time = pygame.time.get_ticks()
        self.paused_time = 0
        
    def jump(self):
        if self.jump_count < 2:
            self.y_vel = -self.GRAVITY * 8
            self.animation_count = 0
            self.jump_count += 1
            jump_sound.play()
            if self.jump_count == 1:
                self.fall_count = 0
                
    def move(self, dx, dy):
        self.rect.x += dx
        self.rect.y += dy
        
    def make_hit(self):
        if not self.hit and not self.invincible:
            self.hit = True
            self.invincible = True
            self.invincible_count = 0
            self.lives -= 1
            hurt_sound.play()
            if self.lives <= 0:
                self.reset_to_start()
            else:
                self.rect.x, self.rect.y = self.spawn_point
                self.hit_count = 0
                
    def reset_to_start(self):
        self.rect.x, self.rect.y = self.spawn_point
        self.lives = 3
        self.coins = 0
        self.hit = False
        self.hit_count = 0
        self.fall_count = 0
        self.jump_count = 0
        self.x_vel = 0
        self.y_vel = 0
        self.invincible = False
        self.invincible_count = 0
        self.start_time = pygame.time.get_ticks()
        self.paused_time = 0
        
    def move_left(self, vel):
        self.x_vel = -vel
        if self.direction != "left":
            self.direction = "left"
            self.animation_count = 0
            
    def move_right(self, vel):
        self.x_vel = vel
        if self.direction != "right":
            self.direction = "right"
            self.animation_count = 0
            
    def loop(self, fps):
        self.y_vel += min(1, (self.fall_count / fps) * self.GRAVITY)
        self.move(self.x_vel, self.y_vel)
        
        if self.hit:
            self.hit_count += 1
        if self.hit_count > fps * 2:
            self.hit = False
            self.hit_count = 0
            
        if self.invincible:
            self.invincible_count += 1
            if self.invincible_count > fps * 2:
                self.invincible = False
                self.invincible_count = 0
                
        self.fall_count += 1
        self.update_sprite()
        
    def landed(self):
        self.fall_count = 0
        self.y_vel = 0
        self.jump_count = 0
        
    def hit_head(self):
        self.count = 0
        self.y_vel *= -1
        
    def update_sprite(self):
        sprite_sheet = "idle"
        if self.hit:
            sprite_sheet = "hit"
        elif self.y_vel < 0:
            if self.jump_count == 1:
                sprite_sheet = "jump"
            elif self.jump_count == 2:
                sprite_sheet = "double_jump"
        elif self.y_vel > self.GRAVITY * 2:
            sprite_sheet = "fall"
        elif self.x_vel != 0:
            sprite_sheet = "run"
            
        sprite_sheet_name = sprite_sheet + "_" + self.direction
        sprites = self.SPRITES.get(sprite_sheet_name, [])
        
        if not sprites:
            # Create a placeholder sprite if no sprites loaded
            self.sprite = pygame.Surface((self.rect.width, self.rect.height), pygame.SRCALPHA)
            pygame.draw.rect(self.sprite, (255, 0, 0), (0, 0, self.rect.width, self.rect.height))
        else:
            sprite_index = (self.animation_count // self.ANIMATION_DELAY) % len(sprites)
            self.sprite = sprites[sprite_index]
            
            if self.invincible and self.invincible_count % 10 < 5:
                self.sprite = self.create_transparent_sprite(self.sprite)
                
        self.animation_count += 1
        self.update()
        
    def create_transparent_sprite(self, original_sprite):
        sprite_copy = original_sprite.copy()
        sprite_copy.fill((255, 255, 255, 128), special_flags=pygame.BLEND_RGBA_MULT)
        return sprite_copy
        
    def update(self):
        self.rect = self.sprite.get_rect(topleft=(self.rect.x, self.rect.y))
        self.mask = pygame.mask.from_surface(self.sprite)
        
    def draw(self, win, offset_x):
        win.blit(self.sprite, (self.rect.x - offset_x, self.rect.y))
        
        # Draw lives
        heart_img = get_coin()  # Using coin as placeholder for heart
        for i in range(self.lives):
            win.blit(heart_img, (10 + i * 35, 10))
            
        # Draw coins
        coin_img = get_coin()
        win.blit(coin_img, (10, 50))
        font = pygame.font.SysFont("Arial", 24)
        coin_text = font.render(f": {self.coins}", True, BLACK)
        win.blit(coin_text, (50, 50))
        
        # Draw time
        time_elapsed = (pygame.time.get_ticks() - self.start_time - self.paused_time) // 1000
        time_text = font.render(f"Time: {time_elapsed}s", True, BLACK)
        win.blit(time_text, (WIDTH - 150, 10))
        
    def get_time_elapsed(self):
        return (pygame.time.get_ticks() - self.start_time - self.paused_time) // 1000

class Object(pygame.sprite.Sprite):
    def __init__(self, x, y, width, height, name=None):
        super().__init__()
        self.rect = pygame.Rect(x, y, width, height)
        self.image = pygame.Surface((width, height), pygame.SRCALPHA)
        self.width = width
        self.height = height
        self.name = name
        
    def draw(self, win, offset_x):
        win.blit(self.image, (self.rect.x - offset_x, self.rect.y))

class Block(Object):
    def __init__(self, x, y, size):
        super().__init__(x, y, size, size)
        block = get_block(size)
        self.image.blit(block, (0, 0))
        self.mask = pygame.mask.from_surface(self.image)

class Spike(Object):
    def __init__(self, x, y, size):
        super().__init__(x, y, size, size, "spike")
        spike = get_trap(size)
        self.image.blit(spike, (0, 0))
        self.mask = pygame.mask.from_surface(self.image)

class FinishFlag(Object):
    def __init__(self, x, y, width, height):
        super().__init__(x, y, width, height, "finish")
        self.image = get_finish_flag()
        self.mask = pygame.mask.from_surface(self.image)

class Coin(Object):
    ANIMATION_DELAY = 5
    
    def __init__(self, x, y, width, height):
        super().__init__(x, y, width, height, "coin")
        self.coin_img = get_coin()
        self.image = self.coin_img
        self.mask = pygame.mask.from_surface(self.image)
        self.animation_count = 0
        self.collected = False
        
    def loop(self):
        self.animation_count += 1
        if self.animation_count % 20 < 10:
            self.image = pygame.transform.rotate(self.coin_img, self.animation_count % 20 * 9)
        else:
            self.image = pygame.transform.rotate(self.coin_img, 180 - (self.animation_count % 20 * 9))
        
        self.mask = pygame.mask.from_surface(self.image)

class Enemy(Object):
    ANIMATION_DELAY = 5
    
    def __init__(self, x, y, width, height, move_range=200, speed=2):
        super().__init__(x, y, width, height, "enemy")
        self.image = pygame.Surface((width, height), pygame.SRCALPHA, 32)
        pygame.draw.rect(self.image, (255, 0, 0), (0, 0, width, height))
        pygame.draw.rect(self.image, (150, 0, 0), (0, 0, width, height), 2)
        pygame.draw.circle(self.image, (255, 255, 255), (width//4, height//3), 5)
        pygame.draw.circle(self.image, (255, 255, 255), (3*width//4, height//3), 5)
        pygame.draw.circle(self.image, (0, 0, 0), (width//4, height//3), 2)
        pygame.draw.circle(self.image, (0, 0, 0), (3*width//4, height//3), 2)
        
        self.mask = pygame.mask.from_surface(self.image)
        self.direction = 1
        self.speed = speed
        self.move_range = move_range
        self.start_x = x
        self.distance = 0
        
    def loop(self):
        self.rect.x += self.speed * self.direction
        self.distance += self.speed
        if self.distance >= self.move_range:
            self.direction *= -1
            self.distance = 0

class MovingPlatform(Object):
    def __init__(self, x, y, width, height, move_x=0, move_y=0, move_range=100, speed=2):
        super().__init__(x, y, width, height, "moving_platform")
        block = get_block(32)
        self.base_image = pygame.Surface((width, height), pygame.SRCALPHA)
        for i in range(width // 64):
            self.base_image.blit(block, (i * 64, 0))
        self.image = self.base_image.copy()
        self.mask = pygame.mask.from_surface(self.image)
        
        self.move_x = move_x
        self.move_y = move_y
        self.move_range = move_range
        self.speed = speed
        self.start_x = x
        self.start_y = y
        self.direction = 1
        self.distance = 0

    def loop(self):
        if self.move_x:
            self.rect.x += self.speed * self.direction
            self.distance += self.speed
            if self.distance >= self.move_range:
                self.direction *= -1
                self.distance = 0
        if self.move_y:
            self.rect.y += self.speed * self.direction
            self.distance += self.speed
            if self.distance >= self.move_range:
                self.direction *= -1
                self.distance = 0

class Fire(Object):
    ANIMATION_DELAY = 3

    def __init__(self, x, y, width, height):
        super().__init__(x, y, width, height, "fire")
        self.fire = load_sprite_sheets("Traps", "Fire", width, height)
        self.image = self.fire.get("off", [pygame.Surface((width, height), pygame.SRCALPHA)])[0]
        self.mask = pygame.mask.from_surface(self.image)
        self.animation_count = 0
        self.animation_name = "off"

    def on(self):
        self.animation_name = "on"

    def off(self):
        self.animation_name = "off"

    def loop(self):
        sprites = self.fire.get(self.animation_name, [self.image])
        sprite_index = (self.animation_count // self.ANIMATION_DELAY) % len(sprites)
        self.image = sprites[sprite_index]
        self.animation_count += 1

        self.rect = self.image.get_rect(topleft=(self.rect.x, self.rect.y))
        self.mask = pygame.mask.from_surface(self.image)

        if self.animation_count // self.ANIMATION_DELAY > len(sprites):
            self.animation_count = 0

class DataCollectible(Object):
    def __init__(self, x, y, width, height, data_type):
        super().__init__(x, y, width, height, "data")
        self.data_type = data_type
        self.collected = False
        self.animation_count = 0
        
        # Create different colored coins for different data types
        self.image = pygame.Surface((width, height), pygame.SRCALPHA)
        colors = {
            "pandas": (0, 128, 255),   # Blue
            "numpy": (0, 255, 128),    # Green
            "regex": (255, 128, 0),    # Orange
            "ml": (255, 0, 255),       # Purple
            "viz": (255, 255, 0)       # Yellow
        }
        color = colors.get(data_type, (200, 200, 200))  # Default to gray
        
        pygame.draw.circle(self.image, color, (width//2, height//2), width//2)
        pygame.draw.circle(self.image, (color[0]//2, color[1]//2, color[2]//2), 
                          (width//2, height//2), width//2, 2)
        
        # Add letter representing the data type
        font = pygame.font.SysFont("Arial", 20)
        text = font.render(data_type[0].upper(), True, WHITE)
        text_rect = text.get_rect(center=(width//2, height//2))
        self.image.blit(text, text_rect)
        
    def loop(self):
        # Make the collectible float up and down
        self.animation_count += 1
        self.rect.y += np.sin(self.animation_count / 10) * 0.5

def draw(window, background, bg_image, player, objects, offset_x, paused=False):
    for tile in background:
        window.blit(bg_image, tile)

    for obj in objects:
        obj.draw(window, offset_x)

    player.draw(window, offset_x)
    
    if paused:
        # Draw semi-transparent overlay
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        window.blit(overlay, (0, 0))
        
        # Draw paused text
        font = pygame.font.SysFont("Arial", 72)
        text = font.render("PAUSED", True, WHITE)
        text_rect = text.get_rect(center=(WIDTH//2, HEIGHT//2))
        window.blit(text, text_rect)

    pygame.display.update()

def handle_vertical_collision(player, objects, dy):
    collided_objects = []
    for obj in objects:
        if pygame.sprite.collide_mask(player, obj):
            if dy > 0:
                player.rect.bottom = obj.rect.top
                player.landed()
                if isinstance(obj, MovingPlatform):
                    player.rect.x += obj.speed * obj.direction
            elif dy < 0:
                player.rect.top = obj.rect.bottom
                player.hit_head()

            collided_objects.append(obj)

    return collided_objects

def collide(player, objects, dx):
    player.move(dx, 0)
    player.update()
    collided_object = None
    for obj in objects:
        if pygame.sprite.collide_mask(player, obj):
            collided_object = obj
            break

    player.move(-dx, 0)
    player.update()
    return collided_object

def handle_move(player, objects):
    keys = pygame.key.get_pressed()

    player.x_vel = 0
    collide_left = collide(player, objects, -PLAYER_VEL * 2)
    collide_right = collide(player, objects, PLAYER_VEL * 2)

    if keys[pygame.K_LEFT] and not collide_left:
        player.move_left(PLAYER_VEL)
    if keys[pygame.K_RIGHT] and not collide_right:
        player.move_right(PLAYER_VEL)

    vertical_collide = handle_vertical_collision(player, objects, player.y_vel)
    to_check = [collide_left, collide_right, *vertical_collide]

    for obj in to_check:
        if obj and obj.name == "coin" and not obj.collected:
            obj.collected = True
            player.coins += 1
            objects.remove(obj)
            coin_sound.play()
        elif obj and obj.name == "data" and not obj.collected:
            obj.collected = True
            player.coins += 2  # Data collectibles worth more
            objects.remove(obj)
            coin_sound.play()
        elif obj and (obj.name == "fire" or obj.name == "spike" or obj.name == "enemy"):
            player.make_hit()
        elif obj and obj.name == "finish":
            return "level_complete"
    
    if player.rect.y > HEIGHT:
        player.make_hit()
    
    return None

def show_game_over_screen(window):
    game_over_sound.play()
    
    font_large = pygame.font.SysFont("Arial", 72)
    font_small = pygame.font.SysFont("Arial", 36)
    
    text = font_large.render("GAME OVER", True, RED)
    text_rect = text.get_rect(center=(WIDTH//2, HEIGHT//2 - 100))
    
    restart_button = Button(WIDTH//2 - 150, HEIGHT//2, 300, 60, "Restart", GREEN, (100, 255, 100))
    menu_button = Button(WIDTH//2 - 150, HEIGHT//2 + 80, 300, 60, "Main Menu", BLUE, LIGHT_BLUE)
    quit_button = Button(WIDTH//2 - 150, HEIGHT//2 + 160, 300, 60, "Quit", RED, (255, 100, 100))
    
    while True:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            
            if restart_button.is_clicked(mouse_pos, event):
                return "restart"
            if menu_button.is_clicked(mouse_pos, event):
                return "menu"
            if quit_button.is_clicked(mouse_pos, event):
                return "quit"
        
        window.fill(LIGHT_BLUE)
        window.blit(text, text_rect)
        
        restart_button.check_hover(mouse_pos)
        menu_button.check_hover(mouse_pos)
        quit_button.check_hover(mouse_pos)
        
        restart_button.draw(window)
        menu_button.draw(window)
        quit_button.draw(window)
        
        pygame.display.update()

def show_level_complete_screen(window, coins_collected, time_elapsed, level):
    victory_sound.play()
    
    font_large = pygame.font.SysFont("Arial", 72)
    font_medium = pygame.font.SysFont("Arial", 48)
    font_small = pygame.font.SysFont("Arial", 36)
    
    text = font_large.render(f"LEVEL {level} COMPLETE!", True, GREEN)
    text_rect = text.get_rect(center=(WIDTH//2, HEIGHT//2 - 150))
    
    coins_text = font_medium.render(f"Coins Collected: {coins_collected}", True, YELLOW)
    coins_rect = coins_text.get_rect(center=(WIDTH//2, HEIGHT//2 - 50))
    
    time_text = font_medium.render(f"Time: {time_elapsed}s", True, BLUE)
    time_rect = time_text.get_rect(center=(WIDTH//2, HEIGHT//2))
    
    next_button = Button(WIDTH//2 - 150, HEIGHT//2 + 80, 300, 60, "Next Level", GREEN, (100, 255, 100))
    menu_button = Button(WIDTH//2 - 150, HEIGHT//2 + 160, 300, 60, "Main Menu", BLUE, LIGHT_BLUE)
    
    while True:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            
            if next_button.is_clicked(mouse_pos, event):
                return "next"
            if menu_button.is_clicked(mouse_pos, event):
                return "menu"
        
        window.fill(LIGHT_BLUE)
        window.blit(text, text_rect)
        window.blit(coins_text, coins_rect)
        window.blit(time_text, time_rect)
        
        next_button.check_hover(mouse_pos)
        menu_button.check_hover(mouse_pos)
        
        next_button.draw(window)
        menu_button.draw(window)
        
        pygame.display.update()

def show_pause_menu(window):
    font_large = pygame.font.SysFont("Arial", 72)
    font_small = pygame.font.SysFont("Arial", 36)
    
    text = font_large.render("PAUSED", True, WHITE)
    text_rect = text.get_rect(center=(WIDTH//2, HEIGHT//2 - 100))
    
    resume_button = Button(WIDTH//2 - 150, HEIGHT//2, 300, 60, "Resume", GREEN, (100, 255, 100))
    menu_button = Button(WIDTH//2 - 150, HEIGHT//2 + 80, 300, 60, "Main Menu", BLUE, LIGHT_BLUE)
    quit_button = Button(WIDTH//2 - 150, HEIGHT//2 + 160, 300, 60, "Quit", RED, (255, 100, 100))
    
    while True:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            
            if resume_button.is_clicked(mouse_pos, event):
                return "resume"
            if menu_button.is_clicked(mouse_pos, event):
                return "menu"
            if quit_button.is_clicked(mouse_pos, event):
                return "quit"
        
        # Semi-transparent background
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        window.blit(overlay, (0, 0))
        
        window.blit(text, text_rect)
        
        resume_button.check_hover(mouse_pos)
        menu_button.check_hover(mouse_pos)
        quit_button.check_hover(mouse_pos)
        
        resume_button.draw(window)
        menu_button.draw(window)
        quit_button.draw(window)
        
        pygame.display.update()

def show_level_select(window, username):
    font_large = pygame.font.SysFont("Arial", 72)
    font_small = pygame.font.SysFont("Arial", 24)
    
    title = font_large.render("SELECT LEVEL", True, BLUE)
    title_rect = title.get_rect(center=(WIDTH//2, 100))
    
    user_text = font_small.render(f"Player: {username}", True, BLACK)
    user_rect = user_text.get_rect(center=(WIDTH//2, 170))
    
    # Get user progress
    user_stats = user_data.get_user_stats(username)
    level1_completed = user_stats["level_progress"]["level1"]["completed"] if user_stats else False
    level2_completed = user_stats["level_progress"]["level2"]["completed"] if user_stats else False
    
    level1_button = Button(WIDTH//2 - 150, HEIGHT//2 - 100, 300, 80, "Level 1: Basics", 
                          GREEN if level1_completed else BLUE, 
                          (100, 255, 100) if level1_completed else LIGHT_BLUE)
    level2_button = Button(WIDTH//2 - 150, HEIGHT//2, 300, 80, "Level 2: Data Science", 
                          GREEN if level2_completed else (BLUE if level1_completed else GRAY), 
                          (100, 255, 100) if level2_completed else (LIGHT_BLUE if level1_completed else GRAY))
    level3_button = Button(WIDTH//2 - 150, HEIGHT//2 + 100, 300, 80, "Level 3: Advanced", 
                          BLUE if level2_completed else GRAY, 
                          LIGHT_BLUE if level2_completed else GRAY)
    
    back_button = Button(50, HEIGHT - 100, 200, 60, "Back", RED, (255, 100, 100))
    
    while True:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit", 0
            
            if level1_button.is_clicked(mouse_pos, event) and level1_button.color != GRAY:
                return "play", 1
            if level2_button.is_clicked(mouse_pos, event) and level2_button.color != GRAY:
                return "play", 2
            if level3_button.is_clicked(mouse_pos, event) and level3_button.color != GRAY:
                return "play", 3
            if back_button.is_clicked(mouse_pos, event):
                return "menu", 0
        
        window.fill(LIGHT_BLUE)
        window.blit(title, title_rect)
        window.blit(user_text, user_rect)
        
        level1_button.check_hover(mouse_pos)
        level2_button.check_hover(mouse_pos)
        level3_button.check_hover(mouse_pos)
        back_button.check_hover(mouse_pos)
        
        level1_button.draw(window)
        level2_button.draw(window)
        level3_button.draw(window)
        back_button.draw(window)
        
        pygame.display.update()

def show_main_menu(window):
    font_large = pygame.font.SysFont("Arial", 72)
    font_small = pygame.font.SysFont("Arial", 36)
    
    title = font_large.render("DATA PLATFORMER", True, BLUE)
    title_rect = title.get_rect(center=(WIDTH//2, 150))
    
    subtitle = font_small.render("Learn Python Concepts While Playing!", True, BLACK)
    subtitle_rect = subtitle.get_rect(center=(WIDTH//2, 220))
    
    username_input = TextInput(WIDTH//2 - 150, 300, 300, 50, "Enter username")
    
    play_button = Button(WIDTH//2 - 150, 380, 300, 60, "Play", GREEN, (100, 255, 100))
    stats_button = Button(WIDTH//2 - 150, 460, 300, 60, "View Stats", BLUE, LIGHT_BLUE)
    quit_button = Button(WIDTH//2 - 150, 540, 300, 60, "Quit", RED, (255, 100, 100))
    
    while True:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit", ""
            
            username_input.handle_event(event)
            
            if play_button.is_clicked(mouse_pos, event) and username_input.text:
                user_data.add_user(username_input.text)
                return "level_select", username_input.text
            if stats_button.is_clicked(mouse_pos, event) and username_input.text:
                return "stats", username_input.text
            if quit_button.is_clicked(mouse_pos, event):
                return "quit", ""
        
        username_input.update()
        
        window.fill(LIGHT_BLUE)
        window.blit(title, title_rect)
        window.blit(subtitle, subtitle_rect)
        
        username_input.draw(window)
        
        play_button.check_hover(mouse_pos)
        stats_button.check_hover(mouse_pos)
        quit_button.check_hover(mouse_pos)
        
        play_button.draw(window)
        stats_button.draw(window)
        quit_button.draw(window)
        
        pygame.display.update()

def show_stats_screen(window, username):
    user_stats = user_data.get_user_stats(username)
    if not user_stats:
        return "menu", username
    
    stats_image = user_data.visualize_user_stats(username)
    if stats_image:
        stats_image = pygame.transform.scale(stats_image, (WIDTH - 100, HEIGHT//2))
    
    font_large = pygame.font.SysFont("Arial", 50)
    font_small = pygame.font.SysFont("Arial", 24)
    
    title = font_large.render(f"{username}'s STATS", True, PURPLE)
    title_rect = title.get_rect(center=(WIDTH//2, 80))
    
    total_coins = font_small.render(f"Total Coins: {user_stats['total_coins']}", True, BLACK)
    total_coins_rect = total_coins.get_rect(topleft=(50, 150))
    
    play_time = font_small.render(f"Total Play Time: {user_stats['play_time']} seconds", True, BLACK)
    play_time_rect = play_time.get_rect(topleft=(50, 190))
    
    levels_completed = font_small.render(f"Levels Completed: {user_stats['levels_completed']}/3", True, BLACK)
    levels_completed_rect = levels_completed.get_rect(topleft=(50, 230))
    
    back_button = Button(WIDTH//2 - 150, HEIGHT - 100, 300, 60, "Back", BLUE, LIGHT_BLUE)
    
    while True:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit", username
            
            if back_button.is_clicked(mouse_pos, event):
                return "menu", username
        
        window.fill(LIGHT_BLUE)
        window.blit(title, title_rect)
        window.blit(total_coins, total_coins_rect)
        window.blit(play_time, play_time_rect)
        window.blit(levels_completed, levels_completed_rect)
        
        if stats_image:
            window.blit(stats_image, (50, 280))
        
        back_button.check_hover(mouse_pos)
        back_button.draw(window)
        
        pygame.display.update()

def create_level(level_num):
    # Adjust spawn point to be further back from traps
    player_x = 20  # Reduced from 100 to start further left
    player_y = HEIGHT - TILE_SIZE * 2 - 100  # Start on the first platform
    
    player = Player(player_x, player_y, 50, 50)
    objects = []
    
    # Common elements for all levels
    floor = [Block(i * TILE_SIZE, HEIGHT - TILE_SIZE, TILE_SIZE)
             for i in range(-WIDTH // TILE_SIZE, (WIDTH * 3) // TILE_SIZE)]
    objects.extend(floor)
    
    if level_num == 1:
        # Level 1: Basic Python Concepts
        background, bg_image = get_background("Purple.png")
        
        platforms = [
            Block(0, HEIGHT - TILE_SIZE * 2, TILE_SIZE),
            Block(TILE_SIZE * 3, HEIGHT - TILE_SIZE * 3, TILE_SIZE),
            Block(TILE_SIZE * 5, HEIGHT - TILE_SIZE * 4, TILE_SIZE),
            Block(TILE_SIZE * 8, HEIGHT - TILE_SIZE * 3, TILE_SIZE),
            Block(TILE_SIZE * 10, HEIGHT - TILE_SIZE * 5, TILE_SIZE),
            MovingPlatform(TILE_SIZE * 12, HEIGHT - TILE_SIZE * 5, TILE_SIZE * 2, 32, move_y=1, move_range=150, speed=2),
            Block(TILE_SIZE * 15, HEIGHT - TILE_SIZE * 3, TILE_SIZE),
        ]
        
        traps = [
            Spike(TILE_SIZE * 2, HEIGHT - TILE_SIZE - 32, 32),
            Spike(TILE_SIZE * 4, HEIGHT - TILE_SIZE - 32, 32),
            Fire(TILE_SIZE * 7, HEIGHT - TILE_SIZE - 64, 16, 32),
        ]
        
        coins = [
            Coin(TILE_SIZE * 1, HEIGHT - TILE_SIZE * 2 - 50, 30, 30),
            Coin(TILE_SIZE * 3 + 30, HEIGHT - TILE_SIZE * 3 - 50, 30, 30),
            Coin(TILE_SIZE * 5 + 30, HEIGHT - TILE_SIZE * 4 - 50, 30, 30),
            Coin(TILE_SIZE * 8 + 30, HEIGHT - TILE_SIZE * 3 - 50, 30, 30),
            Coin(TILE_SIZE * 10 + 30, HEIGHT - TILE_SIZE * 5 - 50, 30, 30),
        ]
        
        finish_flag = FinishFlag(TILE_SIZE * 17, HEIGHT - TILE_SIZE * 2 - 128, 64, 128)
        
        objects.extend(platforms)
        objects.extend(traps)
        objects.extend(coins)
        objects.append(finish_flag)
        
        # Turn on fires
        for trap in traps:
            if isinstance(trap, Fire):
                trap.on()
                
    elif level_num == 2:
        # Level 2: Data Science Concepts
        background, bg_image = get_background("Green.png")
        
        platforms = [
            Block(0, HEIGHT - TILE_SIZE * 2, TILE_SIZE),
            MovingPlatform(TILE_SIZE * 2, HEIGHT - TILE_SIZE * 3, TILE_SIZE * 2, 32, move_x=1, move_range=200, speed=3),
            Block(TILE_SIZE * 5, HEIGHT - TILE_SIZE * 4, TILE_SIZE),
            Block(TILE_SIZE * 7, HEIGHT - TILE_SIZE * 5, TILE_SIZE),
            MovingPlatform(TILE_SIZE * 9, HEIGHT - TILE_SIZE * 6, TILE_SIZE * 3, 32, move_y=1, move_range=250, speed=2),
            Block(TILE_SIZE * 13, HEIGHT - TILE_SIZE * 4, TILE_SIZE),
            Block(TILE_SIZE * 15, HEIGHT - TILE_SIZE * 5, TILE_SIZE),
        ]
        
        traps = [
            Spike(TILE_SIZE * 1, HEIGHT - TILE_SIZE * 2 - 32, 32),
            Fire(TILE_SIZE * 4, HEIGHT - TILE_SIZE - 64, 16, 32),
            Spike(TILE_SIZE * 6, HEIGHT - TILE_SIZE * 5 - 32, 32),
            Fire(TILE_SIZE * 8, HEIGHT - TILE_SIZE * 6 - 64, 16, 32),
            Enemy(TILE_SIZE * 11, HEIGHT - TILE_SIZE * 7 - 50, 40, 40, move_range=200, speed=2),
        ]
        
        coins = [
            Coin(TILE_SIZE * 0 + 30, HEIGHT - TILE_SIZE * 2 - 50, 30, 30),
            Coin(TILE_SIZE * 2 + 50, HEIGHT - TILE_SIZE * 3 - 80, 30, 30),
            Coin(TILE_SIZE * 5 + 30, HEIGHT - TILE_SIZE * 4 - 50, 30, 30),
            Coin(TILE_SIZE * 7 + 30, HEIGHT - TILE_SIZE * 5 - 50, 30, 30),
            Coin(TILE_SIZE * 9 + 80, HEIGHT - TILE_SIZE * 6 - 100, 30, 30),
        ]
        
        # Data science collectibles
        data_collectibles = [
            DataCollectible(TILE_SIZE * 3, HEIGHT - TILE_SIZE * 4 - 50, 40, 40, "pandas"),
            DataCollectible(TILE_SIZE * 10, HEIGHT - TILE_SIZE * 7 - 50, 40, 40, "numpy"),
            DataCollectible(TILE_SIZE * 14, HEIGHT - TILE_SIZE * 5 - 50, 40, 40, "viz"),
        ]
        
        finish_flag = FinishFlag(TILE_SIZE * 17, HEIGHT - TILE_SIZE * 2 - 128, 64, 128)
        
        objects.extend(platforms)
        objects.extend(traps)
        objects.extend(coins)
        objects.extend(data_collectibles)
        objects.append(finish_flag)
        
        # Turn on fires
        for trap in traps:
            if isinstance(trap, Fire):
                trap.on()
                
    elif level_num == 3:
        # Level 3: Advanced Concepts
        background, bg_image = get_background("Purple.png")
        
        platforms = [
            Block(0, HEIGHT - TILE_SIZE * 2, TILE_SIZE),
            MovingPlatform(TILE_SIZE * 2, HEIGHT - TILE_SIZE * 3, TILE_SIZE * 2, 32, move_x=1, move_range=300, speed=4),
            Block(TILE_SIZE * 5, HEIGHT - TILE_SIZE * 5, TILE_SIZE),
            MovingPlatform(TILE_SIZE * 7, HEIGHT - TILE_SIZE * 6, TILE_SIZE * 2, 32, move_y=1, move_range=300, speed=3),
            Block(TILE_SIZE * 10, HEIGHT - TILE_SIZE * 4, TILE_SIZE),
            MovingPlatform(TILE_SIZE * 12, HEIGHT - TILE_SIZE * 5, TILE_SIZE * 3, 32, move_x=1, move_range=400, speed=5),
            Block(TILE_SIZE * 16, HEIGHT - TILE_SIZE * 3, TILE_SIZE),
        ]
        
        traps = [
            Spike(TILE_SIZE * 1, HEIGHT - TILE_SIZE * 2 - 32, 32),
            Fire(TILE_SIZE * 4, HEIGHT - TILE_SIZE - 64, 16, 32),
            Enemy(TILE_SIZE * 6, HEIGHT - TILE_SIZE * 6 - 50, 40, 40, move_range=250, speed=3),
            Spike(TILE_SIZE * 9, HEIGHT - TILE_SIZE * 5 - 32, 32),
            Enemy(TILE_SIZE * 11, HEIGHT - TILE_SIZE * 6 - 50, 50, 50, move_range=300, speed=4),
            Fire(TILE_SIZE * 14, HEIGHT - TILE_SIZE * 4 - 64, 16, 32),
        ]
        
        coins = [
            Coin(TILE_SIZE * 0 + 30, HEIGHT - TILE_SIZE * 2 - 50, 30, 30),
            Coin(TILE_SIZE * 2 + 50, HEIGHT - TILE_SIZE * 3 - 80, 30, 30),
            Coin(TILE_SIZE * 5 + 30, HEIGHT - TILE_SIZE * 5 - 50, 30, 30),
            Coin(TILE_SIZE * 7 + 50, HEIGHT - TILE_SIZE * 6 - 100, 30, 30),
            Coin(TILE_SIZE * 10 + 30, HEIGHT - TILE_SIZE * 4 - 50, 30, 30),
            Coin(TILE_SIZE * 12 + 80, HEIGHT - TILE_SIZE * 5 - 100, 30, 30),
        ]
        
        # Advanced data science collectibles
        data_collectibles = [
            DataCollectible(TILE_SIZE * 3, HEIGHT - TILE_SIZE * 4 - 50, 40, 40, "ml"),
            DataCollectible(TILE_SIZE * 8, HEIGHT - TILE_SIZE * 7 - 50, 40, 40, "regex"),
            DataCollectible(TILE_SIZE * 15, HEIGHT - TILE_SIZE * 4 - 50, 40, 40, "viz"),
        ]
        
        finish_flag = FinishFlag(TILE_SIZE * 18, HEIGHT - TILE_SIZE * 2 - 128, 64, 128)
        
        objects.extend(platforms)
        objects.extend(traps)
        objects.extend(coins)
        objects.extend(data_collectibles)
        objects.append(finish_flag)
        
        # Turn on fires
        for trap in traps:
            if isinstance(trap, Fire):
                trap.on()
    
    return player, objects, background, bg_image
def main_game_loop(window, level_num, username):
    clock = pygame.time.Clock()
    player, objects, background, bg_image = create_level(level_num)
    
    offset_x = 0
    scroll_area_width = 200
    paused = False
    pause_start_time = 0
    
    run = True
    while run:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit", username
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and player.jump_count < 2:
                    player.jump()
                if event.key == pygame.K_r:  # Reset key
                    player.reset_to_start()
                    offset_x = 0
                if event.key == pygame.K_ESCAPE:  # Pause key
                    paused = not paused
                    if paused:
                        pause_start_time = pygame.time.get_ticks()
                    else:
                        player.paused_time += pygame.time.get_ticks() - pause_start_time
        
        if paused:
            # Show pause menu
            result = show_pause_menu(window)
            if result == "resume":
                paused = False
                player.paused_time += pygame.time.get_ticks() - pause_start_time
            elif result == "menu":
                return "menu", username
            elif result == "quit":
                return "quit", username
            continue
        
        player.loop(FPS)
        
        # Loop moving platforms, enemies, coins, etc.
        for obj in objects:
            if isinstance(obj, (MovingPlatform, Enemy, Coin, Fire, DataCollectible)):
                obj.loop()

        result = handle_move(player, objects)
        
        if result == "level_complete":
            time_elapsed = player.get_time_elapsed()
            choice = show_level_complete_screen(window, player.coins, time_elapsed, level_num)
            
            # Save user progress
            user_data.update_user_stats(username, level_num, player.coins, time_elapsed)
            
            if choice == "next":
                if level_num < 3:
                    return "play", username, level_num + 1
                else:
                    return "menu", username
            elif choice == "menu":
                return "menu", username
        
        if player.lives <= 0:
            choice = show_game_over_screen(window)
            if choice == "restart":
                return "play", username, level_num
            elif choice == "menu":
                return "menu", username
            elif choice == "quit":
                return "quit", username

        # Camera movement with boundaries
        if player.rect.right - offset_x > WIDTH - scroll_area_width and player.x_vel > 0:
            offset_x = player.rect.right - (WIDTH - scroll_area_width)
        elif player.rect.left - offset_x < scroll_area_width and player.x_vel < 0:
            offset_x = player.rect.left - scroll_area_width
            
        # Prevent camera from showing areas before the start
        if offset_x < 0:
            offset_x = 0
        # Prevent camera from showing areas after the end (assuming level ends at TILE_SIZE * 30)
        max_offset = TILE_SIZE * 30 - WIDTH
        if offset_x > max_offset:
            offset_x = max_offset

        draw(window, background, bg_image, player, objects, offset_x, paused)

    return "quit", username

def main():
    pygame.init()
    window = pygame.display.set_mode((WIDTH, HEIGHT))
    
    current_screen = "menu"
    username = ""
    level_num = 1
    
    while True:
        if current_screen == "menu":
            current_screen, username = show_main_menu(window)
        elif current_screen == "level_select":
            current_screen, level_num = show_level_select(window, username)
        elif current_screen == "play":
            current_screen, username, *level = main_game_loop(window, level_num, username)
            if level:  # If level was returned (for next level)
                level_num = level[0]
        elif current_screen == "stats":
            current_screen, username = show_stats_screen(window, username)
        elif current_screen == "quit":
            pygame.quit()
            return

if __name__ == "__main__":
    main()