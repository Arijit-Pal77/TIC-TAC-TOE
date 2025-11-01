import tkinter as tk
from tkinter import ttk, messagebox
import sys
import random
import math
import pygame  # We will still use this for sound!
from PIL import Image, ImageTk  # Used for high-quality image resizing
from datetime import datetime  # --- For timestamping history ---

# --- Asset File Names ---
CROSS_IMG_FILE = "Cross.png"
CIRCLE_IMG_FILE = "Circle4.png"
DRAW_SOUND_FILE = "Draw2.wav"
HISTORY_FILE = "tictactoe_history.txt"

# --- Constants for Welcome Screen ---
WELCOME_WIDTH, WELCOME_HEIGHT = 800, 600
WELCOME_BLACK = "#000000"
WELCOME_PURPLE = "#8A2BE2"  # (138, 43, 226)
WELCOME_WHITE = "#FFFFFF"
WELCOME_GREY = "#787878"  # (120, 120, 120)
WELCOME_STAR_COUNT = 200  # Increased star count for 3D
WELCOME_STAR_SPEED = 4  # This is now z-speed

# --- Game Logic Functions (Minimax, etc.) ---
# (These functions are pure logic and don't need to change)

def check_winner(b):
    """Checks for a win, draw, or ongoing game."""
    win_conditions = [
        [0, 1, 2], [3, 4, 5], [6, 7, 8],  # Rows
        [0, 3, 6], [1, 4, 7], [2, 5, 8],  # Columns
        [0, 4, 8], [2, 4, 6]  # Diagonals
    ]
    for cond in win_conditions:
        if b[cond[0]] == b[cond[1]] == b[cond[2]] != ' ':
            return b[cond[0]]
    if ' ' not in b:
        return 'Draw'
    return None

def minimax(b, depth, is_maximizing):
    """Minimax algorithm for AI moves."""
    winner = check_winner(b)
    if winner == 'O':
        return 1, None
    elif winner == 'X':
        return -1, None
    elif winner == 'Draw':
        return 0, None
    
    if depth is not None and depth == 0:
        return 0, None

    new_depth = (depth - 1) if depth is not None else None

    if is_maximizing:  # AI 'O' turn
        best_score = -math.inf
        best_move = None
        for i in range(9):
            if b[i] == ' ':
                b[i] = 'O'
                score, _ = minimax(b, new_depth, False)
                b[i] = ' '
                if score > best_score:
                    best_score = score
                    best_move = i
        return best_score, best_move
    else:  # Player 'X' turn
        best_score = math.inf
        best_move = None
        for i in range(9):
            if b[i] == ' ':
                b[i] = 'X'
                score, _ = minimax(b, new_depth, True)
                b[i] = ' '
                if score < best_score:
                    best_score = score
                    best_move = i
        return best_score, best_move


# --- Base Screen Class for animations ---

class AnimatedScreen(tk.Frame):
    """A base class for our screens that handles starfields and animations."""
    def __init__(self, parent, app_controller):
        super().__init__(parent)
        self.app = app_controller
        
        # Default geometry, can be overridden by child
        self.width = 600
        self.height = 600
        
        self.canvas = tk.Canvas(self, bg="#00000A", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.GRID_COLOR = (120, 150, 255)
        self.LINE_WIDTH = 8

        self.stars = []
        self.STAR_COUNT = 200
        
        self.angle = 0
        self.pulse = 0
        self.pulse_direction = 1
        
        self.bind("<Configure>", self.on_resize)
        self._animation_job = None

        self.calculate_geometry(self.width, self.height)
        
    def start_animation(self):
        self.generate_stars()
        self.animate()

    def stop_animation(self):
        if self._animation_job:
            self.after_cancel(self._animation_job)
            self._animation_job = None

    def calculate_geometry(self, w, h):
        """Calculates and sets the geometry based on width and height."""
        self.width = w
        self.height = h
        
        self.cell_width = self.width // 3
        self.cell_height = self.height // 3
        
        self.x_offset = 0
        self.y_offset = 0
        
        min_dim = min(self.width, self.height)
        self.LINE_WIDTH = max(2, min_dim // 75)

    def on_resize(self, event):
        self.calculate_geometry(event.width, event.height)

        self.generate_stars()
        
        self.on_resize_hook() 
        
        self.draw_scene()

    def on_resize_hook(self):
        """A hook for subclasses to run logic during resize, before draw_scene."""
        pass

    def generate_stars(self):
        """Default star generator (can be overridden)"""
        self.stars = []
        for _ in range(self.STAR_COUNT):
            safe_width = max(1, self.width)
            safe_height = max(1, self.height)
            self.stars.append({
                'x': random.randint(-safe_width, safe_width),
                'y': random.randint(-safe_height, safe_height),
                'z': random.randint(1, safe_width)
            })

    def draw_starfield(self):
        """Default starfield drawer (can be overridden)"""
        self.canvas.delete("star") 
        w, h = self.width, self.height
        if w < 1 or h < 1: 
            return
            
        for star in self.stars:
            star['z'] -= 4
            if star['z'] <= 0:
                star['z'] = w
                star['x'] = random.randint(-w, w)
                star['y'] = random.randint(-h, h)
            
            if star['z'] > 0: 
                sx = int(w / 2 + star['x'] / star['z'] * w / 2)
                sy = int(h / 2 + star['y'] / star['z'] * h / 2)
                size = max(1, int(5 - star['z'] * 0.01))
                brightness = max(100, 255 - star['z'] // 2)
                
                if 0 <= sx < w and 0 <= sy < h:
                    color = f"#{brightness:02x}{brightness:02x}{brightness:02x}"
                    self.canvas.create_oval(sx, sy, sx + size, sy + size, fill=color, outline="", tags="star")

    def draw_grid_glowing(self, light_x, light_y):
        self.canvas.delete("grid") 
        w, h = self.width, self.height
        
        cw = self.cell_width
        ch = self.cell_height
        
        grid_width = w
        grid_height = h

        for i in range(1, 3):
            x = (i * cw)
            distance = abs(light_x - x)
            brightness = max(0, 255 - distance * 0.8)
            r, g, b = (min(255, self.GRID_COLOR[0] + brightness // 5), 
                       min(255, self.GRID_COLOR[1] + brightness // 3), 
                       min(255, self.GRID_COLOR[2] + brightness))
            color = f"#{int(r):02x}{int(g):02x}{int(b):02x}"
            self.canvas.create_line(x, 0, x, h, fill=color, width=self.LINE_WIDTH, tags="grid")

        for i in range(1, 3):
            y = (i * ch)
            distance = abs(light_y - y)
            brightness = max(0, 255 - distance * 0.8)
            r, g, b = (min(255, self.GRID_COLOR[0] + brightness // 5), 
                       min(255, self.GRID_COLOR[1] + brightness // 3), 
                       min(255, self.GRID_COLOR[2] + brightness))
            color = f"#{int(r):02x}{int(g):02x}{int(b):02x}"
            self.canvas.create_line(0, y, w, y, fill=color, width=self.LINE_WIDTH, tags="grid")

    def draw_text(self, x, y, text, font, fill, tags=None):
        self.canvas.create_text(x, y, text=text, font=font, fill=fill, tags=tags)
        
    def animate(self):
        """Main animation loop for this screen."""
        self.draw_scene()
        self._animation_job = self.after(16, self.animate) 

    def draw_scene(self):
        """Placeholder, to be overridden by subclasses."""
        self.canvas.delete("all")
        self.draw_starfield()


# --- SCREEN 1: "Galaxy Quest" Welcome Screen ---
# (This is the refactored GalaxyQuestApp class)

class WelcomeScreen(AnimatedScreen):
    def __init__(self, parent, app_controller):
        # Set welcome screen dimensions *before* calling super().__init__
        self.width = WELCOME_WIDTH
        self.height = WELCOME_HEIGHT
        
        super().__init__(parent, app_controller)
        
        self.canvas.configure(bg=WELCOME_BLACK) # Override default bg

        # --- Animation State ---
        self.pulse = 0
        self.direction = 1
        self.stars = []  # List to store star info: {'x', 'y', 'z'}
        
        # This will be set by the pulse logic
        self.pulsing_color = WELCOME_WHITE 
        
        self.bind_events()

    def bind_events(self):
        """Binds keys for this specific screen."""
        self.app.root.bind("<Return>", self.start_game)
        self.app.root.bind("<Escape>", self.quit_game)
        self.app.root.bind("<m>", self.app.minimize_game) 
        self.app.root.bind("<M>", self.app.minimize_game)
        
    def unbind_events(self):
        """Unbinds keys when leaving this screen."""
        self.app.root.unbind("<Return>")
        self.app.root.unbind("<Escape>")
        self.app.root.unbind("<m>")
        self.app.root.unbind("<M>")

    def generate_stars(self):
        """Generates the initial stars for the 3D starfield (overrides parent)."""
        self.stars = []
        safe_width = max(1, self.width)
        safe_height = max(1, self.height)
        for _ in range(WELCOME_STAR_COUNT):
            self.stars.append({
                'x': random.randint(-safe_width, safe_width),
                'y': random.randint(-safe_height, safe_height),
                'z': random.randint(1, safe_width)
            })

    def draw_starfield(self):
        """Draws a 3D projecting starfield (overrides parent)."""
        self.canvas.delete("star") # Clear only old stars
        w, h = self.width, self.height
        if w < 1 or h < 1: 
            return
            
        for star in self.stars:
            # Move star towards screen
            star['z'] -= WELCOME_STAR_SPEED 
            
            # If star is behind or at the screen, reset it
            if star['z'] <= 0:
                star['z'] = w
                star['x'] = random.randint(-w, w)
                star['y'] = random.randint(-h, h)
            
            # Basic 3D projection
            if star['z'] > 0: # Avoid division by zero
                sx = int(w / 2 + star['x'] / star['z'] * w / 2)
                sy = int(h / 2 + star['y'] / star['z'] * h / 2)
                
                # Size and brightness based on distance
                size_ratio = 5.0 / 800.0 # 5px size at 800px width
                size = max(1, int(size_ratio * w * (1 - star['z'] / w)))
                
                brightness = max(100, 255 - int(star['z'] * (255.0 / w)))
                
                # Draw if on screen
                if 0 <= sx < w and 0 <= sy < h:
                    color = f"#{brightness:02x}{brightness:02x}{brightness:02x}"
                    self.canvas.create_oval(sx, sy, sx + size, sy + size, fill=color, outline="", tags="star")

    def _update_pulse_logic(self):
        """Updates the color for the pulsating text."""
        self.pulse += self.direction * 3
        if self.pulse > 100 or self.pulse < 0:
            self.direction *= -1

        red_val = 255
        green_blue_val = max(0, min(255, 255 - self.pulse))
        self.pulsing_color = f"#{red_val:02x}{green_blue_val:02x}{green_blue_val:02x}"

    def draw_scene(self):
        """Main draw loop for the Welcome Screen."""
        self.canvas.delete("all")
        w, h = self.width, self.height
        
        self.draw_starfield()
        self._update_pulse_logic()

        # 1. Title
        self.canvas.create_text(
            w // 2, h // 2 - 80,
            text="TIC TAC TOE",
            fill=WELCOME_PURPLE,
            font=("Algerian", 50, "bold"),
            tags="text"
        )

        # 2. Pulsating Text
        self.canvas.create_text(
            w // 2, h // 2 + 80,
            text="Press ENTER to Start",
            fill=self.pulsing_color, # Use the calculated color
            font=("Times new roman", 20),
            tags="text"
        )
        
        # 3. Help Text
        self.canvas.create_text(
            w // 2, h // 2 + 120,
            text="F11: Toggle Fullscreen | M: Minimize",
            fill=WELCOME_GREY,
            font=("Times new roman", 14),
            tags="text"
        )

        # 4. Footer
        self.canvas.create_text(
            w // 2, h - 40,
            text="© ARIJIT GAMING WORLD",
            fill=WELCOME_GREY,
            font=("Comic Sans MS", 16),
            tags="text"
        )

    # --- Event Handlers ---
    
    def start_game(self, event=None):
        """Called when <Return> is pressed."""
        print("Switching to game...")
        self.unbind_events()
        self.stop_animation()
        self.app.switch_screen(DifficultyScreen)

    def quit_game(self, event=None):
        """Called when the window is closed or <Escape> is pressed."""
        print("Exiting application...")
        self.unbind_events()
        self.stop_animation()
        self.app.on_close()


# --- SCREEN 2: "Galactic Grid" Difficulty Select ---

class DifficultyScreen(AnimatedScreen):
    def __init__(self, parent, app_controller):
        super().__init__(parent, app_controller)
        
        self.easy_btn_rect = None
        self.medium_btn_rect = None
        self.hard_btn_rect = None
        self.history_btn_rect = None 
        self.hovered_button = None 
        
        self.bind_events()
        
    def bind_events(self):
        self.app.root.bind("e", lambda e: self.select_difficulty("Easy"))
        self.app.root.bind("m", lambda e: self.select_difficulty("Medium"))
        self.app.root.bind("h", lambda e: self.select_difficulty("Hard"))
        self.app.root.bind("E", lambda e: self.select_difficulty("Easy"))
        self.app.root.bind("M", lambda e: self.select_difficulty("Medium"))
        self.app.root.bind("H", lambda e: self.select_difficulty("Hard"))
        
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<Motion>", self.on_mouse_move)

    def unbind_events(self):
        self.app.root.unbind("e")
        self.app.root.unbind("m")
        self.app.root.unbind("h")
        self.app.root.unbind("E")
        self.app.root.unbind("M")
        self.app.root.unbind("H")
        
        self.canvas.unbind("<Button-1>")
        self.canvas.unbind("<Motion>")

    def select_difficulty(self, difficulty):
        self.unbind_events() 
        self.stop_animation()
        self.app.switch_screen(GameScreen, difficulty)

    def on_canvas_click(self, event):
        """Handle mouse clicks on the canvas."""
        if self.easy_btn_rect and (self.easy_btn_rect[0] < event.x < self.easy_btn_rect[2] and self.easy_btn_rect[1] < event.y < self.easy_btn_rect[3]):
            self.select_difficulty("Easy")
        elif self.medium_btn_rect and (self.medium_btn_rect[0] < event.x < self.medium_btn_rect[2] and self.medium_btn_rect[1] < event.y < self.medium_btn_rect[3]):
            self.select_difficulty("Medium")
        elif self.hard_btn_rect and (self.hard_btn_rect[0] < event.x < self.hard_btn_rect[2] and self.hard_btn_rect[1] < event.y < self.hard_btn_rect[3]):
            self.select_difficulty("Hard")
        elif self.history_btn_rect and (self.history_btn_rect[0] < event.x < self.history_btn_rect[2] and self.history_btn_rect[1] < event.y < self.history_btn_rect[3]):
            self.show_history_window()
            
    def on_mouse_move(self, event):
        """Check if the mouse is hovering over any buttons."""
        new_hover = None
        if self.easy_btn_rect and (self.easy_btn_rect[0] < event.x < self.easy_btn_rect[2] and self.easy_btn_rect[1] < event.y < self.easy_btn_rect[3]):
            new_hover = "Easy"
        elif self.medium_btn_rect and (self.medium_btn_rect[0] < event.x < self.medium_btn_rect[2] and self.medium_btn_rect[1] < event.y < self.medium_btn_rect[3]):
            new_hover = "Medium"
        elif self.hard_btn_rect and (self.hard_btn_rect[0] < event.x < self.hard_btn_rect[2] and self.hard_btn_rect[1] < event.y < self.hard_btn_rect[3]):
            new_hover = "Hard"
        elif self.history_btn_rect and (self.history_btn_rect[0] < event.x < self.history_btn_rect[2] and self.history_btn_rect[1] < event.y < self.history_btn_rect[3]):
            new_hover = "History"
            
        if new_hover != self.hovered_button:
            self.hovered_button = new_hover

    def show_history_window(self):
        history_window = tk.Toplevel(self.app.root)
        history_window.title("Full Game History")
        history_window.geometry("400x500") 
        history_window.configure(bg="#222222")
        history_window.transient(self.app.root) 
        history_window.grab_set() 

        frame = tk.Frame(history_window, bg="#222222")
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        scrollbar = tk.Scrollbar(frame, orient="vertical")
        listbox = tk.Listbox(frame, yscrollcommand=scrollbar.set, 
                             bg="#111111", fg="#DDDDDD", 
                             font=("Times new roman ", 12),
                             selectbackground="#007ACC",
                             activestyle="none",
                             borderwidth=0,
                             highlightthickness=0)
        
        scrollbar.config(command=listbox.yview)
        scrollbar.pack(side="right", fill="y")
        listbox.pack(side="left", fill="both", expand=True)

        try:
            with open(HISTORY_FILE, "r") as f:
                history = f.readlines()
                
            if not history:
                listbox.insert("end", "  No games played yet.")
                listbox.itemconfig(0, {'fg': '#888888'})
            else:
                for line in reversed(history): 
                    line = line.strip()
                    if not line: continue
                    
                    listbox.insert("end", f"  {line}")
                    
                    if "Draw" in line:
                        listbox.itemconfig("end", {'fg': '#FFFF88'})
                    elif "X won" in line:
                        listbox.itemconfig("end", {'fg': '#88FF88'})
                    elif "O won" in line:
                        listbox.itemconfig("end", {'fg': '#FF8888'})
                    elif "Incomplete" in line:
                         listbox.itemconfig("end", {'fg': '#AAAAAA'})
                         
        except FileNotFoundError:
            listbox.insert("end", "  History file not found.")
            listbox.itemconfig(0, {'fg': '#888888'})

    def draw_scene(self):
        self.canvas.delete("all") 
        w, h = self.width, self.height
        
        self.draw_starfield()
        
        self.draw_text(w // 2, h // 2 - 160, "MENU", ("Berlin Sans FB", 40, "bold"), "#C8C8FF", "text")
        
        self.pulse += self.pulse_direction * 3
        if self.pulse > 100 or self.pulse < 0:
            self.pulse_direction *= -1
        
        red_val = 255
        green_blue_val = max(0, min(255, 255 - self.pulse))
        text_color = f"#FF{green_blue_val:02x}{green_blue_val:02x}"
        
        base_fill = "#333333"
        hover_fill = "#555555"
        outline_color = "#888888"
        
        easy_fill = hover_fill if self.hovered_button == "Easy" else base_fill
        medium_fill = hover_fill if self.hovered_button == "Medium" else base_fill
        hard_fill = hover_fill if self.hovered_button == "Hard" else base_fill
        history_fill = hover_fill if self.hovered_button == "History" else base_fill 
        
        btn_w, btn_h = 220, 40
        center_x = w // 2
        
        easy_y = h // 2 - 60
        medium_y = h // 2 - 10
        hard_y = h // 2 + 40
        history_y = h // 2 + 110 

        self.easy_btn_rect = (center_x - btn_w//2, easy_y - btn_h//2, center_x + btn_w//2, easy_y + btn_h//2)
        self.medium_btn_rect = (center_x - btn_w//2, medium_y - btn_h//2, center_x + btn_w//2, medium_y + btn_h//2)
        self.hard_btn_rect = (center_x - btn_w//2, hard_y - btn_h//2, center_x + btn_w//2, hard_y + btn_h//2)
        self.history_btn_rect = (center_x - btn_w//2, history_y - btn_h//2, center_x + btn_w//2, history_y + btn_h//2) 

        self.draw_text(w // 2, h // 2 - 110, "Select Difficulty", ("Times new roman ", 26), "#DCDCDC", "text")

        self.canvas.create_rectangle(self.easy_btn_rect, fill=easy_fill, outline=outline_color, width=2, tags="text")
        self.draw_text(center_x, easy_y, " Easy ", ("Comic Sans MS", 20), text_color, "text")

        self.canvas.create_rectangle(self.medium_btn_rect, fill=medium_fill, outline=outline_color, width=2, tags="text")
        self.draw_text(center_x, medium_y, " Medium ", ("Comic Sans MS", 20), text_color, "text")

        self.canvas.create_rectangle(self.hard_btn_rect, fill=hard_fill, outline=outline_color, width=2, tags="text")
        self.draw_text(center_x, hard_y, " Hard ", ("Comic Sans MS", 20), text_color, "text")
        
        self.canvas.create_rectangle(self.history_btn_rect, fill=history_fill, outline=outline_color, width=2, tags="text")
        self.draw_text(center_x, history_y, " View Full History ", ("Berlin Sans FB", 16), "#DDDDDD", "text")


# --- SCREEN 3: Pygame Main Game Function ---

class GameScreen(AnimatedScreen):
    def __init__(self, parent, app_controller, difficulty):
        super().__init__(parent, app_controller)
        self.difficulty = difficulty
        
        self.board = [' ' for _ in range(9)]
        self.current_player = 'X'
        self.game_over = False
        self.winner = None
        self.ai_thinking = False
        self.move_count = 0 
        
        self.original_cross_img = None
        self.original_circle_img = None
        self.draw_sound = None
        self.cross_img = None
        self.circle_img = None
        
        self.load_assets()
        
        self.bind_keys()
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        
        self.scale_images() 
        self.reset_game_state() 

    def load_assets(self):
        try:
            self.original_cross_img = Image.open(CROSS_IMG_FILE)
            self.original_circle_img = Image.open(CIRCLE_IMG_FILE)
            self.draw_sound = self.app.draw_sound 
        except Exception as e:
            messagebox.showerror("Asset Error", f"Failed to load assets: {e}\n. Make sure files are in the same folder.")
            self.app.root.destroy()

    def bind_keys(self):
        self.app.root.bind("r", self.go_to_menu)
        self.app.root.bind("R", self.go_to_menu)
        self.app.root.bind("<Escape>", self.go_to_menu)

    def unbind_keys(self):
        self.app.root.unbind("r")
        self.app.root.unbind("R")
        self.app.root.unbind("<Escape>")

    def go_to_menu(self, event=None):
        self.unbind_keys()
        self.stop_animation()
        if not self.game_over:
            self.app.record_game_result("Incomplete", self.move_count)
        self.app.switch_screen(DifficultyScreen)
        
    def on_resize_hook(self):
        self.scale_images()

    def scale_images(self):
        img_size_base = min(self.cell_width, self.cell_height) if min(self.cell_width, self.cell_height) > 0 else 1
        img_size = int(img_size_base * 0.75)
        
        if img_size < 1 or not self.original_cross_img:
            self.cross_img = None 
            self.circle_img = None
            return

        try:
            resized_cross = self.original_cross_img.resize((img_size, img_size), Image.Resampling.LANCZOS)
            self.cross_img = ImageTk.PhotoImage(resized_cross)
            
            resized_circle = self.original_circle_img.resize((img_size, img_size), Image.Resampling.LANCZOS)
            self.circle_img = ImageTk.PhotoImage(resized_circle)
        except ValueError:
            self.cross_img = None
            self.circle_img = None


    def draw_marks(self):
        self.canvas.delete("marks")
        if not self.cross_img or not self.circle_img:
            return
        
        cw = self.cell_width
        ch = self.cell_height
            
        for i in range(9):
            row, col = divmod(i, 3)
            mark = self.board[i]
            
            x = (col * cw) + (cw // 2) 
            y = (row * ch) + (ch // 2) 
            
            if mark == 'X':
                self.canvas.create_image(x, y, image=self.cross_img, tags="marks")
            elif mark == 'O':
                self.canvas.create_image(x, y, image=self.circle_img, tags="marks")

    def draw_scene(self):
        self.canvas.delete("all")
        w, h = self.width, self.height
        if w < 1 or h < 1: 
            return
            
        self.draw_starfield()
        
        light_x = w // 2 + math.cos(self.angle) * (w * 0.7)
        light_y = h // 2 + math.sin(self.angle) * (h * 0.7)
        self.angle += 0.02
        
        self.draw_grid_glowing(light_x, light_y)
        self.draw_marks()
        
        if self.game_over:
            if self.winner == 'Draw':
                self.draw_text(w // 2, h // 2 - 50, "IT'S A DRAW!", ("Times new roman", 50, "bold"), "#FFFF00", "text")
            else:
                self.draw_text(w // 2, h // 2 - 50, f"{self.winner} WINS!", ("Times new roman ", 50, "bold"), "#00FF00", "text")
            self.draw_text(w // 2, h - 50, "Press (R) or (ESC) for Menu", ("Times new roman", 22), "#C8C8C8", "text")
        else:
            status = "Your Turn (X)" if self.current_player == 'X' else "AI is Thinking (O)..."
            color = "#00B4FF" if self.current_player == 'X' else "#FF6464"
            self.draw_text(w // 2, h - 50, status, ("Times new roman ", 22), color, "text")

    def on_canvas_click(self, event):
        if self.game_over or self.current_player == 'O' or self.ai_thinking:
            return
        
        if self.cell_width == 0 or self.cell_height == 0:
            return
            
        grid_x = event.x
        grid_y = event.y
            
        col = grid_x // self.cell_width
        row = grid_y // self.cell_height
        
        if not (0 <= col < 3 and 0 <= row < 3):
            return
            
        index = row * 3 + col
        
        if 0 <= index < 9 and self.board[index] == ' ':
            self.board[index] = 'X'
            self.move_count += 1 
            if self.draw_sound:
                self.draw_sound.play()
                
            self.winner = check_winner(self.board)
            if self.winner:
                self.end_game(self.winner) 
            else:
                self.current_player = 'O'
                self.ai_thinking = True
                self.after(500, self.ai_move_action) 
            
            self.draw_scene() 

    def ai_move_action(self):
        """Function to run the AI move logic."""
        move = None
        if self.difficulty == "Easy":
            available_moves = [i for i in range(9) if self.board[i] == ' ']
            if available_moves:
                move = random.choice(available_moves)
        elif self.difficulty == "Medium":
            _, move = minimax(list(self.board), 2, True)
        else:  # Hard
            _, move = minimax(list(self.board), None, True)

        if move is not None:
            self.board[move] = 'O'
            self.move_count += 1 
            if self.draw_sound:
                self.draw_sound.play()
            self.winner = check_winner(self.board)
            if self.winner:
                self.end_game(self.winner) 
            else:
                self.current_player = 'X'
        
        self.ai_thinking = False
        self.draw_scene() 

    def end_game(self, winner_result):
        self.game_over = True
        self.winner = winner_result
        self.app.record_game_result(self.winner, self.move_count)
        self.draw_scene() 

    def reset_game_state(self): 
        """Resets the board and tosses for the first move."""
        self.board = [' ' for _ in range(9)]
        self.game_over = False
        self.winner = None
        self.ai_thinking = False
        self.move_count = 0 
        self.current_player = random.choice(['X', 'O'])
        
        if self.current_player == 'O':
            self.ai_thinking = True
            self.after(500, self.ai_move_action)
        
        self.draw_scene()

# --- Main Application Controller ---

class TicTacApp:
    def __init__(self, root):
        self.root = root
        # Title and geometry will be set by switch_screen
        self.root.configure(bg="black")
        self.root.minsize(300, 300) 

        self.is_fullscreen = False
        self.current_frame = None
        
        # Store the last geometry for exiting fullscreen
        self.last_width = WELCOME_WIDTH
        self.last_height = WELCOME_HEIGHT
        
        try:
            pygame.init()
            pygame.mixer.init()
            self.draw_sound = pygame.mixer.Sound(DRAW_SOUND_FILE)
        except Exception as e:
            print(f"Could not init pygame mixer, sounds will be off. Error: {e}")
            self.draw_sound = None
        
        # Global key bindings
        self.root.bind("<F11>", self.toggle_fullscreen)
        self.root.bind("<F>", self.toggle_fullscreen)
        self.root.bind("<f>", self.toggle_fullscreen)
        
        # Start with the Welcome Screen
        self.switch_screen(WelcomeScreen)

    def record_game_result(self, winner, moves):
        """Stores the full game history to a text file."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if winner == 'Draw':
            text = f"Draw in {moves} moves"
        elif winner == 'Incomplete':
            text = f"Game left incomplete after {moves} moves"
        else:
            text = f"{winner} won in {moves} moves"
            
        log_entry = f"[{timestamp}] {text}\n"
        
        try:
            with open(HISTORY_FILE, "a") as f:
                f.write(log_entry)
        except Exception as e:
            print(f"Error writing to history file: {e}")

    def switch_screen(self, screen_class, *args):
        """Destroys the current screen and replaces it with a new one."""
        if self.current_frame:
            self.current_frame.stop_animation()
            self.current_frame.destroy()
            
        # Update title and geometry based on the new screen
        if screen_class == WelcomeScreen:
            self.root.title("Welcome to Galaxy Quest")
            self.last_width, self.last_height = WELCOME_WIDTH, WELCOME_HEIGHT
            if not self.is_fullscreen:
                self.root.geometry(f"{self.last_width}x{self.last_height}")
        
        elif screen_class == DifficultyScreen:
            self.root.title("Tic Tac Toe - Select Difficulty")
            self.last_width, self.last_height = 600, 600
            if not self.is_fullscreen:
                self.root.geometry(f"{self.last_width}x{self.last_height}")
        
        elif screen_class == GameScreen:
            difficulty = args[0] if args else "Unknown"
            self.root.title(f"Tic Tac Toe - {difficulty} Mode")
            self.last_width, self.last_height = 600, 600
            if not self.is_fullscreen:
                self.root.geometry(f"{self.last_width}x{self.last_height}")

        self.current_frame = screen_class(self.root, self, *args)
        self.current_frame.pack(fill="both", expand=True)
        self.current_frame.start_animation()

    def toggle_fullscreen(self, event=None):
        self.is_fullscreen = not self.is_fullscreen
        self.root.attributes("-fullscreen", self.is_fullscreen)
        if not self.is_fullscreen:
            # Restore to the last known non-fullscreen size
            self.root.geometry(f"{self.last_width}x{self.last_height}")

    def minimize_game(self, event=None):
        """Minimizes the window to the taskbar."""
        if self.is_fullscreen:
            self.toggle_fullscreen() # Must exit fullscreen to iconify
        self.root.iconify()

    def on_close(self):
        """Handle window close event."""
        if self.draw_sound:
            pygame.mixer.quit()
            pygame.quit()
        
        # Properly handle incomplete game on exit
        if isinstance(self.current_frame, GameScreen) and not self.current_frame.game_over:
            self.record_game_result("Incomplete", self.current_frame.move_count)
            
        self.root.destroy()


# --- Main Execution ---

if __name__ == "__main__":
    try:
        # --- STAGE 1: Run the Unified Application ---
        root = tk.Tk()
        app = TicTacApp(root)
        root.protocol("WM_DELETE_WINDOW", app.on_close)
        root.mainloop()
            
    except tk.TclError as e:
        if "application has been destroyed" not in str(e).lower():
            raise e
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        sys.exit()