import random
import tkinter as tk


COLS = 10
ROWS = 20
CELL = 24
PANEL_W = 180


COLORS = {
    "I": "#00E5FF",
    "O": "#FFD400",
    "T": "#B44CFF",
    "S": "#00C853",
    "Z": "#FF1744",
    "J": "#2979FF",
    "L": "#FF9100",
}


BASE_SHAPES_4x4 = {
    # Each list contains (x, y) coordinates in a 4x4 grid for rotation state 0.
    "I": [(0, 1), (1, 1), (2, 1), (3, 1)],
    "O": [(1, 0), (2, 0), (1, 1), (2, 1)],
    "T": [(1, 0), (0, 1), (1, 1), (1, 2)],
    "S": [(1, 0), (2, 0), (0, 1), (1, 1)],
    "Z": [(0, 0), (1, 0), (1, 1), (2, 1)],
    "J": [(0, 0), (0, 1), (1, 1), (1, 2)],
    "L": [(2, 0), (1, 1), (2, 1), (1, 2)],
}


def rotate_points_cw(points, n_cw):
    """Rotate points inside a 4x4 grid clockwise by n_cw."""
    n = n_cw % 4
    out = points[:]
    for _ in range(n):
        # (x, y) -> (3 - y, x) for clockwise rotation in 4x4.
        out = [(3 - y, x) for (x, y) in out]
    return out


def shape_rotations(piece_type):
    base = BASE_SHAPES_4x4[piece_type]
    return [rotate_points_cw(base, r) for r in range(4)]


class Tetromino:
    def __init__(self, piece_type: str):
        self.type = piece_type
        self.rot = 0
        # Spawn position: centered horizontally with a slight upward bias.
        self.x = 3
        self.y = -1

    @property
    def color(self):
        return COLORS[self.type]

    def blocks(self, rot_override=None):
        rot = self.rot if rot_override is None else rot_override
        coords = shape_rotations(self.type)[rot]
        return [(self.x + x, self.y + y) for (x, y) in coords]

    def rotated(self, direction):
        """Return a new rot index after applying rotation direction (+1 cw, -1 ccw)."""
        return (self.rot + direction) % 4


class TetrisGame:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Tetris (Python / tkinter)")

        self.board = [[None for _ in range(COLS)] for _ in range(ROWS)]
        self.canvas = tk.Canvas(
            root,
            width=COLS * CELL + PANEL_W,
            height=ROWS * CELL + 20,
            bg="black",
            highlightthickness=0,
        )
        self.canvas.pack()

        self.board_origin_x = 10
        self.board_origin_y = 10

        # Game state
        self.score = 0
        self.lines = 0
        self.level = 1
        self.game_over = False
        self.paused = False

        self.bag = []
        self.next_queue = []

        self.current = None
        self.next_piece = None

        self.after_id = None
        self.soft_drop_pressed = False

        # Input
        self.root.bind("<KeyPress-Left>", lambda e: self.handle_move(-1))
        self.root.bind("<KeyPress-Right>", lambda e: self.handle_move(1))
        self.root.bind("<KeyPress-Down>", lambda e: self.handle_soft_drop())
        self.root.bind("<KeyPress-Up>", lambda e: self.handle_rotate(1))
        self.root.bind("<KeyPress-z>", lambda e: self.handle_rotate(-1))
        self.root.bind("<KeyPress-Z>", lambda e: self.handle_rotate(-1))
        self.root.bind("<KeyPress-Up>", lambda e: self.handle_rotate(1))
        self.root.bind("<KeyPress-space>", lambda e: self.handle_hard_drop())
        self.root.bind("<KeyPress-p>", lambda e: self.toggle_pause())
        self.root.bind("<KeyPress-P>", lambda e: self.toggle_pause())
        self.root.bind("<KeyPress-r>", lambda e: self.restart())
        self.root.bind("<KeyPress-R>", lambda e: self.restart())
        self.root.bind("<Escape>", lambda e: self.root.destroy())

        self.reset()

    def reset(self):
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None

        self.board = [[None for _ in range(COLS)] for _ in range(ROWS)]
        self.score = 0
        self.lines = 0
        self.level = 1
        self.game_over = False
        self.paused = False
        self.bag = []
        self.next_queue = []

        self.current = None
        self.next_piece = self._pop_piece()
        self.spawn_new_piece()
        self.render()
        self.schedule_tick()

    def _fill_bag(self):
        self.bag = list(COLORS.keys())
        random.shuffle(self.bag)

    def _pop_piece(self):
        if not self.bag:
            self._fill_bag()
        return self.bag.pop()

    def _ensure_next(self):
        if self.next_piece is None:
            self.next_piece = self._pop_piece()

    def _drop_interval_ms(self):
        # Faster with higher level; keep it playable.
        # Level 1: ~800ms, then decreases.
        base = 800
        factor = 0.88 ** max(0, self.level - 1)
        return max(70, int(base * factor))

    def schedule_tick(self):
        if self.game_over or self.paused:
            return
        self.after_id = self.root.after(self._drop_interval_ms(), self.tick)

    def tick(self):
        if self.game_over or self.paused:
            return
        moved = self.step_down()
        if not moved:
            # Piece locked inside step_down().
            pass
        self.render()
        self.schedule_tick()

    def spawn_new_piece(self):
        self._ensure_next()
        self.current = Tetromino(self.next_piece)
        self.next_piece = self._pop_piece()

        if self._collides(self.current.blocks()):
            self.game_over = True

    def restart(self):
        self.reset()

    def toggle_pause(self):
        if self.game_over:
            return
        self.paused = not self.paused
        if not self.paused:
            self.schedule_tick()
        self.render()

    def _collides(self, blocks):
        for x, y in blocks:
            # Off-screen above top is allowed.
            if y < 0:
                continue
            if x < 0 or x >= COLS or y >= ROWS:
                return True
            if self.board[y][x] is not None:
                return True
        return False

    def _lock_current(self):
        for x, y in self.current.blocks():
            if y < 0:
                # Locking with blocks above top means game over.
                self.game_over = True
                return
            self.board[y][x] = self.current.color
        self.clear_lines()
        self.spawn_new_piece()

    def clear_lines(self):
        new_rows = []
        cleared = 0
        for row in self.board:
            if all(cell is not None for cell in row):
                cleared += 1
            else:
                new_rows.append(row)
        while len(new_rows) < ROWS:
            new_rows.insert(0, [None for _ in range(COLS)])
        if cleared:
            self.lines += cleared
            # Simple scoring: classic-ish.
            line_scores = {1: 100, 2: 300, 3: 500, 4: 800}
            self.score += line_scores.get(cleared, cleared * 100) * self.level
            self.level = 1 + self.lines // 10

    def step_down(self):
        moved = self.try_move(0, 1)
        if not moved:
            self._lock_current()
        return moved

    def try_move(self, dx, dy):
        if self.game_over or self.paused:
            return False
        self.current.x += dx
        self.current.y += dy
        if self._collides(self.current.blocks()):
            self.current.x -= dx
            self.current.y -= dy
            return False
        return True

    def handle_move(self, dx):
        self.try_move(dx, 0)
        self.render()

    def handle_soft_drop(self):
        if self.game_over or self.paused:
            return
        moved = self.step_down()
        if moved:
            self.score += 1  # small reward
        self.render()

    def handle_rotate(self, direction):
        if self.game_over or self.paused:
            return
        old_rot = self.current.rot
        new_rot = self.current.rotated(direction)

        # Apply rotation
        self.current.rot = new_rot
        # Basic wall-kick: try a few offsets to resolve collisions.
        # (Not full SRS, but good enough for a small program.)
        for dx, dy in [(0, 0), (-1, 0), (1, 0), (-2, 0), (2, 0), (0, -1), (-1, -1), (1, -1)]:
            self.current.x += dx
            self.current.y += dy
            if not self._collides(self.current.blocks()):
                self.render()
                return
            self.current.x -= dx
            self.current.y -= dy

        # Revert if all kicks fail
        self.current.rot = old_rot

    def hard_drop_y(self):
        # Compute the y position where the current piece would land.
        test_y = self.current.y
        while True:
            next_blocks = [(x, y + 1) for (x, y) in self.current.blocks()]
            # Note: blocks() uses current.y, so we can just test by incrementing y.
            # We'll compute collision with y+1.
            if self._collides(next_blocks):
                break
            test_y += 1
            self.current.y = test_y
        # Restore y? Above we mutated current.y; ensure consistent.
        return self.current.y

    def handle_hard_drop(self):
        if self.game_over or self.paused:
            return

        start_y = self.current.y
        while self.try_move(0, 1):
            pass
        dropped = self.current.y - start_y
        self.score += 2 * max(0, dropped)

        # Piece might be locked already by step_down? try_move doesn't lock.
        # So we need to lock if it can't move further.
        # After the loop, if moving down failed, lock current.
        self._lock_current()
        self.render()

    def draw_cell(self, x, y, color, outline=None, stipple=None):
        if y < 0:
            return
        x0 = self.board_origin_x + x * CELL
        y0 = self.board_origin_y + y * CELL
        pad = 2
        if outline is None:
            outline = color
        self.canvas.create_rectangle(
            x0 + pad,
            y0 + pad,
            x0 + CELL - pad,
            y0 + CELL - pad,
            fill=color,
            outline=outline,
            width=2,
            stipple=stipple,
        )

    def draw_ghost(self):
        if self.game_over or self.paused or self.current is None:
            return
        # Ghost: move piece down until collision, then draw in a lighter style.
        ghost_blocks = self.current.blocks()
        while not self._collides([(x, y + 1) for (x, y) in ghost_blocks]):
            ghost_blocks = [(x, y + 1) for (x, y) in ghost_blocks]
        for x, y in ghost_blocks:
            if y >= 0:
                self.draw_cell(x, y, color="#777777", outline=self.current.color, stipple="gray50")

    def render_board_blocks(self):
        for y in range(ROWS):
            for x in range(COLS):
                color = self.board[y][x]
                if color is not None:
                    self.draw_cell(x, y, color)

    def render_current(self):
        if self.current is None or self.game_over:
            return
        for x, y in self.current.blocks():
            self.draw_cell(x, y, self.current.color)

    def render_next(self):
        # Draw "next piece" into the right panel.
        if self.next_piece is None:
            return
        rotations = shape_rotations(self.next_piece)
        # Use rotation 0 for preview.
        blocks = rotations[0]

        # Clear area by painting a background rectangle behind it.
        panel_x0 = COLS * CELL + 10
        panel_y0 = 30
        self.canvas.create_rectangle(
            panel_x0,
            panel_y0,
            COLS * CELL + PANEL_W - 10,
            panel_y0 + 4 * CELL,
            fill="black",
            outline="",
        )

        for (bx, by) in blocks:
            px = panel_x0 + 30 + bx * CELL // 1
            py = panel_y0 + by * CELL // 1
            # Since CELL is small and panel is right, scale by CELL directly.
            pad = 2
            self.canvas.create_rectangle(
                px + pad,
                py + pad,
                px + CELL - pad,
                py + CELL - pad,
                fill=COLORS[self.next_piece],
                outline=COLORS[self.next_piece],
                width=2,
            )

    def render_text(self):
        # Headline and stats
        panel_x = COLS * CELL + 20
        self.canvas.create_text(panel_x, 10, anchor="nw", fill="white", text="TETRIS", font=("Arial", 18, "bold"))
        self.canvas.create_text(panel_x, 40, anchor="nw", fill="white", text=f"Score: {self.score}", font=("Arial", 12))
        self.canvas.create_text(panel_x, 65, anchor="nw", fill="white", text=f"Lines: {self.lines}", font=("Arial", 12))
        self.canvas.create_text(panel_x, 90, anchor="nw", fill="white", text=f"Level: {self.level}", font=("Arial", 12))
        self.canvas.create_text(panel_x, 140, anchor="nw", fill="white", text="Next", font=("Arial", 12, "bold"))

        if self.paused and not self.game_over:
            self.canvas.create_text(
                COLS * CELL // 2,
                ROWS * CELL // 2,
                fill="white",
                text="PAUSED",
                font=("Arial", 28, "bold"),
            )

        if self.game_over:
            self.canvas.create_text(
                COLS * CELL // 2,
                ROWS * CELL // 2,
                fill="white",
                text="GAME OVER",
                font=("Arial", 28, "bold"),
            )
            self.canvas.create_text(
                COLS * CELL // 2,
                ROWS * CELL // 2 + 38,
                fill="white",
                text="Press R to restart",
                font=("Arial", 12),
            )

        # Controls hint
        hint = "←/→ move | ↓ soft | ↑ rotate | Z rotate CCW | Space drop | P pause | R restart"
        self.canvas.create_text(panel_x, ROWS * CELL + 5, anchor="sw", fill="#cccccc", text=hint, font=("Arial", 10))

    def render(self):
        self.canvas.delete("all")
        self.render_text()
        self.render_board_blocks()
        self.draw_ghost()
        self.render_current()
        self.render_next()


def main():
    root = tk.Tk()
    game = TetrisGame(root)
    game.render()
    root.mainloop()


if __name__ == "__main__":
    main()

