import json
import random
import tkinter as tk
from pathlib import Path
from tkinter import messagebox


class SlidingPuzzle:
    """Core game state and puzzle rules."""

    def __init__(self, size=4):
        self.size = size
        self.board = []
        self.empty_index = 0
        self.reset(size)

    def reset(self, size=None):
        if size is not None:
            self.size = size

        total_tiles = self.size * self.size
        self.board = list(range(1, total_tiles)) + [0]
        self.empty_index = total_tiles - 1

    def _index_to_row_col(self, index):
        return divmod(index, self.size)

    def _row_col_to_index(self, row, col):
        return row * self.size + col

    def get_neighbors(self, index=None):
        if index is None:
            index = self.empty_index

        row, col = self._index_to_row_col(index)
        neighbors = []

        for row_offset, col_offset in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            next_row = row + row_offset
            next_col = col + col_offset
            if 0 <= next_row < self.size and 0 <= next_col < self.size:
                neighbors.append(self._row_col_to_index(next_row, next_col))

        return neighbors

    def can_move(self, index):
        return index in self.get_neighbors(self.empty_index)

    def move(self, index):
        if not self.can_move(index):
            return False

        self.board[self.empty_index], self.board[index] = (
            self.board[index],
            self.board[self.empty_index],
        )
        self.empty_index = index
        return True

    def is_solved(self):
        solved_board = list(range(1, self.size * self.size)) + [0]
        return self.board == solved_board

    def shuffle(self, steps=None):
        self.reset(self.size)

        if steps is None:
            steps = max(80, self.size * self.size * 12)

        previous_empty = None

        for _ in range(steps):
            choices = self.get_neighbors(self.empty_index)
            if previous_empty in choices and len(choices) > 1:
                choices.remove(previous_empty)

            next_index = random.choice(choices)
            previous_empty = self.empty_index
            self.board[self.empty_index], self.board[next_index] = (
                self.board[next_index],
                self.board[self.empty_index],
            )
            self.empty_index = next_index

        if self.is_solved():
            fallback_move = random.choice(self.get_neighbors(self.empty_index))
            self.move(fallback_move)


class BestScoreStore:
    """Small JSON store for best scores per difficulty."""

    def __init__(self, path):
        self.path = Path(path)
        self.data = self._load()

    def _load(self):
        if not self.path.exists():
            return {}

        try:
            with self.path.open("r", encoding="utf-8") as file:
                loaded = json.load(file)
                return loaded if isinstance(loaded, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def save(self):
        try:
            with self.path.open("w", encoding="utf-8") as file:
                json.dump(self.data, file, indent=2)
        except OSError:
            pass

    def get(self, difficulty):
        return self.data.get(difficulty)

    def update(self, difficulty, moves, seconds):
        best_score = self.get(difficulty)
        candidate = {"moves": moves, "seconds": seconds}

        if best_score is None:
            self.data[difficulty] = candidate
            self.save()
            return True

        current_rank = (best_score["seconds"], best_score["moves"])
        candidate_rank = (seconds, moves)

        if candidate_rank < current_rank:
            self.data[difficulty] = candidate
            self.save()
            return True

        return False


class PuzzleGameApp:
    DIFFICULTIES = {"Easy": 3, "Medium": 4, "Hard": 5}

    THEMES = {
        "Midnight": {
            "bg": "#0f1720",
            "panel": "#16212d",
            "panel_alt": "#223243",
            "tile": "#3aa6ff",
            "tile_hover": "#67bcff",
            "tile_text": "#f5fbff",
            "inactive_tile": "#2a3948",
            "inactive_text": "#9fb2c4",
            "empty": "#0b1118",
            "text": "#e6edf5",
            "subtext": "#93a8bc",
            "button": "#253445",
            "button_hover": "#32485d",
            "accent": "#46d2b1",
            "success": "#57c46e",
            "success_text": "#0f1720",
            "shadow": "#091017",
        },
        "Daylight": {
            "bg": "#edf3f8",
            "panel": "#ffffff",
            "panel_alt": "#dce6ef",
            "tile": "#2475ea",
            "tile_hover": "#4c8ff0",
            "tile_text": "#ffffff",
            "inactive_tile": "#c6d3df",
            "inactive_text": "#53677b",
            "empty": "#f4f8fb",
            "text": "#172b3d",
            "subtext": "#60748a",
            "button": "#dfe7ef",
            "button_hover": "#ced9e4",
            "accent": "#0da27a",
            "success": "#17b26a",
            "success_text": "#ffffff",
            "shadow": "#d5dde6",
        },
    }

    TILE_SIZES = {3: 132, 4: 102, 5: 82}
    FONT_SIZES = {3: 28, 4: 24, 5: 20}

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Modern Puzzle Game")
        self.root.minsize(840, 760)

        self.theme_name = "Midnight"
        self.colors = self.THEMES[self.theme_name]
        self.logic = SlidingPuzzle(self.DIFFICULTIES["Medium"])
        self.score_store = BestScoreStore(Path(__file__).with_name("puzzle_best_scores.json"))

        self.difficulty_var = tk.StringVar(value="Medium")
        self.timer_value = 0
        self.move_count = 0
        self.timer_job = None
        self.game_won = False

        self.difficulty_buttons = {}
        self.action_buttons = []

        self._build_ui()
        self._apply_theme()
        self.start_new_game()

    def _build_ui(self):
        self.main_frame = tk.Frame(self.root)
        self.main_frame.pack(expand=True, padx=32, pady=28)

        self.title_label = tk.Label(
            self.main_frame,
            text="Puzzle Grid",
            font=("Segoe UI Semibold", 30),
        )
        self.title_label.pack(pady=(0, 6))

        self.subtitle_label = tk.Label(
            self.main_frame,
            text="Slide each tile into place, beat the clock, and top your best score.",
            font=("Segoe UI", 12),
        )
        self.subtitle_label.pack(pady=(0, 18))

        self.level_frame = tk.Frame(self.main_frame)
        self.level_frame.pack(pady=(0, 18))

        self.level_label = tk.Label(
            self.level_frame,
            text="Difficulty",
            font=("Segoe UI Semibold", 11),
        )
        self.level_label.grid(row=0, column=0, padx=(0, 14))

        self.level_button_wrap = tk.Frame(self.level_frame)
        self.level_button_wrap.grid(row=0, column=1)

        for column, name in enumerate(self.DIFFICULTIES):
            button = tk.Button(
                self.level_button_wrap,
                text=name,
                font=("Segoe UI Semibold", 10),
                width=9,
                bd=0,
                relief="flat",
                cursor="hand2",
                command=lambda selected=name: self.change_difficulty(selected),
            )
            button.grid(row=0, column=column, padx=6)
            self.difficulty_buttons[name] = button

        self.stats_frame = tk.Frame(self.main_frame)
        self.stats_frame.pack(pady=(0, 18))

        self.timer_card, self.timer_value_label = self._create_stat_card("Timer", "00:00")
        self.moves_card, self.moves_value_label = self._create_stat_card("Moves", "0")
        self.best_card, self.best_value_label = self._create_stat_card("Best", "--")

        self.timer_card.grid(row=0, column=0, padx=8)
        self.moves_card.grid(row=0, column=1, padx=8)
        self.best_card.grid(row=0, column=2, padx=8)

        self.status_label = tk.Label(
            self.main_frame,
            text="Only tiles next to the empty slot can move.",
            font=("Segoe UI", 11),
        )
        self.status_label.pack(pady=(0, 18))

        self.board_shell = tk.Frame(self.main_frame, bd=0, highlightthickness=0)
        self.board_shell.pack(pady=(0, 22))

        self.board_frame = tk.Frame(self.board_shell)
        self.board_frame.pack(padx=18, pady=18)

        self.controls_frame = tk.Frame(self.main_frame)
        self.controls_frame.pack()

        self.restart_button = self._create_action_button("Restart", self.start_new_game)
        self.shuffle_button = self._create_action_button("Shuffle", self.start_new_game)
        self.theme_button = self._create_action_button("Switch Theme", self.toggle_theme)

        self.restart_button.grid(row=0, column=0, padx=8)
        self.shuffle_button.grid(row=0, column=1, padx=8)
        self.theme_button.grid(row=0, column=2, padx=8)

    def _create_stat_card(self, title, value):
        card = tk.Frame(self.stats_frame, width=180, height=92, bd=0, highlightthickness=0)
        card.grid_propagate(False)
        card.pack_propagate(False)

        title_label = tk.Label(card, text=title, font=("Segoe UI Semibold", 10))
        title_label.pack(pady=(16, 6))

        value_label = tk.Label(card, text=value, font=("Segoe UI Semibold", 20))
        value_label.pack()

        card.title_label = title_label
        card.value_label = value_label
        return card, value_label

    def _create_action_button(self, text, command):
        button = tk.Button(
            self.controls_frame,
            text=text,
            command=command,
            font=("Segoe UI Semibold", 11),
            padx=22,
            pady=12,
            bd=0,
            relief="flat",
            cursor="hand2",
        )
        self._bind_button_hover(button)
        self.action_buttons.append(button)
        return button

    def _bind_button_hover(self, button):
        def on_enter(_event):
            button.configure(bg=self.colors["button_hover"])

        def on_leave(_event):
            button.configure(bg=self.colors["button"])

        button.bind("<Enter>", on_enter)
        button.bind("<Leave>", on_leave)

    def _apply_theme(self):
        self.colors = self.THEMES[self.theme_name]
        self.root.configure(bg=self.colors["bg"])
        self.main_frame.configure(bg=self.colors["bg"])
        self.level_frame.configure(bg=self.colors["bg"])
        self.level_button_wrap.configure(bg=self.colors["bg"])
        self.stats_frame.configure(bg=self.colors["bg"])
        self.board_shell.configure(bg=self.colors["panel"])
        self.board_frame.configure(bg=self.colors["panel"])
        self.controls_frame.configure(bg=self.colors["bg"])

        self.title_label.configure(bg=self.colors["bg"], fg=self.colors["text"])
        self.subtitle_label.configure(bg=self.colors["bg"], fg=self.colors["subtext"])
        self.level_label.configure(bg=self.colors["bg"], fg=self.colors["subtext"])
        self.status_label.configure(bg=self.colors["bg"], fg=self.colors["subtext"])

        for card in (self.timer_card, self.moves_card, self.best_card):
            card.configure(bg=self.colors["panel"])
            card.title_label.configure(bg=self.colors["panel"], fg=self.colors["subtext"])
            card.value_label.configure(bg=self.colors["panel"], fg=self.colors["text"])

        for button in self.action_buttons:
            button.configure(
                bg=self.colors["button"],
                fg=self.colors["text"],
                activebackground=self.colors["button_hover"],
                activeforeground=self.colors["text"],
            )

        self.theme_button.configure(
            text="Switch to Light" if self.theme_name == "Midnight" else "Switch to Dark"
        )

        self._refresh_difficulty_buttons()
        self.draw_board()

    def _refresh_difficulty_buttons(self):
        selected = self.difficulty_var.get()

        for name, button in self.difficulty_buttons.items():
            is_selected = name == selected
            background = self.colors["accent"] if is_selected else self.colors["button"]
            foreground = self.colors["success_text"] if is_selected else self.colors["text"]
            hover_color = self.colors["accent"] if is_selected else self.colors["button_hover"]

            button.configure(
                bg=background,
                fg=foreground,
                activebackground=hover_color,
                activeforeground=foreground,
            )

            def on_enter(_event, target=button, fill=hover_color):
                target.configure(bg=fill)

            def on_leave(_event, target=button, fill=background):
                target.configure(bg=fill)

            button.bind("<Enter>", on_enter)
            button.bind("<Leave>", on_leave)

    def toggle_theme(self):
        self.theme_name = "Daylight" if self.theme_name == "Midnight" else "Midnight"
        self._apply_theme()
        self._set_status("Theme updated. Pick the one that feels best to play.", "subtext")

    def change_difficulty(self, difficulty):
        if self.difficulty_var.get() == difficulty and not self.game_won:
            return

        self.difficulty_var.set(difficulty)
        self._refresh_difficulty_buttons()
        self.start_new_game()

    def start_new_game(self):
        size = self.DIFFICULTIES[self.difficulty_var.get()]
        self.logic.reset(size)
        self.logic.shuffle()

        self.move_count = 0
        self.timer_value = 0
        self.game_won = False

        self._stop_timer()
        self._update_stats()
        self._update_best_score()
        self._set_status("Board shuffled. Start sliding tiles into order.", "subtext")
        self.draw_board()

    def _start_timer(self):
        if self.timer_job is not None:
            return
        self.timer_job = self.root.after(1000, self._tick_timer)

    def _tick_timer(self):
        self.timer_value += 1
        self._update_stats()
        self.timer_job = self.root.after(1000, self._tick_timer)

    def _stop_timer(self):
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

    def _update_stats(self):
        self.timer_value_label.configure(text=self._format_time(self.timer_value))
        self.moves_value_label.configure(text=str(self.move_count))

    def _update_best_score(self):
        best = self.score_store.get(self.difficulty_var.get())
        if not best:
            self.best_value_label.configure(text="--")
            return

        best_text = f"{self._format_time(best['seconds'])} / {best['moves']} moves"
        self.best_value_label.configure(text=best_text)

    def _format_time(self, total_seconds):
        minutes, seconds = divmod(total_seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"

    def draw_board(self):
        for child in self.board_frame.winfo_children():
            child.destroy()

        size = self.logic.size
        tile_size = self.TILE_SIZES[size]
        font_size = self.FONT_SIZES[size]

        for index, value in enumerate(self.logic.board):
            row, col = divmod(index, size)

            if value == 0:
                cell = tk.Frame(
                    self.board_frame,
                    width=tile_size,
                    height=tile_size,
                    bg=self.colors["empty"],
                    highlightbackground=self.colors["panel_alt"],
                    highlightthickness=2,
                )
                cell.grid(row=row, column=col, padx=7, pady=7)
                cell.grid_propagate(False)
                continue

            movable = self.logic.can_move(index) and not self.game_won
            solved = self.game_won
            tile_bg = self.colors["success"] if solved else (
                self.colors["tile"] if movable else self.colors["inactive_tile"]
            )
            hover_bg = self.colors["success"] if solved else self.colors["tile_hover"]
            text_color = self.colors["success_text"] if solved else (
                self.colors["tile_text"] if movable else self.colors["inactive_text"]
            )

            cell = tk.Frame(
                self.board_frame,
                width=tile_size,
                height=tile_size,
                bg=tile_bg,
                highlightbackground=self.colors["shadow"],
                highlightthickness=1,
                cursor="hand2" if movable else "arrow",
            )
            cell.grid(row=row, column=col, padx=7, pady=7)
            cell.grid_propagate(False)
            cell.pack_propagate(False)

            label = tk.Label(
                cell,
                text=str(value),
                bg=tile_bg,
                fg=text_color,
                font=("Segoe UI Semibold", font_size),
            )
            label.place(relx=0.5, rely=0.5, anchor="center")

            if movable:
                self._bind_tile_events(cell, label, index, tile_bg, hover_bg, text_color)

    def _bind_tile_events(self, frame, label, index, base_color, hover_color, text_color):
        def on_enter(_event):
            frame.configure(bg=hover_color)
            label.configure(bg=hover_color, fg=self.colors["tile_text"])

        def on_leave(_event):
            frame.configure(bg=base_color)
            label.configure(bg=base_color, fg=text_color)

        def on_click(_event):
            self.handle_tile_click(index)

        for widget in (frame, label):
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            widget.bind("<Button-1>", on_click)

    def handle_tile_click(self, index):
        if self.game_won or not self.logic.can_move(index):
            return

        if self.move_count == 0 and self.timer_job is None:
            self._start_timer()

        if self.logic.move(index):
            self.move_count += 1
            self._update_stats()
            self.draw_board()

            if self.logic.is_solved():
                self._handle_win()
            else:
                self._set_status("Nice move. Keep building the sequence from top-left to bottom-right.", "subtext")

    def _handle_win(self):
        self.game_won = True
        self._stop_timer()
        self.draw_board()

        difficulty = self.difficulty_var.get()
        is_new_best = self.score_store.update(difficulty, self.move_count, self.timer_value)
        self._update_best_score()
        self._set_status("Puzzle solved. Clean finish.", "success")

        message = (
            f"You solved the {difficulty} puzzle in {self._format_time(self.timer_value)} "
            f"with {self.move_count} moves."
        )
        if is_new_best:
            message += "\n\nNew best score saved."

        messagebox.showinfo("You Win!", message)

    def _set_status(self, message, color_key):
        self.status_label.configure(text=message, fg=self.colors[color_key])

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    PuzzleGameApp().run()
