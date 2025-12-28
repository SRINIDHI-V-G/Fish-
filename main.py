import random
import math
import time
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Optional
import arcade

def draw_divider(x1, x2, y, color=(200, 220, 230, 90)):
    arcade.draw_line(x1, y, x2, y, color, 2)

def draw_shadow_text(text, x, y, color, size=20, anchor_x="left", anchor_y="baseline", shadow_offset=2):
    arcade.draw_text(text, x + shadow_offset, y - shadow_offset, (0, 0, 0, 150), size,
                     anchor_x=anchor_x, anchor_y=anchor_y, bold=True)
    arcade.draw_text(text, x, y, color, size, anchor_x=anchor_x, anchor_y=anchor_y, bold=True)

def pulse_alpha(speed=2.0, base=0.45, amp=0.45):
    return max(0.0, min(1.0, base + amp * (0.5 + 0.5 * math.sin(time.time() * speed * 2*math.pi))))

def _rect_edges_from_center(cx, cy, w, h):
    left   = cx - w / 2
    right  = cx + w / 2
    bottom = cy - h / 2
    top    = cy + h / 2
    return left, right, bottom, top

def _rect_outline_lrbt(left, right, bottom, top, color=(220, 235, 245, 90), width=2):
    arcade.draw_line(left,  bottom, right, bottom, color, width)
    arcade.draw_line(right, bottom, right, top,    color, width)
    arcade.draw_line(right, top,    left,  top,    color, width)
    arcade.draw_line(left,  top,    left,  bottom, color, width)

def draw_shadow_rect(cx, cy, w, h, color=(30, 50, 65, 220), shadow=(0, -6, 12, (0, 0, 0, 120))):
    sx, sy, blur, scol = shadow
    for i in range(blur):
        lw = w + i * 1.2
        lh = h + i * 1.2
        lx, rx, lb, lt = _rect_edges_from_center(cx + sx, cy + sy - i * 0.8, lw, lh)
        arcade.draw_lrbt_rectangle_filled(lx, rx, lb, lt, scol)

    l, r, b, t = _rect_edges_from_center(cx, cy, w, h)
    arcade.draw_lrbt_rectangle_filled(l, r, b, t, color)
    _rect_outline_lrbt(l, r, b, t, (220, 235, 245, 90), 2)

class Snow:
    def __init__(self, width, height, count=70):
        self.width = width
        self.height = height
        self.flakes = []
        for _ in range(count):
            self.flakes.append(self._spawn())

    def _spawn(self):
        return {
            "x": random.uniform(0, self.width),
            "y": random.uniform(0, self.height),
            "r": random.uniform(1.2, 2.6),
            "vy": random.uniform(18, 45),
            "vx": random.uniform(-10, 10),
            "phase": random.uniform(0, 2*math.pi)
        }

    def update(self, dt):
        for f in self.flakes:
            f["phase"] += dt * 1.2
            f["x"] += f["vx"] * dt + math.sin(f["phase"]) * 8 * dt
            f["y"] -= f["vy"] * dt
            if f["y"] < -10 or f["x"] < -20 or f["x"] > self.width + 20:
                nf = self._spawn()
                nf["y"] = self.height + random.uniform(0, 120)
                self.flakes[self.flakes.index(f)] = nf

    def draw(self):
        for f in self.flakes:
            arcade.draw_circle_filled(f["x"], f["y"], f["r"], (240, 248, 255, 180))

SCREEN_WIDTH = 1100
SCREEN_HEIGHT = 800
SCREEN_TITLE = "Fish!"

BOARD_RADIUS = 4  
HEX_SIZE = 45     
HEX_GAP = 2       
PENGUINS_PER_PLAYER = 4
PLACEMENT_FISH_VALUE = 1  
AI_THINK_TIME_SEC = 1.0

PLAYER_COLORS = [
    arcade.color.RED,  
    arcade.color.GREEN,     
    arcade.color.BLUE,       
    arcade.color.YELLOW      
]

DIRECTIONS = [(+1, 0), (+1, -1), (0, -1), (-1, 0), (-1, +1), (0, +1)]

def axial_neighbors(q, r):
    for dq, dr in DIRECTIONS:
        yield (q + dq, r + dr)

def axial_to_pixel(q, r, size=HEX_SIZE):
   
    x = size * math.sqrt(3) * (q + r/2) + SCREEN_WIDTH * 0.5
    y = size * 3/2 * r + SCREEN_HEIGHT * 0.5 - 30
    return x, y

@dataclass
class Tile:
    q: int
    r: int
    fish: int
    occupied_by: Optional[int] = None  
    removed: bool = False

    def pos(self) -> Tuple[int, int]:
        return (self.q, self.r)

@dataclass
class Penguin:
    player: int
    q: int
    r: int

@dataclass
class GameState:
    tiles: Dict[Tuple[int, int], Tile]
    penguins: List[Penguin]
    scores: List[int]
    current_player: int
    num_players: int

    def clone(self) -> "GameState":
        tiles_copy = {pos: Tile(t.q, t.r, t.fish, t.occupied_by, t.removed) for pos, t in self.tiles.items()}
        peng_copy = [Penguin(p.player, p.q, p.r) for p in self.penguins]
        scores_copy = self.scores[:]
        return GameState(tiles_copy, peng_copy, scores_copy, self.current_player, self.num_players)

    def player_penguins(self, player: int) -> List[Penguin]:
        return [p for p in self.penguins if p.player == player]

    def legal_moves_for_penguin(self, peng: Penguin) -> List[Tuple[int, int]]:
       
        moves = []
        for nq, nr in axial_neighbors(peng.q, peng.r):
            tile = self.tiles.get((nq, nr))
            if tile and not tile.removed and tile.occupied_by is None:
                moves.append((nq, nr))
        return moves

    def any_legal_move(self, player: int) -> bool:
        return any(self.legal_moves_for_penguin(p) for p in self.player_penguins(player))

    def is_terminal(self) -> bool:
        
        return all(not self.any_legal_move(p) for p in range(self.num_players))

    def apply_move(self, peng: Penguin, dest: Tuple[int, int]):
        """Apply a move: score equals dest tile's fish (entering tile), not the tile being left."""
      
        from_tile = self.tiles[(peng.q, peng.r)]

       
        from_tile.removed = True
        from_tile.occupied_by = None

        
        dest_tile = self.tiles[dest]
        peng.q, peng.r = dest
        dest_tile.occupied_by = self.current_player

        
        self.scores[self.current_player] += dest_tile.fish

    def next_player(self):
        self.current_player = (self.current_player + 1) % self.num_players

def evaluate_state(gs: GameState) -> List[float]:
    """
    Heuristic: current scores + (sum of adjacent fish around each player's penguins)*0.3
    Returns a vector (length = num players) for Max-n.
    """
    vec = [float(s) for s in gs.scores]
    for p_idx in range(gs.num_players):
        bonus = 0.0
        for peng in gs.player_penguins(p_idx):
            for nq, nr in axial_neighbors(peng.q, peng.r):
                t = gs.tiles.get((nq, nr))
                if t and not t.removed and t.occupied_by is None:
                    bonus += t.fish
        vec[p_idx] += 0.3 * bonus
    return vec

def greedy_ai(gs: GameState) -> Optional[Tuple[Penguin, Tuple[int,int]]]:
    moves = []
    for peng in gs.player_penguins(gs.current_player):
        for (nq, nr) in gs.legal_moves_for_penguin(peng):
            tile = gs.tiles[(nq, nr)]
            moves.append((peng, (nq, nr), tile.fish))
    if not moves:
        return None
    
    best_val = max(m[2] for m in moves)
    cands = [m for m in moves if m[2] == best_val]
    peng, dest, _ = random.choice(cands)
    return peng, dest

def maxn(gs: GameState, depth: int, max_depth: int) -> Tuple[List[float], Optional[Tuple[Penguin, Tuple[int,int]]]]:
    """
    Max-n search (generalization of minimax for >2 players).
    Returns (eval_vector, best_move).
    """
    if depth == max_depth or gs.is_terminal():
        return evaluate_state(gs), None

    player = gs.current_player
    best_value = None
    best_move = None
    any_move = False

  
    move_list = []
    for peng in gs.player_penguins(player):
        for dest in gs.legal_moves_for_penguin(peng):
            move_list.append((peng, dest))

    if not move_list:
     
        next_state = gs.clone()
        next_state.next_player()
        val, _ = maxn(next_state, depth + 1, max_depth)
        return val, None

    
    move_list.sort(key=lambda m: gs.tiles[m[1]].fish, reverse=True)

    for peng, dest in move_list:
        any_move = True
        next_state = gs.clone()
        
        ref = None
        for cp in next_state.penguins:
            if cp.player == peng.player and (cp.q, cp.r) == (peng.q, peng.r):
                ref = cp
                break
        next_state.apply_move(ref, dest)
        next_state.next_player()
        val, _ = maxn(next_state, depth + 1, max_depth)

        if best_value is None or val[player] > best_value[player]:
            best_value = val
            best_move = (peng, dest)

    return best_value if best_value is not None else evaluate_state(gs), best_move

def hard_ai(gs: GameState, search_depth: int = 4) -> Optional[Tuple[Penguin, Tuple[int,int]]]:
    _, move = maxn(gs, 0, search_depth)
    return move

class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.num_players = 2
        self.num_humans = 1
        self.mode = "Easy"
        self.music_sound = None
        self.music_player = None
        self.joke_interval = 2.0   # seconds between jokes
        self.joke_timer = 0.0

        try:
            self.music_sound = arcade.load_sound("sounds/background_music.mp3")
        except Exception as e:
            print("Menu background music load failed:", e)
        self.snow = Snow(SCREEN_WIDTH, SCREEN_HEIGHT, count=80)
        self.jokes = [
            "Why did the penguin bring a fish to class? Because he wanted to show his ‘school’ spirit! 🐧🎓🐟",
            "Pro tip: More fish ≠ always best move. Don’t get baited! 🎣",
            "Penguin fact: Waddling is just low-friction pathfinding.",
            "Warning: May cause severe waddling.",
            "Our lawyers insist we clarify: Penguins are not a valid form of currency.",
            "This game is 100% seal-proof.",
            "Getting this many penguins together was a real ice-breaker.",
            "No actual fish were harmed, just their feelings.",
            "Hint: The 'M' in 'Max-n' stands for 'Murderous penguin intellect'.",
            "Pro Tip: Stealing fish is not only legal, it's encouraged.",
            "The AI doesn't cheat. It just plans your downfall with a smile.",
            "Remember: Greedy AI is just hangry. Hard AI has a PhD in Fishonomics."
        ]
        self.joke_index = random.randrange(len(self.jokes))

    def on_show_view(self):
        if self.music_sound and not self.music_player:
            self.music_player = self.music_sound.play(volume=3.0, loop=True)

    def stop_music(self):
        if self.music_player:
            try:
                arcade.stop_sound(self.music_player)
            except Exception:
                pass
            self.music_player = None

    def on_update(self, delta_time: float):
        self.snow.update(delta_time)
        self.joke_timer += delta_time
        if self.joke_timer >= self.joke_interval:
            self.joke_index = (self.joke_index + 1) % len(self.jokes)
            self.joke_timer = 0.0


    def on_draw(self):
        self.clear()
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (10, 24, 34))
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, SCREEN_HEIGHT*0.45, SCREEN_HEIGHT*0.72, (16, 36, 48))
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT*0.45, (12, 28, 38))
        self.snow.draw()
        panel_w, panel_h = 680, 380
        panel_cx, panel_cy = SCREEN_WIDTH/2, SCREEN_HEIGHT*0.58
        draw_shadow_rect(panel_cx, panel_cy, panel_w, panel_h)
        draw_shadow_text("Fish!", panel_cx, panel_cy + panel_h/2 - 56,
                         arcade.color.WHITE, 36, anchor_x="center")
        y = panel_cy + 62
        draw_divider(panel_cx - panel_w/2 + 24, panel_cx + panel_w/2 - 24, y)
        y -= 42
        draw_shadow_text(f"Players: [←/→] {self.num_players}  (2–4)", panel_cx, y,
                         (220, 235, 245), 22, anchor_x="center")
        y -= 36
        draw_shadow_text(f"Humans:  [A/D] {self.num_humans}  (0–{self.num_players})", panel_cx, y,
                         (220, 235, 245), 22, anchor_x="center")
        y -= 36
        draw_shadow_text(f"AI Mode: [W/S] {self.mode}   (Easy=Greedy, Hard=Max-n)", panel_cx, y,
                         (220, 235, 245), 22, anchor_x="center")
        y -= 48
        draw_divider(panel_cx - panel_w/2 + 24, panel_cx + panel_w/2 - 24, y)
        y -= 60
        draw_shadow_text("• Placement: Click a 1-fish tile to drop your penguin", panel_cx, y,
                         (200, 220, 230), 18, anchor_x="center")
        y -= 24
        draw_shadow_text("• Movement: Click your penguin, then click an adjacent tile", panel_cx, y,
                         (200, 220, 230), 18, anchor_x="center")
        alpha = int(255 * pulse_alpha(speed=0.65, base=0.35, amp=0.55))
        arcade.draw_text("Press ENTER to start", panel_cx, SCREEN_HEIGHT*0.22,
                         (255, 255, 255, alpha), 24, anchor_x="center", bold=True)
        footer_w, footer_h = SCREEN_WIDTH - 120, 54
        draw_shadow_rect(SCREEN_WIDTH/2, 48, footer_w, footer_h, color=(20, 40, 52, 210))
        arcade.draw_text(self.jokes[self.joke_index],
                         60, 48 - 8, (225, 235, 245, 240), 14,
                         width=SCREEN_WIDTH - 160, align="left", anchor_y="center")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.LEFT:
            self.num_players = max(2, self.num_players - 1)
            self.num_humans = min(self.num_humans, self.num_players)
        elif key == arcade.key.RIGHT:
            self.num_players = min(4, self.num_players + 1)
        elif key == arcade.key.A:
            self.num_humans = max(0, self.num_humans - 1)
        elif key == arcade.key.D:
            self.num_humans = min(self.num_players, self.num_humans + 1)
        elif key in (arcade.key.W, arcade.key.S):
            self.mode = "Hard" if self.mode == "Easy" else "Easy"
        elif key in (arcade.key.ENTER, arcade.key.RETURN, arcade.key.NUM_ENTER):
            print("Starting game… players:", self.num_players, "humans:", self.num_humans, "mode:", self.mode)
            self.stop_music()
            game = GameView(self.num_players, self.num_humans, self.mode)
            self.window.show_view(game)

class GameView(arcade.View):
    def __init__(self, num_players: int, num_humans: int, mode: str):
        super().__init__()
        self.num_players = num_players
        self.num_humans = num_humans
        self.ai_mode = mode 
        self.font_small = 14
        self.last_ai_action_time = 0.0
        
        self.music_sound: Optional[arcade.Sound] = None
        self.music_player = None
        self.collect_sfx: Optional[arcade.Sound] = None
        self.game_over_sfx: Optional[arcade.Sound] = None 

        try:
            self.music_sound = arcade.load_sound("sounds/background_music.mp3")
        except Exception as e:
            print("Background music load failed:", e)

        try:
            self.collect_sfx = arcade.load_sound("sounds/collect.mp3")
        except Exception as e:
            print("Collect SFX load failed:", e)
        
        try:
            self.game_over_sfx = arcade.load_sound("sounds/game_over.mp3")   
        except Exception as e:
            print("Game over SFX load failed:", e)

       
        self.tiles: Dict[Tuple[int,int], Tile] = {}
        for q in range(-BOARD_RADIUS, BOARD_RADIUS + 1):
            for r in range(-BOARD_RADIUS, BOARD_RADIUS + 1):
                if abs(q + r) <= BOARD_RADIUS:
                   
                    fish = random.choices([1,2,3,4,5], weights=[45,25,15,10,5])[0]
                    self.tiles[(q, r)] = Tile(q, r, fish)

       
        self.penguins: List[Penguin] = []
        self.scores = [0 for _ in range(num_players)]

        self.state = GameState(self.tiles, self.penguins, self.scores, 0, num_players)

      
        self.is_human = [True]*num_players
     
        for i in range(num_players - num_humans):
            self.is_human[num_players - 1 - i] = False

        
        self.in_placement = True
        self.placements_done = [0]*num_players
        self.selected_penguin: Optional[Penguin] = None
        self.valid_moves_cache: List[Tuple[int,int]] = []

        self.peng_sprite_list = arcade.SpriteList()
        self.last_ai_action_time = 0.0

        self.penguin_textures = [
            arcade.load_texture("pictures/penguin1.png"),
            arcade.load_texture("pictures/penguin2.png"),
            arcade.load_texture("pictures/penguin3.png"),
            arcade.load_texture("pictures/penguin4.png"),
        ]
        self.fish_texture = arcade.load_texture("pictures/fish.png")

        self.fish_sprite_list = arcade.SpriteList()
       
        self.fish_sprite_indices: Dict[Tuple[int, int], List[int]] = {}

       
        fish_scale = 0.035  

        def fish_offsets(n: int, radius: float = HEX_SIZE * 0.22) -> List[Tuple[float, float]]:
            """
            Return n (dx, dy) offsets around tile center so icons don't overlap.
            1: centered
            2: left & right
            3-5: around a small circle
            """
            if n <= 0:
                return []
            if n == 1:
                return [(0, 0)]
            if n == 2:
                return [(-radius * 0.6, 0), (radius * 0.6, 0)]
            res = []
            for i in range(n):
                angle = 2 * math.pi * i / n - math.pi / 2 
                res.append((radius * math.cos(angle), radius * math.sin(angle)))
            return res

        for t in self.tiles.values():
            if t.removed:
                continue
            cx, cy = axial_to_pixel(t.q, t.r)
            indices: List[int] = []
            for (dx, dy) in fish_offsets(t.fish):
                fs = arcade.Sprite()
                fs.texture = self.fish_texture
                fs.scale = fish_scale
                fs.center_x, fs.center_y = cx + dx, cy + dy
                self.fish_sprite_list.append(fs)
                indices.append(len(self.fish_sprite_list) - 1)
            self.fish_sprite_indices[(t.q, t.r)] = indices



   
    def on_draw(self):
        self.clear((12, 28, 38))
       
        for t in self.tiles.values():
            if t.removed: 
                continue
            x, y = axial_to_pixel(t.q, t.r)
            color = (50, 90, 110)
            arcade.draw_polygon_outline(self.hex_points(x, y), arcade.color.WHITE_SMOKE, 1.5)
            arcade.draw_polygon_filled(self.hex_points(x, y), color)
        self.fish_sprite_list.draw()

       
        for (q, r) in self.valid_moves_cache:
            x, y = axial_to_pixel(q, r)
            arcade.draw_polygon_outline(self.hex_points(x, y), arcade.color.YELLOW_ORANGE, 3)

    
        self.peng_sprite_list.draw()

      
        header = "Placement Phase" if self.in_placement else "Movement Phase"
        arcade.draw_text(f"{header} — Player {self.state.current_player+1}'s turn",
                         20, SCREEN_HEIGHT-40, PLAYER_COLORS[self.state.current_player], 18)

      
        score_x = 20
        score_y = SCREEN_HEIGHT-70
        for i in range(self.num_players):
            role = "Human" if self.is_human[i] else (self.ai_mode + " AI")
            arcade.draw_text(f"P{i+1} [{role}]  Score: {self.scores[i]}",
                             score_x, score_y, PLAYER_COLORS[i], 15)
            score_y -= 20

       
        if self.in_placement:
            arcade.draw_text(f"Place penguin #{self.placements_done[self.state.current_player]+1} "
                             f"on a 1-fish tile (P{self.state.current_player+1})",
                             20, 20, arcade.color.LIGHT_GRAY, 14)
        else:
            arcade.draw_text("Click your penguin, then click adjacent tile. (Esc to deselect)",
                             20, 20, arcade.color.LIGHT_GRAY, 14)

    def hex_points(self, x, y, size=HEX_SIZE-HEX_GAP):
  
        pts = []
        for i in range(6):
            angle = math.radians(60 * i - 30)
            px = x + size * math.cos(angle)
            py = y + size * math.sin(angle)
            pts.append((px, py))
        return pts


    def on_mouse_press(self, x, y, button, modifiers):
        if not self.is_human[self.state.current_player]:
            return 

        q, r = self.pixel_to_axial(x, y)
        clicked_pos = self.pick_tile(q, r)
        if not clicked_pos:
            return

        if self.in_placement:
            self.try_place_penguin(clicked_pos)
        else:
          
            if self.selected_penguin is None:
               
                peng = self.penguin_at(clicked_pos)
                if peng and peng.player == self.state.current_player:
                    self.selected_penguin = peng
                    self.valid_moves_cache = self.state.legal_moves_for_penguin(peng)
            else:
             
                if clicked_pos in self.valid_moves_cache:
                    self.perform_move(self.selected_penguin, clicked_pos)
                    self.selected_penguin = None
                    self.valid_moves_cache = []
                    self.advance_turn()
                else:
                   
                    peng2 = self.penguin_at(clicked_pos)
                    if peng2 and peng2.player == self.state.current_player:
                        self.selected_penguin = peng2
                        self.valid_moves_cache = self.state.legal_moves_for_penguin(peng2)

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self.selected_penguin = None
            self.valid_moves_cache = []

 
    def on_update(self, delta_time: float):
       
        self.sync_penguin_sprites()

        if self.check_game_over():
            if self.game_over_sfx:
                try:
                    self.game_over_sfx.play(volume=0.8)
                except Exception:
                    pass
            self.stop_music()
            self.window.show_view(ResultsView(self.scores))
            return

        if (not self.in_placement) and self.is_human[self.state.current_player]:
            if not self.state.any_legal_move(self.state.current_player):
                self.state.next_player()
              
                return

       
        if not self.is_human[self.state.current_player]:
            now = time.time()
            if now - self.last_ai_action_time < AI_THINK_TIME_SEC:
                return
            if self.in_placement:
                self.ai_place_penguin()
            else:
                self.ai_move_penguin()
            self.last_ai_action_time = now


    def try_place_penguin(self, pos: Tuple[int,int]):
        tile = self.tiles[pos]
        if tile.removed or tile.occupied_by is not None:
            return
        if tile.fish != PLACEMENT_FISH_VALUE:
            return
       
        player = self.state.current_player
        tile.occupied_by = player
        peng = Penguin(player, tile.q, tile.r)
        self.state.penguins.append(peng)
        self.add_penguin_sprite(peng)

        self.scores[player] += tile.fish
        if self.collect_sfx:
            try:
                self.collect_sfx.play(volume=0.6)
            except Exception:
                pass

        self.placements_done[player] += 1
       
        if all(cnt >= PENGUINS_PER_PLAYER for cnt in self.placements_done):
            self.in_placement = False
        self.state.next_player()

    def ai_place_penguin(self):
        player = self.state.current_player
     
        options = [t for t in self.tiles.values()
                   if (not t.removed) and t.occupied_by is None and t.fish == PLACEMENT_FISH_VALUE]
        if not options:
         
            self.state.next_player()
            return
        choice = random.choice(options)
        choice.occupied_by = player
        peng = Penguin(player, choice.q, choice.r)
        self.state.penguins.append(peng)
        self.add_penguin_sprite(peng)

        self.scores[player] += choice.fish

        self.placements_done[player] += 1
        if all(cnt >= PENGUINS_PER_PLAYER for cnt in self.placements_done):
            self.in_placement = False
        self.state.next_player()

    def perform_move(self, peng: Penguin, dest: Tuple[int, int]):
        from_pos = (peng.q, peng.r) 

        dest_fish_value = self.tiles[dest].fish

        self.state.apply_move(peng, dest)

      
        idx_list = self.fish_sprite_indices.get(from_pos, [])
        for idx in idx_list:
            self.fish_sprite_list[idx].alpha = 0
        if dest_fish_value > 0 and self.collect_sfx:
            try:
              
                speed = 1.0 + 0.08 * max(0, dest_fish_value - 1)
                self.collect_sfx.play(volume=0.65, speed=speed)
            except Exception:
                pass



    def advance_turn(self):
        self.state.next_player()
      
        self.selected_penguin = None
        self.valid_moves_cache = []

    def ai_move_penguin(self):
       
        if not self.state.any_legal_move(self.state.current_player):
            self.state.next_player()
            return

        if self.ai_mode == "Easy":
            choice = greedy_ai(self.state)
        else:
          
            choice = hard_ai(self.state, search_depth=4)

        if choice is None:
            self.state.next_player()
            return
        peng, dest = choice
        self.perform_move(peng, dest)
        self.advance_turn()

    def check_game_over(self) -> bool:
      
        if self.in_placement:
            return False
        return self.state.is_terminal()

  
    def add_penguin_sprite(self, peng: Penguin):
      
        texture = self.penguin_textures[peng.player % len(self.penguin_textures)]
        peng_scale = 0.03 
        peng_sprite = arcade.Sprite()     
        peng_sprite.texture = texture     
        peng_sprite.scale = peng_scale
        x, y = axial_to_pixel(peng.q, peng.r)
        peng_sprite.center_x, peng_sprite.center_y = x, y
        self.peng_sprite_list.append(peng_sprite)


    def sync_penguin_sprites(self):
     
        while len(self.peng_sprite_list) < len(self.state.penguins):
            self.add_penguin_sprite(self.state.penguins[len(self.peng_sprite_list)])

       
        for i, peng in enumerate(self.state.penguins):
            x, y = axial_to_pixel(peng.q, peng.r)
            self.peng_sprite_list[i].center_x = x
            self.peng_sprite_list[i].center_y = y

    def pixel_to_axial(self, x, y) -> Tuple[int,int]:
      
        x -= SCREEN_WIDTH * 0.5
        y -= (SCREEN_HEIGHT * 0.5 - 30)
        qf = (math.sqrt(3)/3 * x - 1/3 * y) / HEX_SIZE
        rf = (2/3 * y) / HEX_SIZE
        return self.hex_round(qf, rf)

    def hex_round(self, qf, rf) -> Tuple[int,int]:
        
        xf = qf
        zf = -qf - rf
        yf = rf

        rx = round(xf)
        ry = round(yf)
        rz = round(zf)

        x_diff = abs(rx - xf)
        y_diff = abs(ry - yf)
        z_diff = abs(rz - zf)

        if x_diff > y_diff and x_diff > z_diff:
            rx = -ry - rz
        elif y_diff > z_diff:
            ry = -rx - rz
        else:
            rz = -rx - ry
        return int(rx), int(ry)

    def pick_tile(self, q, r) -> Optional[Tuple[int,int]]:
        t = self.tiles.get((q, r))
        if t and not t.removed:
            return (q, r)
        return None

    def penguin_at(self, pos: Tuple[int,int]) -> Optional[Penguin]:
        q, r = pos
        for p in self.state.penguins:
            if (p.q, p.r) == (q, r):
                return p
        return None
    
    def on_show_view(self):
        
        if self.music_sound and not self.music_player:
           
            self.music_player = self.music_sound.play(volume=3, loop=True)

    def stop_music(self):
        if self.music_player:
            try:
                arcade.stop_sound(self.music_player)
            except Exception:
                pass
            self.music_player = None

class ResultsView(arcade.View):
    def __init__(self, scores: List[int]):
        super().__init__()
        self.scores = scores
        self.snow = Snow(SCREEN_WIDTH, SCREEN_HEIGHT, count=90)

    def on_update(self, delta_time: float):
        self.snow.update(delta_time)

    def on_draw(self):
        self.clear()
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT, (10, 24, 34))
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, SCREEN_HEIGHT*0.45, SCREEN_HEIGHT*0.72, (16, 36, 48))
        arcade.draw_lrbt_rectangle_filled(0, SCREEN_WIDTH, 0, SCREEN_HEIGHT*0.45, (12, 28, 38))
        self.snow.draw()
        card_w, card_h = 600, 360
        card_cx, card_cy = SCREEN_WIDTH/2, SCREEN_HEIGHT*0.56
        draw_shadow_rect(card_cx, card_cy, card_w, card_h)
        draw_shadow_text("Game Over!", card_cx, card_cy + card_h/2 - 60,
                         arcade.color.WHITE, 42, anchor_x="center")
        y = card_cy + 80
        max_score = max(self.scores)
        winners = [i for i, s in enumerate(self.scores) if s == max_score]
        if len(winners) == 1:
            msg = f"Winner: Player {winners[0]+1}  —  {max_score} fish"
        else:
            msg = f"Tie: Players {', '.join(str(w+1) for w in winners)}  —  {max_score} fish each"
        draw_shadow_text(msg, card_cx, y, arcade.color.GOLD, 24, anchor_x="center")
        y -= 36
        draw_divider(card_cx - card_w/2 + 24, card_cx + card_w/2 - 24, y)
        y -= 30
        for i, s in enumerate(self.scores):
            draw_shadow_text(f"P{i+1}: {s}", card_cx, y, PLAYER_COLORS[i], 20, anchor_x="center")
            y -= 28
        alpha = int(255 * pulse_alpha(speed=0.7, base=0.3, amp=0.6))
        arcade.draw_text("Press ENTER for a new game", card_cx, SCREEN_HEIGHT*0.2,
                         (255, 255, 255, alpha), 20, anchor_x="center", bold=True)
        draw_shadow_text("Pro tip: high-fish moves are great… unless they strand you on thin ice.",
                         card_cx, SCREEN_HEIGHT*0.14, (215, 230, 240), 14, anchor_x="center")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ENTER:
            self.window.show_view(MenuView())

def main():
    window = arcade.Window(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE, update_rate=1/60)
    window.show_view(MenuView())
    arcade.run()

if __name__ == "__main__":
    main()