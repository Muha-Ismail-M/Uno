#!/usr/bin/env python3
"""
3D UNO Game - Ultimate Edition with Enhanced Visibility & Slower AI Turns
Built with Pygame and OpenGL
"""
import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import random
import math
import time
import sys
import os
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

# ============================================================================
# CONSTANTS - ENHANCED VISIBILITY
# ============================================================================
SCREEN_WIDTH = 1900
SCREEN_HEIGHT = 1080
FPS = 60

# Card dimensions - slightly larger for better visibility
CARD_WIDTH = 1.1
CARD_HEIGHT = 1.65
CARD_DEPTH = 0.05

# Colors
COLOR_RED = (0.9, 0.15, 0.15, 1.0)
COLOR_BLUE = (0.1, 0.3, 0.9, 1.0)
COLOR_GREEN = (0.1, 0.75, 0.2, 1.0)
COLOR_YELLOW = (1.0, 0.85, 0.0, 1.0)
COLOR_BLACK = (0.15, 0.15, 0.15, 1.0)
COLOR_WHITE = (1.0, 1.0, 1.0, 1.0)
COLOR_GRAY = (0.5, 0.5, 0.5, 1.0)
COLOR_DARK_GREEN = (0.05, 0.35, 0.1, 1.0)
COLOR_GOLD = (1.0, 0.84, 0.0, 1.0)
COLOR_CARD_BACK = (0.15, 0.15, 0.5, 1.0)
COLOR_TABLE = (0.08, 0.32, 0.12, 1.0)

# UNO card colors
UNO_COLORS = ['red', 'blue', 'green', 'yellow']
UNO_COLOR_MAP = {
    'red': COLOR_RED,
    'blue': COLOR_BLUE,
    'green': COLOR_GREEN,
    'yellow': COLOR_YELLOW,
    'wild': COLOR_BLACK,
}

# ============================================================================
# ENUMS
# ============================================================================
class CardType(Enum):
    NUMBER = "number"
    SKIP = "skip"
    REVERSE = "reverse"
    DRAW_TWO = "draw_two"
    WILD = "wild"
    WILD_DRAW_FOUR = "wild_draw_four"

class GameState(Enum):
    MENU = "menu"
    PLAYING = "playing"
    CHOOSING_COLOR = "choosing_color"
    GAME_OVER = "game_over"
    DEALING = "dealing"
    AI_THINKING = "ai_thinking"
    UNO_CALLED = "uno_called"
    ANIMATION = "animation"

class Direction(Enum):
    CLOCKWISE = 1
    COUNTER_CLOCKWISE = -1

# ============================================================================
# DATA CLASSES
# ============================================================================
@dataclass
class Card:
    color: str
    card_type: CardType
    value: int = -1
    id: int = 0
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    target_x: float = 0.0
    target_y: float = 0.0
    target_z: float = 0.0
    rotation_x: float = 0.0
    rotation_y: float = 0.0
    rotation_z: float = 0.0
    target_rot_x: float = 0.0
    target_rot_y: float = 0.0
    target_rot_z: float = 0.0
    scale: float = 1.0
    target_scale: float = 1.0
    face_up: bool = False
    hover: bool = False
    selected: bool = False
    alpha: float = 1.0
    animation_speed: float = 5.0
    glow: float = 0.0

    def get_display_text(self) -> str:
        if self.card_type == CardType.NUMBER:
            return str(self.value)
        elif self.card_type == CardType.SKIP:
            return "⊘"
        elif self.card_type == CardType.REVERSE:
            return "⟲"
        elif self.card_type == CardType.DRAW_TWO:
            return "+2"
        elif self.card_type == CardType.WILD:
            return "W"
        elif self.card_type == CardType.WILD_DRAW_FOUR:
            return "+4"
        return "?"

    def get_score_value(self) -> int:
        if self.card_type == CardType.NUMBER:
            return self.value
        elif self.card_type in (CardType.SKIP, CardType.REVERSE, CardType.DRAW_TWO):
            return 20
        else:
            return 50

    def can_play_on(self, top_card: 'Card', current_color: str) -> bool:
        if self.card_type in (CardType.WILD, CardType.WILD_DRAW_FOUR):
            return True
        if self.color == current_color:
            return True
        if self.card_type == top_card.card_type and self.card_type != CardType.NUMBER:
            return True
        if self.card_type == CardType.NUMBER and top_card.card_type == CardType.NUMBER:
            if self.value == top_card.value:
                return True
        return False

    def update_animation(self, dt: float):
        speed = self.animation_speed * dt
        self.x += (self.target_x - self.x) * min(speed, 1.0)
        self.y += (self.target_y - self.y) * min(speed, 1.0)
        self.z += (self.target_z - self.z) * min(speed, 1.0)
        self.rotation_x += (self.target_rot_x - self.rotation_x) * min(speed, 1.0)
        self.rotation_y += (self.target_rot_y - self.rotation_y) * min(speed, 1.0)
        self.rotation_z += (self.target_rot_z - self.rotation_z) * min(speed, 1.0)
        self.scale += (self.target_scale - self.scale) * min(speed, 1.0)
        if self.hover:
            self.glow = min(self.glow + dt * 3, 1.0)
        else:
            self.glow = max(self.glow - dt * 3, 0.0)

@dataclass
class Player:
    name: str
    hand: List[Card] = field(default_factory=list)
    is_ai: bool = False
    score: int = 0
    said_uno: bool = False
    position_index: int = 0
    flash_timer: float = 0.0

    def has_playable_card(self, top_card: Card, current_color: str) -> bool:
        return any(card.can_play_on(top_card, current_color) for card in self.hand)

    def get_playable_cards(self, top_card: Card, current_color: str) -> List[Card]:
        return [card for card in self.hand if card.can_play_on(top_card, current_color)]

@dataclass
class Particle:
    x: float
    y: float
    z: float
    vx: float
    vy: float
    vz: float
    color: Tuple[float, float, float, float]
    life: float
    max_life: float
    size: float

    def update(self, dt: float):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.vy -= 2.0 * dt  # gravity
        self.life -= dt

    @property
    def alive(self) -> bool:
        return self.life > 0

@dataclass
class FloatingText:
    text: str
    x: float
    y: float
    z: float
    color: Tuple[float, float, float, float]
    life: float
    max_life: float
    size: float

    def update(self, dt: float):
        self.y += 1.5 * dt
        self.life -= dt

    @property
    def alive(self) -> bool:
        return self.life > 0

    @property
    def alpha(self) -> float:
        return max(0, self.life / self.max_life)

# ============================================================================
# CARD DECK BUILDER
# ============================================================================
class DeckBuilder:
    _card_id = 0

    @classmethod
    def _next_id(cls) -> int:
        cls._card_id += 1
        return cls._card_id

    @classmethod
    def build_deck(cls) -> List[Card]:
        cls._card_id = 0
        deck = []
        for color in UNO_COLORS:
            # One zero per color
            deck.append(Card(color=color, card_type=CardType.NUMBER, value=0, id=cls._next_id()))
            # Two of each 1-9
            for value in range(1, 10):
                deck.append(Card(color=color, card_type=CardType.NUMBER, value=value, id=cls._next_id()))
                deck.append(Card(color=color, card_type=CardType.NUMBER, value=value, id=cls._next_id()))
            # Two skip, reverse, draw two per color
            for _ in range(2):
                deck.append(Card(color=color, card_type=CardType.SKIP, id=cls._next_id()))
                deck.append(Card(color=color, card_type=CardType.REVERSE, id=cls._next_id()))
                deck.append(Card(color=color, card_type=CardType.DRAW_TWO, id=cls._next_id()))
        # Four wilds and four wild draw fours
        for _ in range(4):
            deck.append(Card(color='wild', card_type=CardType.WILD, id=cls._next_id()))
            deck.append(Card(color='wild', card_type=CardType.WILD_DRAW_FOUR, id=cls._next_id()))
        return deck

# ============================================================================
# AI PLAYER LOGIC
# ============================================================================
class AIBrain:
    @staticmethod
    def choose_card(player: Player, top_card: Card, current_color: str,
                    game_direction: Direction, players: List[Player],
                    current_player_idx: int) -> Optional[Card]:
        playable = player.get_playable_cards(top_card, current_color)
        if not playable:
            return None

        # Strategy scoring
        scored = []
        for card in playable:
            score = 0
            # Prefer color cards over wilds
            if card.card_type in (CardType.WILD, CardType.WILD_DRAW_FOUR):
                score -= 5
            else:
                score += 10
            # Prefer action cards
            if card.card_type == CardType.DRAW_TWO:
                score += 15
            if card.card_type == CardType.WILD_DRAW_FOUR:
                score += 12
            if card.card_type == CardType.SKIP:
                score += 8
            if card.card_type == CardType.REVERSE:
                score += 6
            # Prefer higher value number cards
            if card.card_type == CardType.NUMBER:
                score += card.value
            # Prefer matching color
            if card.color == current_color:
                score += 3
            # Check next player hand size
            next_idx = (current_player_idx + game_direction.value) % len(players)
            next_player = players[next_idx]
            if len(next_player.hand) <= 2:
                # Be aggressive if next player is close to winning
                if card.card_type in (CardType.DRAW_TWO, CardType.WILD_DRAW_FOUR, CardType.SKIP):
                    score += 20
            # If we have few cards, play higher value cards first
            if len(player.hand) <= 3:
                score += card.get_score_value() // 5
            scored.append((card, score))

        scored.sort(key=lambda x: x[1], reverse=True)

        # Add some randomness
        top_choices = scored[:max(1, len(scored) // 2)]
        weights = [s + 10 for _, s in top_choices]
        total = sum(weights)
        r = random.random() * total
        cumulative = 0
        for card, _ in top_choices:
            cumulative += weights[top_choices.index((card, _))]
            if r <= cumulative:
                return card
        return top_choices[0][0]

    @staticmethod
    def choose_color(player: Player) -> str:
        color_counts = {'red': 0, 'blue': 0, 'green': 0, 'yellow': 0}
        for card in player.hand:
            if card.color in color_counts:
                color_counts[card.color] += 1
        max_count = max(color_counts.values())
        best_colors = [c for c, cnt in color_counts.items() if cnt == max_count]
        return random.choice(best_colors)

    @staticmethod
    def should_call_uno(player: Player) -> bool:
        # AI sometimes forgets to call UNO (10% chance)
        return random.random() > 0.1

# ============================================================================
# 3D RENDERER - ENHANCED VISIBILITY
# ============================================================================
class Renderer3D:
    def __init__(self):
        # CAMERA POSITION - RAISED AND MOVED BACK FOR BETTER OVERVIEW
        self.camera_x = 0.0
        self.camera_y = 10.5  # Raised from 8.0
        self.camera_z = 15.0  # Moved back from 12.0
        self.camera_target_x = 0.0
        self.camera_target_y = 0.5  # Look slightly above table center
        self.camera_target_z = 0.0
        self.camera_angle = 0.0
        self.target_camera_angle = 0.0
        self.ambient_rotation = 0.0
        self.font_textures = {}
        self.table_display_list = None
        self.card_display_list = None
        self.initialized = False

    def init_gl(self):
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_LIGHT1)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glEnable(GL_NORMALIZE)
        glShadeModel(GL_SMOOTH)
        
        # Main light - overhead (brighter for better visibility)
        glLightfv(GL_LIGHT0, GL_POSITION, [0.0, 18.0, 5.0, 1.0])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.35, 0.35, 0.35, 1.0])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.9, 0.9, 0.85, 1.0])
        glLightfv(GL_LIGHT0, GL_SPECULAR, [0.6, 0.6, 0.6, 1.0])
        
        # Secondary light (brighter fill light)
        glLightfv(GL_LIGHT1, GL_POSITION, [-6.0, 12.0, -6.0, 1.0])
        glLightfv(GL_LIGHT1, GL_AMBIENT, [0.15, 0.15, 0.15, 1.0])
        glLightfv(GL_LIGHT1, GL_DIFFUSE, [0.4, 0.4, 0.45, 1.0])
        
        glClearColor(0.03, 0.03, 0.08, 1.0)
        
        # Fog for atmosphere (less dense for better visibility)
        glEnable(GL_FOG)
        glFogi(GL_FOG_MODE, GL_EXP2)
        glFogfv(GL_FOG_COLOR, [0.03, 0.03, 0.08, 1.0])
        glFogf(GL_FOG_DENSITY, 0.008)
        
        self._build_table_display_list()
        self._build_card_display_list()
        self.initialized = True

    def _build_table_display_list(self):
        self.table_display_list = glGenLists(1)
        glNewList(self.table_display_list, GL_COMPILE)
        self._draw_table_geometry()
        glEndList()

    def _build_card_display_list(self):
        self.card_display_list = glGenLists(1)
        glNewList(self.card_display_list, GL_COMPILE)
        self._draw_card_geometry()
        glEndList()

    def _draw_table_geometry(self):
        # Table top - large circular table
        radius = 10.0
        segments = 64
        
        # Table surface
        glNormal3f(0, 1, 0)
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(*COLOR_TABLE)
        glVertex3f(0, 0, 0)
        for i in range(segments + 1):
            angle = 2 * math.pi * i / segments
            x = radius * math.cos(angle)
            z = radius * math.sin(angle)
            glVertex3f(x, 0, z)
        glEnd()
        
        # Table edge ring
        edge_height = 0.3
        glBegin(GL_QUAD_STRIP)
        for i in range(segments + 1):
            angle = 2 * math.pi * i / segments
            x = radius * math.cos(angle)
            z = radius * math.sin(angle)
            nx = math.cos(angle)
            nz = math.sin(angle)
            glNormal3f(nx, 0, nz)
            glColor4f(0.25, 0.12, 0.05, 1.0)
            glVertex3f(x, 0, z)
            glVertex3f(x, -edge_height, z)
        glEnd()
        
        # Felt pattern - inner circle
        glNormal3f(0, 1, 0)
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(0.06, 0.28, 0.1, 1.0)
        glVertex3f(0, 0.005, 0)
        inner_r = 8.0
        for i in range(segments + 1):
            angle = 2 * math.pi * i / segments
            x = inner_r * math.cos(angle)
            z = inner_r * math.sin(angle)
            glVertex3f(x, 0.005, z)
        glEnd()
        
        # Center circle decoration
        glBegin(GL_LINE_LOOP)
        glColor4f(0.1, 0.4, 0.15, 1.0)
        center_r = 3.0
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            x = center_r * math.cos(angle)
            z = center_r * math.sin(angle)
            glVertex3f(x, 0.01, z)
        glEnd()
        
        # UNO logo area in center
        glBegin(GL_TRIANGLE_FAN)
        glColor4f(0.9, 0.15, 0.15, 0.3)
        glVertex3f(0, 0.012, 0)
        logo_r = 1.2
        for i in range(segments + 1):
            angle = 2 * math.pi * i / segments
            glVertex3f(logo_r * math.cos(angle), 0.012, logo_r * math.sin(angle))
        glEnd()

    def _draw_card_geometry(self):
        w = CARD_WIDTH / 2
        h = CARD_HEIGHT / 2
        d = CARD_DEPTH / 2
        
        # Front face
        glNormal3f(0, 0, 1)
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, d)
        glVertex3f(w, -h, d)
        glVertex3f(w, h, d)
        glVertex3f(-w, h, d)
        glEnd()
        
        # Back face
        glNormal3f(0, 0, -1)
        glBegin(GL_QUADS)
        glVertex3f(w, -h, -d)
        glVertex3f(-w, -h, -d)
        glVertex3f(-w, h, -d)
        glVertex3f(w, h, -d)
        glEnd()
        
        # Edges
        glNormal3f(1, 0, 0)
        glBegin(GL_QUADS)
        glVertex3f(w, -h, d)
        glVertex3f(w, -h, -d)
        glVertex3f(w, h, -d)
        glVertex3f(w, h, d)
        glEnd()
        
        glNormal3f(-1, 0, 0)
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, -d)
        glVertex3f(-w, -h, d)
        glVertex3f(-w, h, d)
        glVertex3f(-w, h, -d)
        glEnd()
        
        glNormal3f(0, 1, 0)
        glBegin(GL_QUADS)
        glVertex3f(-w, h, d)
        glVertex3f(w, h, d)
        glVertex3f(w, h, -d)
        glVertex3f(-w, h, -d)
        glEnd()
        
        glNormal3f(0, -1, 0)
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, -d)
        glVertex3f(w, -h, -d)
        glVertex3f(w, -h, d)
        glVertex3f(-w, -h, d)
        glEnd()

    def setup_camera(self, dt: float):
        self.camera_angle += (self.target_camera_angle - self.camera_angle) * 2.0 * dt
        self.ambient_rotation += dt * 2.0
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(55, SCREEN_WIDTH / SCREEN_HEIGHT, 0.1, 100.0)  # Wider FOV from 45
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        cam_x = self.camera_x + math.sin(math.radians(self.camera_angle)) * 0.5
        cam_z = self.camera_z + math.cos(math.radians(self.camera_angle)) * 0.5
        gluLookAt(
            cam_x, self.camera_y, cam_z,
            self.camera_target_x, self.camera_target_y, self.camera_target_z,
            0, 1, 0
        )

    def draw_card_3d(self, card: Card, face_up: bool = True, highlight: bool = False):
        glPushMatrix()
        glTranslatef(card.x, card.y, card.z)
        glRotatef(card.rotation_x, 1, 0, 0)
        glRotatef(card.rotation_y, 0, 1, 0)
        glRotatef(card.rotation_z, 0, 0, 1)
        glScalef(card.scale, card.scale, card.scale)
        
        if highlight or card.glow > 0:
            glow_intensity = card.glow if not highlight else 1.0
            self._draw_card_glow(card, glow_intensity)
        
        # Draw card body
        if face_up and card.face_up:
            self._draw_card_front(card)
        else:
            self._draw_card_back()
        glPopMatrix()

    def _draw_card_glow(self, card: Card, intensity: float):
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        color = UNO_COLOR_MAP.get(card.color, COLOR_WHITE)
        w = CARD_WIDTH / 2 + 0.12
        h = CARD_HEIGHT / 2 + 0.12
        glBegin(GL_QUADS)
        glColor4f(color[0], color[1], color[2], 0.4 * intensity)
        glVertex3f(-w, -h, CARD_DEPTH / 2 + 0.01)
        glVertex3f(w, -h, CARD_DEPTH / 2 + 0.01)
        glVertex3f(w, h, CARD_DEPTH / 2 + 0.01)
        glVertex3f(-w, h, CARD_DEPTH / 2 + 0.01)
        glEnd()
        glPopAttrib()

    def _draw_card_front(self, card: Card):
        color = UNO_COLOR_MAP.get(card.color, COLOR_WHITE)
        w = CARD_WIDTH / 2
        h = CARD_HEIGHT / 2
        d = CARD_DEPTH / 2
        
        # Main card body with color
        glColor4f(color[0], color[1], color[2], card.alpha)
        
        # Front face
        glNormal3f(0, 0, 1)
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, d)
        glVertex3f(w, -h, d)
        glVertex3f(w, h, d)
        glVertex3f(-w, h, d)
        glEnd()
        
        # White oval in center
        glColor4f(1, 1, 1, card.alpha * 0.95)
        glNormal3f(0, 0, 1)
        oval_w = w * 0.75
        oval_h = h * 0.55
        segments = 24
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(0, 0, d + 0.002)
        for i in range(segments + 1):
            angle = 2 * math.pi * i / segments
            # Tilted oval
            ox = oval_w * math.cos(angle)
            oy = oval_h * math.sin(angle)
            # Rotate 30 degrees
            rot_angle = math.radians(30)
            rx = ox * math.cos(rot_angle) - oy * math.sin(rot_angle)
            ry = ox * math.sin(rot_angle) + oy * math.cos(rot_angle)
            glVertex3f(rx, ry, d + 0.002)
        glEnd()
        
        # Card value/symbol on the white oval
        self._draw_card_symbol(card, d + 0.004)
        
        # Corner indicators
        self._draw_corner_text(card, w, h, d + 0.003)
        
        # Card edges (sides)
        glColor4f(color[0] * 0.75, color[1] * 0.75, color[2] * 0.75, card.alpha)
        
        # Right edge
        glNormal3f(1, 0, 0)
        glBegin(GL_QUADS)
        glVertex3f(w, -h, d)
        glVertex3f(w, -h, -d)
        glVertex3f(w, h, -d)
        glVertex3f(w, h, d)
        glEnd()
        
        # Left edge
        glNormal3f(-1, 0, 0)
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, -d)
        glVertex3f(-w, -h, d)
        glVertex3f(-w, h, d)
        glVertex3f(-w, h, -d)
        glEnd()
        
        # Top edge
        glNormal3f(0, 1, 0)
        glBegin(GL_QUADS)
        glVertex3f(-w, h, d)
        glVertex3f(w, h, d)
        glVertex3f(w, h, -d)
        glVertex3f(-w, h, -d)
        glEnd()
        
        # Bottom edge
        glNormal3f(0, -1, 0)
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, -d)
        glVertex3f(w, -h, -d)
        glVertex3f(w, -h, d)
        glVertex3f(-w, -h, d)
        glEnd()
        
        # Back face (dark)
        glColor4f(0.1, 0.1, 0.35, card.alpha)
        glNormal3f(0, 0, -1)
        glBegin(GL_QUADS)
        glVertex3f(w, -h, -d)
        glVertex3f(-w, -h, -d)
        glVertex3f(-w, h, -d)
        glVertex3f(w, h, -d)
        glEnd()

    def _draw_card_symbol(self, card: Card, z_offset: float):
        """Draw the card's symbol/number in the center"""
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        color = UNO_COLOR_MAP.get(card.color, COLOR_BLACK)
        if card.card_type == CardType.NUMBER:
            self._draw_number(card.value, 0, 0, z_offset, color, 0.28)
        elif card.card_type == CardType.SKIP:
            self._draw_skip_symbol(0, 0, z_offset, color, 0.33)
        elif card.card_type == CardType.REVERSE:
            self._draw_reverse_symbol(0, 0, z_offset, color, 0.33)
        elif card.card_type == CardType.DRAW_TWO:
            self._draw_draw_two_symbol(0, 0, z_offset, color, 0.28)
        elif card.card_type == CardType.WILD:
            self._draw_wild_symbol(0, 0, z_offset, 0.33)
        elif card.card_type == CardType.WILD_DRAW_FOUR:
            self._draw_wild_draw_four_symbol(0, 0, z_offset, 0.28)
        glPopAttrib()

    def _draw_number(self, num: int, x: float, y: float, z: float,
                     color: tuple, size: float):
        glColor4f(color[0], color[1], color[2], 1.0)
        # Draw number as geometric shapes
        segments_data = self._get_digit_segments(num)
        seg_w = size * 0.33
        seg_h = size * 0.66
        for seg in segments_data:
            if seg == 0:  # top horizontal
                self._draw_rect(x - seg_w, y + seg_h, z, seg_w * 2, size * 0.09)
            elif seg == 1:  # top-right vertical
                self._draw_rect(x + seg_w - size * 0.09, y + size * 0.05, z, size * 0.09, seg_h - size * 0.05)
            elif seg == 2:  # bottom-right vertical
                self._draw_rect(x + seg_w - size * 0.09, y - seg_h, z, size * 0.09, seg_h - size * 0.05)
            elif seg == 3:  # bottom horizontal
                self._draw_rect(x - seg_w, y - seg_h, z, seg_w * 2, size * 0.09)
            elif seg == 4:  # bottom-left vertical
                self._draw_rect(x - seg_w, y - seg_h, z, size * 0.09, seg_h - size * 0.05)
            elif seg == 5:  # top-left vertical
                self._draw_rect(x - seg_w, y + size * 0.05, z, size * 0.09, seg_h - size * 0.05)
            elif seg == 6:  # middle horizontal
                self._draw_rect(x - seg_w, y - size * 0.04, z, seg_w * 2, size * 0.09)

    def _get_digit_segments(self, digit: int) -> list:
        segment_map = {
            0: [0, 1, 2, 3, 4, 5],
            1: [1, 2],
            2: [0, 1, 6, 4, 3],
            3: [0, 1, 6, 2, 3],
            4: [5, 6, 1, 2],
            5: [0, 5, 6, 2, 3],
            6: [0, 5, 4, 3, 2, 6],
            7: [0, 1, 2],
            8: [0, 1, 2, 3, 4, 5, 6],
            9: [0, 1, 2, 3, 5, 6],
        }
        return segment_map.get(digit, [])

    def _draw_rect(self, x: float, y: float, z: float, w: float, h: float):
        glBegin(GL_QUADS)
        glVertex3f(x, y, z)
        glVertex3f(x + w, y, z)
        glVertex3f(x + w, y + h, z)
        glVertex3f(x, y + h, z)
        glEnd()

    def _draw_skip_symbol(self, x: float, y: float, z: float,
                          color: tuple, size: float):
        glColor4f(color[0], color[1], color[2], 1.0)
        segments = 24
        # Outer circle
        glBegin(GL_LINE_LOOP)
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            glVertex3f(x + size * math.cos(angle), y + size * math.sin(angle), z)
        glEnd()
        # Diagonal line (thicker)
        glLineWidth(4)
        glBegin(GL_LINES)
        a = math.radians(45)
        glVertex3f(x + size * math.cos(a), y + size * math.sin(a), z)
        glVertex3f(x - size * math.cos(a), y - size * math.sin(a), z)
        glEnd()
        glLineWidth(1)
        # Fill circle
        glColor4f(color[0], color[1], color[2], 0.35)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(x, y, z)
        for i in range(segments + 1):
            angle = 2 * math.pi * i / segments
            glVertex3f(x + size * math.cos(angle), y + size * math.sin(angle), z)
        glEnd()

    def _draw_reverse_symbol(self, x: float, y: float, z: float,
                             color: tuple, size: float):
        glColor4f(color[0], color[1], color[2], 1.0)
        # Two curved arrows
        for direction in [1, -1]:
            glBegin(GL_LINE_STRIP)
            for i in range(13):
                angle = math.pi * i / 12 + (0 if direction == 1 else math.pi)
                px = x + size * 0.75 * math.cos(angle)
                py = y + size * 0.45 * math.sin(angle) * direction
                glVertex3f(px, py, z)
            glEnd()
            # Arrow head
            end_angle = math.pi + (0 if direction == 1 else math.pi)
            ex = x + size * 0.75 * math.cos(end_angle)
            ey = y + size * 0.45 * math.sin(end_angle) * direction
            glBegin(GL_TRIANGLES)
            glVertex3f(ex, ey, z)
            glVertex3f(ex + 0.12 * direction, ey + 0.12, z)
            glVertex3f(ex + 0.12 * direction, ey - 0.12, z)
            glEnd()

    def _draw_draw_two_symbol(self, x: float, y: float, z: float,
                              color: tuple, size: float):
        glColor4f(color[0], color[1], color[2], 1.0)
        # Two overlapping rectangles (mini cards)
        for i, offset in enumerate([-0.07, 0.07]):
            cx = x + offset
            cy = y + offset
            cw = size * 0.45
            ch = size * 0.65
            glBegin(GL_LINE_LOOP)
            glVertex3f(cx - cw, cy - ch, z)
            glVertex3f(cx + cw, cy - ch, z)
            glVertex3f(cx + cw, cy + ch, z)
            glVertex3f(cx - cw, cy + ch, z)
            glEnd()
            # Fill
            glColor4f(color[0], color[1], color[2], 0.25 + i * 0.15)
            glBegin(GL_QUADS)
            glVertex3f(cx - cw, cy - ch, z)
            glVertex3f(cx + cw, cy - ch, z)
            glVertex3f(cx + cw, cy + ch, z)
            glVertex3f(cx - cw, cy + ch, z)
            glEnd()
            glColor4f(color[0], color[1], color[2], 1.0)

    def _draw_wild_symbol(self, x: float, y: float, z: float, size: float):
        # Four colored quadrants
        colors = [COLOR_RED, COLOR_BLUE, COLOR_GREEN, COLOR_YELLOW]
        for i, col in enumerate(colors):
            angle_start = math.pi / 2 * i
            angle_end = math.pi / 2 * (i + 1)
            glColor4f(col[0], col[1], col[2], 1.0)
            glBegin(GL_TRIANGLE_FAN)
            glVertex3f(x, y, z)
            for j in range(9):
                a = angle_start + (angle_end - angle_start) * j / 8
                glVertex3f(x + size * math.cos(a), y + size * math.sin(a), z)
            glEnd()

    def _draw_wild_draw_four_symbol(self, x: float, y: float, z: float,
                                    size: float):
        # Four colored mini cards
        colors = [COLOR_RED, COLOR_BLUE, COLOR_GREEN, COLOR_YELLOW]
        offsets = [(-0.09, 0.09), (0.09, 0.09), (-0.09, -0.09), (0.09, -0.09)]
        for i, (col, (ox, oy)) in enumerate(zip(colors, offsets)):
            glColor4f(col[0], col[1], col[2], 0.95)
            cw = size * 0.33
            ch = size * 0.5
            glBegin(GL_QUADS)
            glVertex3f(x + ox - cw, y + oy - ch, z + i * 0.001)
            glVertex3f(x + ox + cw, y + oy - ch, z + i * 0.001)
            glVertex3f(x + ox + cw, y + oy + ch, z + i * 0.001)
            glVertex3f(x + ox - cw, y + oy + ch, z + i * 0.001)
            glEnd()
            # Border
            glColor4f(0, 0, 0, 1.0)
            glBegin(GL_LINE_LOOP)
            glVertex3f(x + ox - cw, y + oy - ch, z + i * 0.001 + 0.001)
            glVertex3f(x + ox + cw, y + oy - ch, z + i * 0.001 + 0.001)
            glVertex3f(x + ox + cw, y + oy + ch, z + i * 0.001 + 0.001)
            glVertex3f(x + ox - cw, y + oy + ch, z + i * 0.001 + 0.001)
            glEnd()

    def _draw_corner_text(self, card: Card, w: float, h: float, z: float):
        """Draw small indicators in corners"""
        color = UNO_COLOR_MAP.get(card.color, COLOR_BLACK)
        glColor4f(1, 1, 1, 0.95)
        if card.card_type == CardType.NUMBER:
            # Small number in top-left and bottom-right
            self._draw_number(card.value, -w + 0.17, h - 0.22, z, color, 0.12)
            glPushMatrix()
            glTranslatef(w - 0.17, -h + 0.22, 0)
            glRotatef(180, 0, 0, 1)
            glTranslatef(0, 0, 0)
            self._draw_number(card.value, 0, 0, z, color, 0.12)
            glPopMatrix()

    def _draw_card_back(self):
        w = CARD_WIDTH / 2
        h = CARD_HEIGHT / 2
        d = CARD_DEPTH / 2
        
        # Dark blue back
        glColor4f(*COLOR_CARD_BACK)
        glNormal3f(0, 0, 1)
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, d)
        glVertex3f(w, -h, d)
        glVertex3f(w, h, d)
        glVertex3f(-w, h, d)
        glEnd()
        
        # Red oval decoration
        glColor4f(0.85, 0.15, 0.15, 1.0)
        segments = 20
        oval_w = w * 0.65
        oval_h = h * 0.45
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(0, 0, d + 0.002)
        for i in range(segments + 1):
            angle = 2 * math.pi * i / segments
            ox = oval_w * math.cos(angle)
            oy = oval_h * math.sin(angle)
            rot = math.radians(30)
            rx = ox * math.cos(rot) - oy * math.sin(rot)
            ry = ox * math.sin(rot) + oy * math.cos(rot)
            glVertex3f(rx, ry, d + 0.002)
        glEnd()
        
        # "UNO" text outline on back
        glColor4f(1, 0.95, 0.1, 1.0)
        glBegin(GL_LINE_LOOP)
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            ox = oval_w * 0.88 * math.cos(angle)
            oy = oval_h * 0.88 * math.sin(angle)
            rot = math.radians(30)
            rx = ox * math.cos(rot) - oy * math.sin(rot)
            ry = ox * math.sin(rot) + oy * math.cos(rot)
            glVertex3f(rx, ry, d + 0.003)
        glEnd()
        
        # Card edges
        glColor4f(0.12, 0.12, 0.4, 1.0)
        glNormal3f(1, 0, 0)
        glBegin(GL_QUADS)
        glVertex3f(w, -h, d)
        glVertex3f(w, -h, -d)
        glVertex3f(w, h, -d)
        glVertex3f(w, h, d)
        glEnd()
        
        glNormal3f(-1, 0, 0)
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, -d)
        glVertex3f(-w, -h, d)
        glVertex3f(-w, h, d)
        glVertex3f(-w, h, -d)
        glEnd()
        
        glNormal3f(0, 1, 0)
        glBegin(GL_QUADS)
        glVertex3f(-w, h, d)
        glVertex3f(w, h, d)
        glVertex3f(w, h, -d)
        glVertex3f(-w, h, -d)
        glEnd()
        
        glNormal3f(0, -1, 0)
        glBegin(GL_QUADS)
        glVertex3f(-w, -h, -d)
        glVertex3f(w, -h, -d)
        glVertex3f(w, -h, d)
        glVertex3f(-w, -h, d)
        glEnd()
        
        # Other face
        glColor4f(0.12, 0.12, 0.4, 1.0)
        glNormal3f(0, 0, -1)
        glBegin(GL_QUADS)
        glVertex3f(w, -h, -d)
        glVertex3f(-w, -h, -d)
        glVertex3f(-w, h, -d)
        glVertex3f(w, h, -d)
        glEnd()

    def draw_table(self):
        if self.table_display_list:
            glCallList(self.table_display_list)

    def draw_deck_pile(self, deck_count: int, x: float = -3.5, z: float = 0.0):
        """Draw the draw pile as a stack of cards - MORE VISIBLE POSITION"""
        max_visible = min(deck_count, 25)
        for i in range(max_visible):
            glPushMatrix()
            glTranslatef(x, 0.15 + i * 0.04, z)
            glRotatef(-85, 1, 0, 0)  # Better viewing angle
            # Slight random offset for realism
            glTranslatef(
                math.sin(i * 1.7) * 0.03,
                math.cos(i * 2.3) * 0.03,
                0
            )
            glRotatef(math.sin(i * 0.8) * 2.5, 0, 0, 1)
            self._draw_card_back()
            glPopMatrix()

    def draw_discard_pile(self, cards: List[Card]):
        """Draw the discard pile - ENLARGED AND MORE VISIBLE"""
        if not cards:
            return
        # Show last few cards with slight offsets
        visible = cards[-min(6, len(cards)):]
        for i, card in enumerate(visible):
            glPushMatrix()
            glTranslatef(3.5, 0.15 + i * 0.04, 0)  # Moved right and raised
            glRotatef(-85, 1, 0, 0)  # Better viewing angle
            glTranslatef(
                math.sin(card.id * 1.3) * 0.06,
                math.cos(card.id * 0.9) * 0.06,
                0
            )
            glRotatef(card.id * 7 % 30 - 15, 0, 0, 1)
            card_copy = Card(color=card.color, card_type=card.card_type,
                           value=card.value, face_up=True, alpha=1.0)
            self._draw_card_front(card_copy)
            glPopMatrix()

    def draw_particle(self, particle: Particle):
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        alpha = particle.life / particle.max_life
        glColor4f(particle.color[0], particle.color[1], particle.color[2],
                 alpha * particle.color[3])
        glPushMatrix()
        glTranslatef(particle.x, particle.y, particle.z)
        # Billboard the particle
        modelview = glGetFloatv(GL_MODELVIEW_MATRIX)
        glLoadIdentity()
        glTranslatef(modelview[3][0], modelview[3][1], modelview[3][2])
        s = particle.size * (0.6 + 0.4 * alpha)
        glBegin(GL_QUADS)
        glVertex3f(-s, -s, 0)
        glVertex3f(s, -s, 0)
        glVertex3f(s, s, 0)
        glVertex3f(-s, s, 0)
        glEnd()
        glPopMatrix()
        glPopAttrib()

    def draw_color_chooser(self, selected_idx: int = -1):
        """Draw the color selection overlay - LARGER AND MORE VISIBLE"""
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        
        # Semi-transparent overlay
        glColor4f(0, 0, 0, 0.75)
        glBegin(GL_QUADS)
        glVertex2f(0, 0)
        glVertex2f(SCREEN_WIDTH, 0)
        glVertex2f(SCREEN_WIDTH, SCREEN_HEIGHT)
        glVertex2f(0, SCREEN_HEIGHT)
        glEnd()
        
        # Color buttons - LARGER
        colors = [COLOR_RED, COLOR_BLUE, COLOR_GREEN, COLOR_YELLOW]
        names = ['RED', 'BLUE', 'GREEN', 'YELLOW']
        button_size = 110  # Increased from 80
        total_width = 4 * button_size + 3 * 30
        start_x = (SCREEN_WIDTH - total_width) / 2
        y = SCREEN_HEIGHT / 2 - button_size / 2
        
        for i, (color, name) in enumerate(zip(colors, names)):
            x = start_x + i * (button_size + 30)
            # Glow effect for selected
            if i == selected_idx:
                glColor4f(1, 1, 1, 0.6)
                pad = 12
                glBegin(GL_QUADS)
                glVertex2f(x - pad, y - pad)
                glVertex2f(x + button_size + pad, y - pad)
                glVertex2f(x + button_size + pad, y + button_size + pad)
                glVertex2f(x - pad, y + button_size + pad)
                glEnd()
            
            glColor4f(color[0], color[1], color[2], 1.0)
            glBegin(GL_QUADS)
            glVertex2f(x, y)
            glVertex2f(x + button_size, y)
            glVertex2f(x + button_size, y + button_size)
            glVertex2f(x, y + button_size)
            glEnd()
            
            # Border
            glColor4f(1, 1, 1, 0.9)
            glLineWidth(3)
            glBegin(GL_LINE_LOOP)
            glVertex2f(x, y)
            glVertex2f(x + button_size, y)
            glVertex2f(x + button_size, y + button_size)
            glVertex2f(x, y + button_size)
            glEnd()
            
            # Color name text
            glColor4f(1, 1, 1, 1.0)
            glRasterPos2f(x + button_size/2 - 25, SCREEN_HEIGHT - (y + button_size/2 + 10))
            for c in name:
                glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))
        
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glPopAttrib()

    def draw_arrow_indicator(self, direction: Direction, time_val: float):
        """Draw direction arrow on the table"""
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        glColor4f(1, 1, 1, 0.25 + 0.1 * math.sin(time_val * 3))
        radius = 4.5
        segments = 32
        arrow_dir = 1 if direction == Direction.CLOCKWISE else -1
        glBegin(GL_LINE_STRIP)
        for i in range(segments):
            angle = 2 * math.pi * i / segments * arrow_dir + time_val * 0.5 * arrow_dir
            x = radius * math.cos(angle)
            z = radius * math.sin(angle)
            glVertex3f(x, 0.025, z)
        glEnd()
        # Arrowhead
        angle = 2 * math.pi + time_val * 0.5 * arrow_dir
        ax = radius * math.cos(angle)
        az = radius * math.sin(angle)
        glBegin(GL_TRIANGLES)
        glVertex3f(ax, 0.025, az)
        a2 = angle - 0.25 * arrow_dir
        glVertex3f((radius + 0.4) * math.cos(a2), 0.025, (radius + 0.4) * math.sin(a2))
        glVertex3f((radius - 0.4) * math.cos(a2), 0.025, (radius - 0.4) * math.sin(a2))
        glEnd()
        glPopAttrib()

    def screen_to_ray(self, mouse_x: int, mouse_y: int):
        """Convert screen coordinates to a 3D ray"""
        viewport = glGetIntegerv(GL_VIEWPORT)
        modelview = glGetDoublev(GL_MODELVIEW_MATRIX)
        projection = glGetDoublev(GL_PROJECTION_MATRIX)
        win_x = float(mouse_x)
        win_y = float(viewport[3] - mouse_y)
        near = gluUnProject(win_x, win_y, 0.0, modelview, projection, viewport)
        far = gluUnProject(win_x, win_y, 1.0, modelview, projection, viewport)
        direction = (far[0] - near[0], far[1] - near[1], far[2] - near[2])
        length = math.sqrt(sum(d * d for d in direction))
        if length > 0:
            direction = tuple(d / length for d in direction)
        return near, direction

    def ray_intersects_card(self, ray_origin, ray_dir, card: Card) -> bool:
        """Check if a ray intersects a card's bounding box"""
        # Simplified AABB intersection with larger hitbox for better UX
        hw = CARD_WIDTH / 2 * card.scale * 1.3
        hh = CARD_HEIGHT / 2 * card.scale * 1.3
        hd = 0.4  # Generous depth for clicking
        min_bound = (card.x - hw, card.y - hh, card.z - hd)
        max_bound = (card.x + hw, card.y + hh, card.z + hd)
        
        tmin = float('-inf')
        tmax = float('inf')
        for i in range(3):
            if abs(ray_dir[i]) < 1e-8:
                if ray_origin[i] < min_bound[i] or ray_origin[i] > max_bound[i]:
                    return False
            else:
                t1 = (min_bound[i] - ray_origin[i]) / ray_dir[i]
                t2 = (max_bound[i] - ray_origin[i]) / ray_dir[i]
                if t1 > t2:
                    t1, t2 = t2, t1
                tmin = max(tmin, t1)
                tmax = min(tmax, t2)
                if tmin > tmax:
                    return False
        return True

# ============================================================================
# HUD RENDERER (2D overlay) - ENHANCED VISIBILITY
# ============================================================================
class HUDRenderer:
    def __init__(self):
        self.font = None
        self.small_font = None
        self.large_font = None
        self.title_font = None

    def init_fonts(self):
        pygame.font.init()
        self.font = pygame.font.SysFont('Arial', 30)  # Increased from 24
        self.small_font = pygame.font.SysFont('Arial', 24)  # Increased from 18
        self.large_font = pygame.font.SysFont('Arial', 48, bold=True)  # Increased from 36
        self.title_font = pygame.font.SysFont('Arial', 90, bold=True)  # Increased from 72

    def render_text_to_surface(self, text: str, font, color=(255, 255, 255),
                              bg_color=None) -> pygame.Surface:
        if bg_color:
            return font.render(text, True, color, bg_color)
        return font.render(text, True, color)

    def draw_text_2d(self, text: str, x: int, y: int, font=None,
                    color=(255, 255, 255, 255)):
        if font is None:
            font = self.font
        surface = font.render(text, True, color[:3])
        text_data = pygame.image.tostring(surface, "RGBA", True)
        w, h = surface.get_size()
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        glRasterPos2f(x, SCREEN_HEIGHT - y - h)
        glDrawPixels(w, h, GL_RGBA, GL_UNSIGNED_BYTE, text_data)
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glPopAttrib()

    def draw_hud(self, game):
        """Draw all HUD elements"""
        self._draw_player_info(game)
        self._draw_game_info(game)
        self._draw_current_color(game)
        self._draw_messages(game)
        self._draw_controls_help(game)

    def _draw_player_info(self, game):
        """Draw player info panels - LARGER AND MORE READABLE"""
        for i, player in enumerate(game.players):
            is_current = (i == game.current_player_idx)
            x = 15
            y = 15 + i * 100  # Increased spacing from 80
            
            # Background panel
            glPushAttrib(GL_ALL_ATTRIB_BITS)
            glDisable(GL_LIGHTING)
            glDisable(GL_DEPTH_TEST)
            glMatrixMode(GL_PROJECTION)
            glPushMatrix()
            glLoadIdentity()
            glOrtho(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, -1, 1)
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glLoadIdentity()
            
            # Panel background
            panel_w = 280  # Increased from 220
            panel_h = 85   # Increased from 65
            sy = SCREEN_HEIGHT - y - panel_h
            
            if is_current:
                glColor4f(0.15, 0.45, 0.15, 0.85)
            else:
                glColor4f(0.08, 0.08, 0.18, 0.65)
            glBegin(GL_QUADS)
            glVertex2f(x, sy)
            glVertex2f(x + panel_w, sy)
            glVertex2f(x + panel_w, sy + panel_h)
            glVertex2f(x, sy + panel_h)
            glEnd()
            
            # Border
            if is_current:
                glColor4f(0.25, 1.0, 0.25, 0.9)
            else:
                glColor4f(0.5, 0.5, 0.75, 0.6)
            glLineWidth(3)
            glBegin(GL_LINE_LOOP)
            glVertex2f(x, sy)
            glVertex2f(x + panel_w, sy)
            glVertex2f(x + panel_w, sy + panel_h)
            glVertex2f(x, sy + panel_h)
            glEnd()
            
            glPopMatrix()
            glMatrixMode(GL_PROJECTION)
            glPopMatrix()
            glMatrixMode(GL_MODELVIEW)
            glPopAttrib()
            
            # Player name
            name_color = (120, 255, 120) if is_current else (220, 220, 220)
            prefix = "► " if is_current else "  "
            ai_tag = " (AI)" if player.is_ai else " (YOU)"
            self.draw_text_2d(f"{prefix}{player.name}{ai_tag}", x + 12, y + 10,
                            self.font, name_color + (255,))
            self.draw_text_2d(f"Cards: {len(player.hand)}  Score: {player.score}",
                            x + 12, y + 50, self.small_font, (200, 200, 240, 255))

    def _draw_game_info(self, game):
        """Draw game state info - LARGER AND MORE PROMINENT"""
        # Direction indicator text
        dir_text = "Direction: ➜ Clockwise" if game.direction == Direction.CLOCKWISE \
            else "Direction: ⟲ Counter-Clockwise"
        self.draw_text_2d(dir_text, SCREEN_WIDTH - 320, 15, self.font,
                         (220, 220, 255, 255))
        
        # Deck count
        self.draw_text_2d(f"Deck: {len(game.draw_pile)} cards",
                         SCREEN_WIDTH - 320, 50, self.small_font,
                         (200, 200, 200, 255))
        
        # Turn counter
        self.draw_text_2d(f"Turn: {game.turn_count}",
                         SCREEN_WIDTH - 320, 78, self.small_font,
                         (200, 200, 200, 255))

    def _draw_current_color(self, game):
        """Draw current color indicator - LARGER AND MORE PROMINENT"""
        if game.current_color:
            color = UNO_COLOR_MAP.get(game.current_color, COLOR_WHITE)
            r, g, b = int(color[0] * 255), int(color[1] * 255), int(color[2] * 255)
            glPushAttrib(GL_ALL_ATTRIB_BITS)
            glDisable(GL_LIGHTING)
            glDisable(GL_DEPTH_TEST)
            glMatrixMode(GL_PROJECTION)
            glPushMatrix()
            glLoadIdentity()
            glOrtho(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, -1, 1)
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glLoadIdentity()
            
            cx = SCREEN_WIDTH // 2
            cy = 35
            size = 28  # Increased from 20
            glColor4f(color[0], color[1], color[2], 1.0)
            glBegin(GL_QUADS)
            sy = SCREEN_HEIGHT - cy - size
            glVertex2f(cx - size, sy)
            glVertex2f(cx + size, sy)
            glVertex2f(cx + size, sy + size * 2)
            glVertex2f(cx - size, sy + size * 2)
            glEnd()
            
            glColor4f(1, 1, 1, 0.9)
            glLineWidth(3)
            glBegin(GL_LINE_LOOP)
            glVertex2f(cx - size, sy)
            glVertex2f(cx + size, sy)
            glVertex2f(cx + size, sy + size * 2)
            glVertex2f(cx - size, sy + size * 2)
            glEnd()
            
            glPopMatrix()
            glMatrixMode(GL_PROJECTION)
            glPopMatrix()
            glMatrixMode(GL_MODELVIEW)
            glPopAttrib()
            
            self.draw_text_2d(f"CURRENT COLOR: {game.current_color.upper()}",
                            cx - 100, 75, self.font, (255, 255, 255, 255))

    def _draw_messages(self, game):
        """Draw game messages - LARGER AND MORE VISIBLE"""
        if game.message and game.message_timer > 0:
            alpha = min(1.0, game.message_timer)
            a = int(alpha * 255)
            self.draw_text_2d(game.message,
                            SCREEN_WIDTH // 2 - len(game.message) * 9,
                            SCREEN_HEIGHT - 100,
                            self.large_font, (255, 255, 120, a))

    def _draw_controls_help(self, game):
        """Draw controls help at bottom - LARGER TEXT"""
        if game.state == GameState.PLAYING and not game.players[game.current_player_idx].is_ai:
            self.draw_text_2d(
                "CLICK CARD TO PLAY | RIGHT-CLICK TO DRAW | U = CALL UNO | ESC = MENU",
                15, SCREEN_HEIGHT - 40, self.small_font, (180, 180, 180, 220)
            )
        elif game.state == GameState.CHOOSING_COLOR:
            self.draw_text_2d(
                "CLICK A COLOR TO CHOOSE | KEYS: 1=RED 2=BLUE 3=GREEN 4=YELLOW",
                SCREEN_WIDTH // 2 - 280, SCREEN_HEIGHT // 2 - 100,
                self.font, (255, 255, 255, 255)
            )

    def draw_menu(self, game):
        """Draw main menu - ENHANCED VISIBILITY"""
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        
        # Background overlay
        glColor4f(0, 0, 0, 0.9)
        glBegin(GL_QUADS)
        glVertex2f(0, 0)
        glVertex2f(SCREEN_WIDTH, 0)
        glVertex2f(SCREEN_WIDTH, SCREEN_HEIGHT)
        glVertex2f(0, SCREEN_HEIGHT)
        glEnd()
        
        # Decorative border
        glColor4f(0.85, 0.2, 0.2, 0.9)
        glLineWidth(4)
        margin = 50
        glBegin(GL_LINE_LOOP)
        glVertex2f(margin, margin)
        glVertex2f(SCREEN_WIDTH - margin, margin)
        glVertex2f(SCREEN_WIDTH - margin, SCREEN_HEIGHT - margin)
        glVertex2f(margin, SCREEN_HEIGHT - margin)
        glEnd()
        
        # Inner decorative border
        glColor4f(0.95, 0.75, 0.15, 0.6)
        margin2 = 60
        glBegin(GL_LINE_LOOP)
        glVertex2f(margin2, margin2)
        glVertex2f(SCREEN_WIDTH - margin2, margin2)
        glVertex2f(SCREEN_WIDTH - margin2, SCREEN_HEIGHT - margin2)
        glVertex2f(margin2, SCREEN_HEIGHT - margin2)
        glEnd()
        
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glPopAttrib()
        
        # Title
        self.draw_text_2d("U N O", SCREEN_WIDTH // 2 - 120, 110,
                         self.title_font, (255, 60, 60, 255))
        self.draw_text_2d("3 D", SCREEN_WIDTH // 2 - 50, 200,
                         self.large_font, (255, 210, 60, 255))
        
        # Menu options
        options = game.menu_options
        for i, option in enumerate(options):
            y = 320 + i * 75  # Increased spacing
            is_selected = (i == game.menu_selection)
            if is_selected:
                color = (255, 255, 120, 255)
                prefix = "▶ "
            else:
                color = (220, 220, 220, 255)
                prefix = "  "
            self.draw_text_2d(f"{prefix}{option}", SCREEN_WIDTH // 2 - 140,
                            y, self.large_font, color)
        
        # Instructions
        self.draw_text_2d("USE ↑↓ TO NAVIGATE | ENTER TO SELECT | ESC TO QUIT",
                         SCREEN_WIDTH // 2 - 220, SCREEN_HEIGHT - 90,
                         self.font, (180, 180, 180, 220))

    def draw_game_over(self, game):
        """Draw game over screen - ENHANCED VISIBILITY"""
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        
        glColor4f(0, 0, 0, 0.85)
        glBegin(GL_QUADS)
        glVertex2f(0, 0)
        glVertex2f(SCREEN_WIDTH, 0)
        glVertex2f(SCREEN_WIDTH, SCREEN_HEIGHT)
        glVertex2f(0, SCREEN_HEIGHT)
        glEnd()
        
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        glPopAttrib()
        
        winner = game.winner
        if winner:
            self.draw_text_2d("🎉 GAME OVER 🎉", SCREEN_WIDTH // 2 - 180, 130,
                            self.title_font, (255, 225, 80, 255))
            self.draw_text_2d(f"{winner.name} WINS!",
                            SCREEN_WIDTH // 2 - 140, 240,
                            self.large_font, (120, 255, 120, 255))
            
            # Scores
            self.draw_text_2d("FINAL SCORES:", SCREEN_WIDTH // 2 - 70, 330,
                            self.font, (255, 255, 255, 255))
            for i, player in enumerate(sorted(game.players, key=lambda p: p.score, reverse=True)):
                color = (255, 225, 80, 255) if player == winner else (220, 220, 220, 255)
                self.draw_text_2d(
                    f"{i+1}. {player.name}: {player.score} points",
                    SCREEN_WIDTH // 2 - 130, 380 + i * 45,
                    self.font, color
                )
            
            self.draw_text_2d("PRESS ENTER FOR NEW GAME OR ESC TO QUIT",
                            SCREEN_WIDTH // 2 - 260, SCREEN_HEIGHT - 90,
                            self.font, (200, 200, 200, 255))

# ============================================================================
# SOUND MANAGER (Simple beeps using pygame)
# ============================================================================
class SoundManager:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        self._init_sounds()

    def _init_sounds(self):
        """Generate simple sound effects"""
        try:
            pygame.mixer.init(44100, -16, 1, 512)
            self._generate_sound('play', 440, 0.1)
            self._generate_sound('draw', 330, 0.08)
            self._generate_sound('skip', 550, 0.15)
            self._generate_sound('reverse', 660, 0.12)
            self._generate_sound('wild', 880, 0.2)
            self._generate_sound('uno', 1000, 0.3)
            self._generate_sound('win', 523, 0.5)
            self._generate_sound('error', 220, 0.15)
            self._generate_sound('click', 500, 0.05)
            self._generate_sound('hover', 600, 0.03)
        except Exception:
            self.enabled = False

    def _generate_sound(self, name: str, freq: float, duration: float):
        """Generate a simple sine wave sound"""
        try:
            sample_rate = 44100
            n_samples = int(sample_rate * duration)
            import numpy as np
            t = np.linspace(0, duration, n_samples, False)
            wave = np.sin(2 * np.pi * freq * t)
            # Apply envelope
            envelope = np.exp(-3 * t / duration)
            wave = (wave * envelope * 32767 * 0.35).astype(np.int16)
            sound = pygame.sndarray.make_sound(wave)
            self.sounds[name] = sound
        except ImportError:
            # numpy not available, create silence
            pass
        except Exception:
            pass

    def play(self, name: str):
        if self.enabled and name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass

# ============================================================================
# PARTICLE SYSTEM
# ============================================================================
class ParticleSystem:
    def __init__(self):
        self.particles: List[Particle] = []
        self.floating_texts: List[FloatingText] = []

    def emit_card_play(self, x: float, y: float, z: float, color: tuple):
        """Emit particles when a card is played"""
        for _ in range(25):  # Increased from 20
            self.particles.append(Particle(
                x=x + random.uniform(-0.25, 0.25),
                y=y + random.uniform(-0.1, 0.15),
                z=z + random.uniform(-0.25, 0.25),
                vx=random.uniform(-2.5, 2.5),
                vy=random.uniform(1.5, 5),
                vz=random.uniform(-2.5, 2.5),
                color=color,
                life=random.uniform(0.6, 1.8),
                max_life=1.8,
                size=random.uniform(0.04, 0.1)
            ))

    def emit_uno_call(self, x: float, y: float, z: float):
        """Emit special particles for UNO call"""
        colors = [COLOR_RED, COLOR_BLUE, COLOR_GREEN, COLOR_YELLOW]
        for _ in range(60):  # Increased from 50
            color = random.choice(colors)
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2.5, 7)
            self.particles.append(Particle(
                x=x, y=y, z=z,
                vx=math.cos(angle) * speed,
                vy=random.uniform(3.5, 9),
                vz=math.sin(angle) * speed,
                color=color,
                life=random.uniform(1.2, 3.5),
                max_life=3.5,
                size=random.uniform(0.06, 0.18)
            ))

    def emit_win(self, x: float, y: float, z: float):
        """Emit celebration particles"""
        colors = [COLOR_RED, COLOR_BLUE, COLOR_GREEN, COLOR_YELLOW, COLOR_GOLD]
        for _ in range(120):  # Increased from 100
            color = random.choice(colors)
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(4, 12)
            self.particles.append(Particle(
                x=x + random.uniform(-1.2, 1.2),
                y=y,
                z=z + random.uniform(-1.2, 1.2),
                vx=math.cos(angle) * speed,
                vy=random.uniform(6, 18),
                vz=math.sin(angle) * speed,
                color=color,
                life=random.uniform(2.5, 6),
                max_life=6,
                size=random.uniform(0.06, 0.25)
            ))

    def add_floating_text(self, text: str, x: float, y: float, z: float,
                         color: tuple = COLOR_WHITE, size: float = 1.0):
        self.floating_texts.append(FloatingText(
            text=text, x=x, y=y, z=z, color=color,
            life=2.5, max_life=2.5, size=size
        ))

    def update(self, dt: float):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]
        for ft in self.floating_texts:
            ft.update(dt)
        self.floating_texts = [ft for ft in self.floating_texts if ft.alive]

    def draw(self, renderer: Renderer3D):
        for p in self.particles:
            renderer.draw_particle(p)

# ============================================================================
# MAIN GAME CLASS - ENHANCED VISIBILITY & SLOWER AI TURNS
# ============================================================================
class UnoGame:
    def __init__(self):
        self.state = GameState.MENU
        self.players: List[Player] = []
        self.draw_pile: List[Card] = []
        self.discard_pile: List[Card] = []
        self.current_player_idx = 0
        self.direction = Direction.CLOCKWISE
        self.current_color = ''
        self.winner: Optional[Player] = None
        self.turn_count = 0
        
        # Animation and timing
        self.game_time = 0.0
        self.dt = 0.0
        self.message = ""
        self.message_timer = 0.0
        self.ai_think_timer = 0.0
        self.deal_timer = 0.0
        self.deal_card_index = 0
        
        # Menu
        self.menu_options = [
            "New Game (2 Players)",
            "New Game (3 Players)",
            "New Game (4 Players)",
            "Quit"
        ]
        self.menu_selection = 0
        
        # Color chooser
        self.color_choice_idx = -1
        self.pending_wild_card: Optional[Card] = None
        
        # Systems
        self.renderer = Renderer3D()
        self.hud = HUDRenderer()
        self.particles = ParticleSystem()
        self.sound = SoundManager()
        
        # Player hand layout
        self.player_hand_positions = []
        self.hovered_card_idx = -1
        self.selected_card_idx = -1
        
        # Camera shake
        self.shake_intensity = 0.0
        self.shake_timer = 0.0
        
        # Card animation queue
        self.animation_queue = []
        self.animating = False

    def init(self):
        """Initialize pygame and OpenGL"""
        pygame.init()
        pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT),
                               DOUBLEBUF | OPENGL)
        pygame.display.set_caption("UNO 3D - Ultimate Edition")
        self.renderer.init_gl()
        self.hud.init_fonts()
        self.clock = pygame.time.Clock()

    def new_game(self, num_players: int):
        """Start a new game"""
        self.players = []
        self.players.append(Player(name="You", is_ai=False, position_index=0))
        for i in range(1, num_players):
            names = ["Alice", "Bob", "Charlie", "Diana"]
            self.players.append(Player(
                name=names[i - 1] if i - 1 < len(names) else f"CPU {i}",
                is_ai=True,
                position_index=i
            ))
        
        # Build and shuffle deck
        self.draw_pile = DeckBuilder.build_deck()
        random.shuffle(self.draw_pile)
        self.discard_pile = []
        self.current_player_idx = 0
        self.direction = Direction.CLOCKWISE
        self.turn_count = 0
        self.winner = None
        self.message = ""
        self.message_timer = 0.0
        
        # Deal cards
        for player in self.players:
            player.hand = []
            for _ in range(7):
                if self.draw_pile:
                    card = self.draw_pile.pop()
                    card.face_up = not player.is_ai
                    player.hand.append(card)
        
        # Place first card on discard pile (must be a number card)
        while self.draw_pile:
            card = self.draw_pile.pop()
            if card.card_type == CardType.NUMBER:
                card.face_up = True
                self.discard_pile.append(card)
                self.current_color = card.color
                break
        else:
            # Put it back and reshuffle
            self.draw_pile.insert(0, card)
            random.shuffle(self.draw_pile)
        
        self._update_card_positions()
        self.state = GameState.PLAYING
        self.set_message("Game started! Your turn.", 3.5)

    def set_message(self, text: str, duration: float = 2.5):
        self.message = text
        self.message_timer = duration

    def shake_camera(self, intensity: float = 0.6, duration: float = 0.35):
        self.shake_intensity = intensity
        self.shake_timer = duration

    def draw_card(self, player: Player, count: int = 1) -> List[Card]:
        """Draw cards from the deck"""
        drawn = []
        for _ in range(count):
            if not self.draw_pile:
                self._reshuffle_discard()
            if self.draw_pile:
                card = self.draw_pile.pop()
                card.face_up = not player.is_ai
                player.hand.append(card)
                drawn.append(card)
                self.sound.play('draw')
        self._update_card_positions()
        return drawn

    def _reshuffle_discard(self):
        """Reshuffle discard pile into draw pile, keeping top card"""
        if len(self.discard_pile) <= 1:
            return
        top = self.discard_pile.pop()
        self.draw_pile = self.discard_pile[:]
        self.discard_pile = [top]
        random.shuffle(self.draw_pile)
        for card in self.draw_pile:
            card.face_up = False
        self.set_message("Deck reshuffled!", 2.5)

    def play_card(self, player: Player, card: Card, chosen_color: str = ''):
        """Play a card from player's hand"""
        if card not in player.hand:
            return False
        top_card = self.discard_pile[-1] if self.discard_pile else None
        if top_card and not card.can_play_on(top_card, self.current_color):
            return False
        
        # Remove from hand
        player.hand.remove(card)
        card.face_up = True
        
        # Set target position for animation
        card.target_x = 3.5  # Match discard pile position
        card.target_y = 0.6
        card.target_z = 0.0
        self.discard_pile.append(card)
        
        # Particle effect
        color = UNO_COLOR_MAP.get(card.color, COLOR_WHITE)
        self.particles.emit_card_play(3.5, 0.6, 0.0, color)
        
        # Handle card effects
        if card.card_type == CardType.SKIP:
            self._handle_skip(player)
            self.sound.play('skip')
        elif card.card_type == CardType.REVERSE:
            self._handle_reverse(player)
            self.sound.play('reverse')
        elif card.card_type == CardType.DRAW_TWO:
            self._handle_draw_two(player)
            self.sound.play('skip')
        elif card.card_type in (CardType.WILD, CardType.WILD_DRAW_FOUR):
            if chosen_color:
                self.current_color = chosen_color
            if card.card_type == CardType.WILD_DRAW_FOUR:
                self._handle_wild_draw_four(player)
                self.sound.play('wild')
                self.shake_camera(0.4, 0.3)
            else:
                self.current_color = card.color
            self.sound.play('play')
        else:
            # Update color for non-wild cards
            if card.color != 'wild':
                self.current_color = card.color
            self.sound.play('play')
        
        # Check for win
        if len(player.hand) == 0:
            self._handle_win(player)
            return True
        
        # Check UNO
        if len(player.hand) == 1 and not player.said_uno:
            if player.is_ai:
                if AIBrain.should_call_uno(player):
                    player.said_uno = True
                    self.set_message(f"{player.name} calls UNO!", 2.5)
                    self.particles.emit_uno_call(0, 2.5, 0)
                    self.sound.play('uno')
            # Human player must press U
        
        self._update_card_positions()
        
        # Next turn (unless skip/reverse already handled it)
        if card.card_type not in (CardType.SKIP, CardType.DRAW_TWO,
                                CardType.WILD_DRAW_FOUR):
            self._next_turn()
        return True

    def _handle_skip(self, player: Player):
        self._next_turn()  # Skip to next
        skipped = self.players[self.current_player_idx]
        self.set_message(f"{skipped.name} was skipped!", 2.5)
        self._next_turn()  # Then move to the one after
        self.shake_camera(0.3, 0.2)

    def _handle_reverse(self, player: Player):
        if len(self.players) == 2:
            # In 2 player, reverse acts as skip
            self._next_turn()
            self.set_message("Direction reversed! (acts as skip)", 2.5)
            self._next_turn()
        else:
            self.direction = (Direction.COUNTER_CLOCKWISE
                            if self.direction == Direction.CLOCKWISE
                            else Direction.CLOCKWISE)
            self.set_message("Direction reversed!", 2.5)
            self._next_turn()
        self.shake_camera(0.3, 0.2)

    def _handle_draw_two(self, player: Player):
        self._next_turn()
        target = self.players[self.current_player_idx]
        self.draw_card(target, 2)
        self.set_message(f"{target.name} draws 2 cards!", 2.5)
        self._next_turn()
        self.shake_camera(0.4, 0.3)

    def _handle_wild_draw_four(self, player: Player):
        self._next_turn()
        target = self.players[self.current_player_idx]
        self.draw_card(target, 4)
        self.set_message(f"{target.name} draws 4 cards!", 3.0)
        self._next_turn()
        self.shake_camera(0.6, 0.4)

    def _handle_win(self, player: Player):
        # Calculate score
        score = 0
        for p in self.players:
            if p != player:
                for card in p.hand:
                    score += card.get_score_value()
        player.score += score
        self.winner = player
        self.state = GameState.GAME_OVER
        self.set_message(f"🎉 {player.name} wins! Score: {score}", 6.0)
        self.particles.emit_win(0, 0.6, 0)
        self.sound.play('win')

    def _next_turn(self):
        self.current_player_idx = (
            (self.current_player_idx + self.direction.value) % len(self.players)
        )
        self.turn_count += 1
        # Reset UNO flag for current player
        current = self.players[self.current_player_idx]
        if len(current.hand) != 1:
            current.said_uno = False
        if current.is_ai:
            # ⚡ SLOWED DOWN AI THINK TIME (KEY CHANGE) ⚡
            # Was: random.uniform(0.8, 2.0)
            # Now: random.uniform(1.8, 3.5) - gives you time to see AI actions!
            self.ai_think_timer = random.uniform(1.8, 3.5)

    def _update_card_positions(self):
        """Update all card positions for smooth animation - ENHANCED VISIBILITY"""
        human = self.players[0]
        num_cards = len(human.hand)
        if num_cards == 0:
            return
        
        # Fan layout for human player's hand - MORE VISIBLE
        max_spread = 9.0  # Reduced spread for better focus
        spread = min(max_spread, num_cards * 1.0)
        start_x = -spread / 2
        
        for i, card in enumerate(human.hand):
            t = i / max(1, num_cards - 1) if num_cards > 1 else 0.5
            card.target_x = start_x + t * spread
            card.target_y = 1.4 + math.sin(t * math.pi) * 0.45  # Raised from 0.8
            card.target_z = 5.5 + abs(t - 0.5) * 1.0  # Closer from 8.0
            card.target_rot_x = -75  # More tilted for better visibility
            card.target_rot_y = (t - 0.5) * 25  # More rotation
            card.target_rot_z = 0
            card.face_up = True
            card.animation_speed = 7.0
            
            if card.hover:
                card.target_y += 0.7  # Higher lift
                card.target_z -= 0.7
                card.target_scale = 1.3  # Larger scale
            else:
                top = self.discard_pile[-1] if self.discard_pile else None
                if top and card.can_play_on(top, self.current_color):
                    card.target_scale = 1.22  # Slightly larger for playable cards
                elif card.selected:
                    card.target_y += 1.0
                    card.target_z -= 1.0
                    card.target_scale = 1.4
                else:
                    card.target_scale = 1.15  # Base scale increased
        
        # AI player card positions (around the table) - MORE VISIBLE
        for pi, player in enumerate(self.players):
            if not player.is_ai:
                continue
            angle = math.pi * 2 * pi / len(self.players) + math.pi / 2
            base_x = math.cos(angle) * 5.8  # Slightly closer
            base_z = math.sin(angle) * 5.8
            num_ai_cards = len(player.hand)
            for i, card in enumerate(player.hand):
                t = i / max(1, num_ai_cards - 1) if num_ai_cards > 1 else 0.5
                offset_angle = angle + math.pi / 2
                offset = (t - 0.5) * min(2.8, num_ai_cards * 0.28)
                card.target_x = base_x + math.cos(offset_angle) * offset
                card.target_y = 0.6 + i * 0.03  # Raised from 0.3
                card.target_z = base_z + math.sin(offset_angle) * offset
                card.target_rot_x = -88  # More visible angle
                card.target_rot_y = math.degrees(angle) + 180
                card.target_rot_z = 0
                card.target_scale = 0.85  # Slightly larger
                card.face_up = False
                card.animation_speed = 6.0

    def _do_ai_turn(self):
        """Execute AI player's turn - NOW SLOWER & MORE VISIBLE"""
        player = self.players[self.current_player_idx]
        if not player.is_ai:
            return
        top_card = self.discard_pile[-1] if self.discard_pile else None
        if not top_card:
            return
        card = AIBrain.choose_card(player, top_card, self.current_color,
                                 self.direction, self.players,
                                 self.current_player_idx)
        if card:
            chosen_color = ''
            if card.card_type in (CardType.WILD, CardType.WILD_DRAW_FOUR):
                chosen_color = AIBrain.choose_color(player)
                self.set_message(
                    f"{player.name} plays {card.get_display_text()} and chooses {chosen_color.upper()}!",
                    2.8
                )
            else:
                self.set_message(
                    f"{player.name} plays {card.color.upper()} {card.get_display_text()}",
                    2.3
                )
            self.play_card(player, card, chosen_color)
        else:
            # Draw a card
            drawn = self.draw_card(player, 1)
            if drawn:
                drawn_card = drawn[0]
                # Check if drawn card can be played
                if drawn_card.can_play_on(top_card, self.current_color):
                    chosen_color = ''
                    if drawn_card.card_type in (CardType.WILD, CardType.WILD_DRAW_FOUR):
                        chosen_color = AIBrain.choose_color(player)
                    self.set_message(f"{player.name} draws and plays immediately!", 2.3)
                    self.play_card(player, drawn_card, chosen_color)
                else:
                    self.set_message(f"{player.name} draws a card.", 1.8)
                    self._next_turn()
            else:
                self._next_turn()

    def handle_input(self, event):
        """Handle input events"""
        if event.type == QUIT:
            return False
        if event.type == KEYDOWN:
            if event.key == K_ESCAPE:
                if self.state == GameState.PLAYING:
                    self.state = GameState.MENU
                elif self.state == GameState.MENU:
                    return False
                elif self.state == GameState.GAME_OVER:
                    return False
            if self.state == GameState.MENU:
                self._handle_menu_input(event)
            elif self.state == GameState.PLAYING:
                self._handle_playing_input(event)
            elif self.state == GameState.CHOOSING_COLOR:
                self._handle_color_input(event)
            elif self.state == GameState.GAME_OVER:
                if event.key == K_RETURN:
                    self.new_game(len(self.players))
        elif event.type == MOUSEBUTTONDOWN:
            if self.state == GameState.PLAYING:
                self._handle_playing_click(event)
            elif self.state == GameState.CHOOSING_COLOR:
                self._handle_color_click(event)
            elif self.state == GameState.MENU:
                self._handle_menu_click(event)
        elif event.type == MOUSEMOTION:
            if self.state == GameState.PLAYING:
                self._handle_mouse_motion(event)
        return True

    def _handle_menu_input(self, event):
        if event.key == K_UP:
            self.menu_selection = (self.menu_selection - 1) % len(self.menu_options)
            self.sound.play('click')
        elif event.key == K_DOWN:
            self.menu_selection = (self.menu_selection + 1) % len(self.menu_options)
            self.sound.play('click')
        elif event.key == K_RETURN:
            self.sound.play('play')
            if self.menu_selection == 0:
                self.new_game(2)
            elif self.menu_selection == 1:
                self.new_game(3)
            elif self.menu_selection == 2:
                self.new_game(4)
            elif self.menu_selection == 3:
                pygame.quit()
                sys.exit()

    def _handle_menu_click(self, event):
        mx, my = event.pos
        for i in range(len(self.menu_options)):
            y = 320 + i * 75
            if y <= my <= y + 50 and SCREEN_WIDTH // 2 - 140 <= mx <= SCREEN_WIDTH // 2 + 240:
                self.menu_selection = i
                self.sound.play('play')
                if i == 0:
                    self.new_game(2)
                elif i == 1:
                    self.new_game(3)
                elif i == 2:
                    self.new_game(4)
                elif i == 3:
                    pygame.quit()
                    sys.exit()

    def _handle_playing_input(self, event):
        player = self.players[self.current_player_idx]
        if player.is_ai:
            return
        if event.key == K_u:
            # Call UNO
            if len(player.hand) == 1 or len(player.hand) == 2:
                player.said_uno = True
                self.set_message("UNO!", 2.5)
                self.particles.emit_uno_call(0, 2.8, 4)
                self.sound.play('uno')
                self.shake_camera(0.4, 0.3)
        elif event.key == K_d or event.key == K_SPACE:
            # Draw card
            self._human_draw()

    def _handle_playing_click(self, event):
        player = self.players[self.current_player_idx]
        if player.is_ai:
            return
        mx, my = event.pos
        if event.button == 3:  # Right click to draw
            self._human_draw()
            return
        if event.button == 1:  # Left click
            # Check if clicking on draw pile area
            ray_origin, ray_dir = self.renderer.screen_to_ray(mx, my)
            # Check draw pile (approximate position)
            draw_pile_card = Card(color='wild', card_type=CardType.WILD)
            draw_pile_card.x = -3.5
            draw_pile_card.y = 0.4
            draw_pile_card.z = 0.0
            draw_pile_card.scale = 1.2
            if self.renderer.ray_intersects_card(ray_origin, ray_dir, draw_pile_card):
                self._human_draw()
                return
            # Check player cards
            for i, card in enumerate(player.hand):
                if self.renderer.ray_intersects_card(ray_origin, ray_dir, card):
                    self._try_play_card(player, card)
                    return

    def _human_draw(self):
        player = self.players[self.current_player_idx]
        if player.is_ai:
            return
        top_card = self.discard_pile[-1] if self.discard_pile else None
        drawn = self.draw_card(player, 1)
        if drawn:
            drawn_card = drawn[0]
            if top_card and drawn_card.can_play_on(top_card, self.current_color):
                self.set_message("You drew a playable card! Click to play it.", 3.5)
                drawn_card.hover = True
            else:
                self.set_message("You drew a card. Turn passes.", 2.5)
                self._next_turn()

    def _try_play_card(self, player: Player, card: Card):
        top_card = self.discard_pile[-1] if self.discard_pile else None
        if not top_card:
            return
        if not card.can_play_on(top_card, self.current_color):
            self.set_message("Can't play that card!", 1.8)
            self.sound.play('error')
            self.shake_camera(0.2, 0.15)
            return
        if card.card_type in (CardType.WILD, CardType.WILD_DRAW_FOUR):
            self.pending_wild_card = card
            self.state = GameState.CHOOSING_COLOR
            self.sound.play('wild')
            return
        self.play_card(player, card)

    def _handle_color_input(self, event):
        color_map = {K_1: 'red', K_2: 'blue', K_3: 'green', K_4: 'yellow'}
        if event.key in color_map:
            color = color_map[event.key]
            self._choose_color(color)

    def _handle_color_click(self, event):
        if event.button != 1:
            return
        mx, my = event.pos
        button_size = 110
        total_width = 4 * button_size + 3 * 30
        start_x = (SCREEN_WIDTH - total_width) / 2
        y_center = SCREEN_HEIGHT / 2
        colors = ['red', 'blue', 'green', 'yellow']
        for i, color in enumerate(colors):
            x = start_x + i * (button_size + 30)
            y = y_center - button_size / 2
            if x <= mx <= x + button_size and y <= my <= y + button_size:
                self._choose_color(color)
                return

    def _choose_color(self, color: str):
        if self.pending_wild_card:
            player = self.players[self.current_player_idx]
            self.current_color = color
            self.play_card(player, self.pending_wild_card, color)
            self.pending_wild_card = None
            self.state = GameState.PLAYING
            self.set_message(f"Color changed to {color.upper()}!", 2.5)
            self.sound.play('play')

    def _handle_mouse_motion(self, event):
        player = self.players[self.current_player_idx]
        if player.is_ai:
            return
        mx, my = event.pos
        ray_origin, ray_dir = self.renderer.screen_to_ray(mx, my)
        old_hovered = self.hovered_card_idx
        self.hovered_card_idx = -1
        for i, card in enumerate(player.hand):
            card.hover = False
            if self.renderer.ray_intersects_card(ray_origin, ray_dir, card):
                card.hover = True
                self.hovered_card_idx = i
        if self.hovered_card_idx != old_hovered and self.hovered_card_idx >= 0:
            self.sound.play('hover')
        self._update_card_positions()

    def update(self, dt: float):
        """Update game logic"""
        self.dt = dt
        self.game_time += dt
        
        # Update message timer
        if self.message_timer > 0:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.message = ""
        
        # Update camera shake
        if self.shake_timer > 0:
            self.shake_timer -= dt
            self.renderer.target_camera_angle = (
                math.sin(self.game_time * 50) * self.shake_intensity *
                (self.shake_timer / 0.35)
            )
        else:
            self.renderer.target_camera_angle = 0
        
        # Update particles
        self.particles.update(dt)
        
        # Update card animations
        for player in self.players:
            for card in player.hand:
                card.update_animation(dt)
        
        # AI turn - NOW SLOWER (1.8-3.5 seconds think time)
        if (self.state == GameState.PLAYING and
            self.players[self.current_player_idx].is_ai):
            self.ai_think_timer -= dt
            if self.ai_think_timer <= 0:
                self._do_ai_turn()
                self.ai_think_timer = 0
        
        # Gentle camera bob
        self.renderer.camera_y = 10.5 + math.sin(self.game_time * 0.4) * 0.15
        
        # Auto-check for UNO penalty
        for player in self.players:
            if (len(player.hand) == 1 and not player.said_uno and
                player != self.players[self.current_player_idx]):
                # Small chance to apply penalty
                if not player.is_ai and random.random() < 0.015 * dt:
                    pass  # Could add penalty logic here

    def render(self):
        """Render the game"""
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # Setup 3D camera
        self.renderer.setup_camera(self.dt)
        
        # Draw 3D scene
        self._render_3d_scene()
        
        # Draw particles
        self.particles.draw(self.renderer)
        
        # Draw 2D HUD overlay
        if self.state == GameState.MENU:
            self._render_3d_scene()  # Background scene
            self.hud.draw_menu(self)
        elif self.state == GameState.PLAYING:
            self.hud.draw_hud(self)
        elif self.state == GameState.CHOOSING_COLOR:
            self.hud.draw_hud(self)
            self.renderer.draw_color_chooser(self.color_choice_idx)
        elif self.state == GameState.GAME_OVER:
            self.hud.draw_hud(self)
            self.hud.draw_game_over(self)
        
        # Continuous celebration particles during win
        if self.state == GameState.GAME_OVER and random.random() < 0.4:
            self.particles.emit_card_play(
                random.uniform(-5, 5), 0.6, random.uniform(-5, 5),
                random.choice([COLOR_RED, COLOR_BLUE, COLOR_GREEN, COLOR_YELLOW])
            )
        
        pygame.display.flip()

    def _render_3d_scene(self):
        """Render the 3D scene"""
        # Draw table
        self.renderer.draw_table()
        
        # Draw direction indicator
        self.renderer.draw_arrow_indicator(self.direction, self.game_time)
        
        # Draw draw pile
        self.renderer.draw_deck_pile(len(self.draw_pile))
        
        # Draw discard pile
        self.renderer.draw_discard_pile(self.discard_pile)
        
        # Draw player cards
        for player in self.players:
            for card in player.hand:
                is_current = (player == self.players[self.current_player_idx])
                self.renderer.draw_card_3d(
                    card,
                    face_up=not player.is_ai,
                    highlight=card.hover and is_current
                )
        
        # Draw current player indicator
        self._draw_player_indicators()
        
        # Draw center info
        self._draw_center_display()

    def _draw_player_indicators(self):
        """Draw glowing indicators at each player position"""
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        for i, player in enumerate(self.players):
            angle = math.pi * 2 * i / len(self.players) + math.pi / 2
            x = math.cos(angle) * 7.2
            z = math.sin(angle) * 7.2
            is_current = (i == self.current_player_idx)
            if is_current:
                pulse = 0.6 + 0.4 * math.sin(self.game_time * 4.5)
                glColor4f(0.15, 0.9, 0.15, 0.4 + 0.35 * pulse)
            else:
                glColor4f(0.25, 0.25, 0.45, 0.2)
            
            # Draw circular indicator
            segments = 24
            radius = 0.65
            glBegin(GL_TRIANGLE_FAN)
            glVertex3f(x, 0.018, z)
            for j in range(segments + 1):
                a = 2 * math.pi * j / segments
                glVertex3f(x + radius * math.cos(a), 0.018, z + radius * math.sin(a))
            glEnd()
            
            # Ring
            if is_current:
                glColor4f(0.2, 1.0, 0.2, 0.9)
            else:
                glColor4f(0.45, 0.45, 0.7, 0.4)
            glBegin(GL_LINE_LOOP)
            for j in range(segments):
                a = 2 * math.pi * j / segments
                glVertex3f(x + radius * math.cos(a), 0.019, z + radius * math.sin(a))
            glEnd()
        glPopAttrib()

    def _draw_center_display(self):
        """Draw decorative elements in the center of the table"""
        glPushAttrib(GL_ALL_ATTRIB_BITS)
        glDisable(GL_LIGHTING)
        
        # Pulsing center ring
        t = self.game_time
        pulse = 0.6 + 0.4 * math.sin(t * 2.2)
        
        # Current color indicator on table
        if self.current_color:
            color = UNO_COLOR_MAP.get(self.current_color, COLOR_WHITE)
            glColor4f(color[0], color[1], color[2], 0.2 + 0.12 * pulse)
            segments = 40
            radius = 2.3
            glBegin(GL_TRIANGLE_FAN)
            glVertex3f(0, 0.015, 0)
            for i in range(segments + 1):
                a = 2 * math.pi * i / segments
                glVertex3f(radius * math.cos(a), 0.015, radius * math.sin(a))
            glEnd()
        
        # Rotating decorative ring
        glColor4f(1, 1, 1, 0.15)
        segments = 52
        for ring in range(4):
            r = 2.6 + ring * 0.35
            glBegin(GL_LINE_LOOP)
            for i in range(segments):
                a = 2 * math.pi * i / segments + t * (0.35 + ring * 0.12)
                glVertex3f(r * math.cos(a), 0.016, r * math.sin(a))
            glEnd()
        
        glPopAttrib()

    def run(self):
        """Main game loop"""
        self.init()
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            dt = min(dt, 0.05)  # Cap delta time
            for event in pygame.event.get():
                if not self.handle_input(event):
                    running = False
            self.update(dt)
            self.render()
        pygame.quit()

# ============================================================================
# MAIN ENTRY POINT
# ============================================================================
def main():
    """Main entry point for UNO 3D"""
    print("=" * 70)
    print("  UNO 3D - Ultimate Edition (Enhanced Visibility + Slower AI)")
    print("  A 3D UNO card game built with Pygame and OpenGL")
    print("=" * 70)
    print()
    print("Controls:")
    print("  Mouse Click  - Select/Play cards")
    print("  Right Click  - Draw a card")
    print("  U            - Call UNO")
    print("  ESC          - Menu / Quit")
    print()
    print("AI Turn Speed: 1.8-3.5 seconds (slower for better visibility)")
    print()
    print("Starting game...")
    print()
    
    game = UnoGame()
    try:
        game.run()
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nThanks for playing UNO 3D!")

if __name__ == "__main__":
    main()