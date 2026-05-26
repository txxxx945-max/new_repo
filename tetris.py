import pygame
import random
import sys

pygame.init()

# --- 常量 ---
COLS, ROWS = 10, 20
BLOCK = 32
SIDEBAR = 180
WIDTH = COLS * BLOCK + SIDEBAR
HEIGHT = ROWS * BLOCK
FPS = 60

COLORS = {
    "bg":        (15,  15,  25),
    "grid":      (30,  30,  50),
    "sidebar":   (20,  20,  35),
    "border":    (60,  60, 100),
    "text":      (200, 200, 220),
    "highlight": (255, 220,  60),
    "ghost":     (60,  60,  80),
}

PIECE_COLORS = [
    (0,   240, 240),   # I  - 青
    (0,    80, 240),   # J  - 蓝
    (240, 160,   0),   # L  - 橙
    (240, 240,   0),   # O  - 黄
    (0,   240,   0),   # S  - 绿
    (160,   0, 240),   # T  - 紫
    (240,   0,   0),   # Z  - 红
]

SHAPES = [
    [[1, 1, 1, 1]],                        # I
    [[1, 0, 0], [1, 1, 1]],                # J
    [[0, 0, 1], [1, 1, 1]],                # L
    [[1, 1], [1, 1]],                      # O
    [[0, 1, 1], [1, 1, 0]],               # S
    [[0, 1, 0], [1, 1, 1]],               # T
    [[1, 1, 0], [0, 1, 1]],               # Z
]

SCORES_PER_LINE = [0, 100, 300, 500, 800]

LEVEL_SPEEDS = [800, 700, 600, 500, 400, 300, 220, 160, 110, 70, 50]


def rotate(shape):
    return [list(row) for row in zip(*shape[::-1])]


class Piece:
    def __init__(self, kind=None):
        self.kind = kind if kind is not None else random.randrange(len(SHAPES))
        self.shape = [row[:] for row in SHAPES[self.kind]]
        self.color = PIECE_COLORS[self.kind]
        self.x = COLS // 2 - len(self.shape[0]) // 2
        self.y = 0

    def cells(self, dx=0, dy=0, shape=None):
        s = shape if shape else self.shape
        return [(self.x + c + dx, self.y + r + dy)
                for r, row in enumerate(s)
                for c, v in enumerate(row) if v]


class Board:
    def __init__(self):
        self.grid = [[None] * COLS for _ in range(ROWS)]

    def valid(self, cells):
        for x, y in cells:
            if x < 0 or x >= COLS or y >= ROWS:
                return False
            if y >= 0 and self.grid[y][x]:
                return False
        return True

    def place(self, piece):
        for x, y in piece.cells():
            if 0 <= y < ROWS:
                self.grid[y][x] = piece.color

    def clear_lines(self):
        full = [r for r in range(ROWS) if all(self.grid[r])]
        for r in full:
            del self.grid[r]
            self.grid.insert(0, [None] * COLS)
        return len(full)

    def draw(self, surf):
        # 背景
        surf.fill(COLORS["bg"])
        # 网格线
        for c in range(COLS + 1):
            x = c * BLOCK
            pygame.draw.line(surf, COLORS["grid"], (x, 0), (x, HEIGHT))
        for r in range(ROWS + 1):
            y = r * BLOCK
            pygame.draw.line(surf, COLORS["grid"], (0, y), (COLS * BLOCK, y))
        # 已落方块
        for r in range(ROWS):
            for c in range(COLS):
                color = self.grid[r][c]
                if color:
                    draw_block(surf, c, r, color)


def draw_block(surf, col, row, color, alpha=255, ghost=False):
    x = col * BLOCK
    y = row * BLOCK
    if ghost:
        s = pygame.Surface((BLOCK, BLOCK), pygame.SRCALPHA)
        s.fill((*COLORS["ghost"], 120))
        surf.blit(s, (x, y))
        pygame.draw.rect(surf, color, (x + 1, y + 1, BLOCK - 2, BLOCK - 2), 1)
        return
    rect = pygame.Rect(x + 1, y + 1, BLOCK - 2, BLOCK - 2)
    pygame.draw.rect(surf, color, rect, border_radius=3)
    # 高光
    light = tuple(min(255, v + 70) for v in color)
    pygame.draw.line(surf, light, (x + 2, y + 2), (x + BLOCK - 3, y + 2), 2)
    pygame.draw.line(surf, light, (x + 2, y + 2), (x + 2, y + BLOCK - 3), 2)


def draw_sidebar(surf, score, level, lines, next_piece, held_piece, font_big, font_med, font_sm):
    ox = COLS * BLOCK
    oy = 0
    # 侧边栏背景
    pygame.draw.rect(surf, COLORS["sidebar"], (ox, oy, SIDEBAR, HEIGHT))
    pygame.draw.line(surf, COLORS["border"], (ox, 0), (ox, HEIGHT), 2)

    def label(text, y, font=font_sm, color=COLORS["text"]):
        t = font.render(text, True, color)
        surf.blit(t, (ox + SIDEBAR // 2 - t.get_width() // 2, y))

    def value(text, y, font=font_med, color=COLORS["highlight"]):
        t = font.render(text, True, color)
        surf.blit(t, (ox + SIDEBAR // 2 - t.get_width() // 2, y))

    # 标题
    title = font_big.render("TETRIS", True, COLORS["highlight"])
    surf.blit(title, (ox + SIDEBAR // 2 - title.get_width() // 2, 12))

    # 分数
    label("SCORE", 70)
    value(str(score), 88)

    # 等级
    label("LEVEL", 130)
    value(str(level), 148)

    # 行数
    label("LINES", 190)
    value(str(lines), 208)

    # 下一个
    label("NEXT", 260)
    if next_piece:
        _draw_preview(surf, next_piece, ox + SIDEBAR // 2, 295)

    # 保留
    label("HOLD", 370)
    if held_piece:
        _draw_preview(surf, held_piece, ox + SIDEBAR // 2, 405)

    # 操作说明
    tips = [
        ("←→", "移动"),
        ("↑  ", "旋转"),
        ("↓  ", "加速"),
        ("空格", "直落"),
        ("C  ", "保留"),
        ("P  ", "暂停"),
    ]
    ty = HEIGHT - len(tips) * 22 - 10
    for key, action in tips:
        t = font_sm.render(f"{key}  {action}", True, (120, 120, 160))
        surf.blit(t, (ox + 12, ty))
        ty += 22


def _draw_preview(surf, piece, cx, cy):
    cols = len(piece.shape[0])
    rows = len(piece.shape)
    bs = 22
    ox = cx - cols * bs // 2
    oy = cy
    for r, row in enumerate(piece.shape):
        for c, v in enumerate(row):
            if v:
                rect = pygame.Rect(ox + c * bs + 1, oy + r * bs + 1, bs - 2, bs - 2)
                pygame.draw.rect(surf, piece.color, rect, border_radius=2)


def get_ghost(piece, board):
    dy = 0
    while board.valid(piece.cells(dy=dy + 1)):
        dy += 1
    return dy


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("俄罗斯方块")
        self.clock = pygame.time.Clock()

        self.font_big = pygame.font.SysFont("Arial", 22, bold=True)
        self.font_med = pygame.font.SysFont("Arial", 18, bold=True)
        self.font_sm  = pygame.font.SysFont("Arial", 13)

        self.reset()

    def reset(self):
        self.board = Board()
        self.score = 0
        self.level = 1
        self.total_lines = 0
        self.bag = []
        self.current = self._next_piece()
        self.next = self._next_piece()
        self.held = None
        self.hold_used = False
        self.drop_timer = 0
        self.game_over = False
        self.paused = False

    def _next_piece(self):
        if not self.bag:
            self.bag = list(range(len(SHAPES)))
            random.shuffle(self.bag)
        return Piece(self.bag.pop())

    def _lock(self):
        self.board.place(self.current)
        cleared = self.board.clear_lines()
        self.total_lines += cleared
        self.score += SCORES_PER_LINE[cleared] * self.level
        self.level = min(10, 1 + self.total_lines // 10)
        self.current = self.next
        self.next = self._next_piece()
        self.hold_used = False
        if not self.board.valid(self.current.cells()):
            self.game_over = True

    def hold(self):
        if self.hold_used:
            return
        if self.held is None:
            self.held = Piece(self.current.kind)
            self.current = self.next
            self.next = self._next_piece()
        else:
            old_kind = self.held.kind
            self.held = Piece(self.current.kind)
            self.current = Piece(old_kind)
        self.hold_used = True

    def hard_drop(self):
        dy = get_ghost(self.current, self.board)
        self.score += dy * 2
        self.current.y += dy
        self._lock()

    def move(self, dx):
        if self.board.valid(self.current.cells(dx=dx)):
            self.current.x += dx

    def rotate_piece(self):
        new_shape = rotate(self.current.shape)
        # 踢墙检测
        for kick in [0, 1, -1, 2, -2]:
            if self.board.valid(self.current.cells(dx=kick, shape=new_shape)):
                self.current.shape = new_shape
                self.current.x += kick
                return

    def soft_drop(self):
        if self.board.valid(self.current.cells(dy=1)):
            self.current.y += 1
            self.score += 1
        else:
            self._lock()

    def update(self, dt):
        if self.game_over or self.paused:
            return
        speed = LEVEL_SPEEDS[min(self.level - 1, len(LEVEL_SPEEDS) - 1)]
        self.drop_timer += dt
        if self.drop_timer >= speed:
            self.drop_timer = 0
            if self.board.valid(self.current.cells(dy=1)):
                self.current.y += 1
            else:
                self._lock()

    def draw(self):
        self.board.draw(self.screen)

        # 幽灵方块
        dy = get_ghost(self.current, self.board)
        for x, y in self.current.cells(dy=dy):
            if y >= 0:
                draw_block(self.screen, x, y, self.current.color, ghost=True)

        # 当前方块
        for x, y in self.current.cells():
            if y >= 0:
                draw_block(self.screen, x, y, self.current.color)

        draw_sidebar(
            self.screen, self.score, self.level, self.total_lines,
            self.next, self.held,
            self.font_big, self.font_med, self.font_sm
        )

        if self.paused:
            self._overlay("PAUSED  按 P 继续")

        if self.game_over:
            self._overlay("GAME OVER  按 R 重开")

        pygame.display.flip()

    def _overlay(self, text):
        s = pygame.Surface((COLS * BLOCK, HEIGHT), pygame.SRCALPHA)
        s.fill((0, 0, 0, 160))
        self.screen.blit(s, (0, 0))
        t = self.font_big.render(text, True, COLORS["highlight"])
        self.screen.blit(t, (COLS * BLOCK // 2 - t.get_width() // 2,
                              HEIGHT // 2 - t.get_height() // 2))

    def run(self):
        das_timer = 0
        das_delay = 150
        das_interval = 50
        keys_held = {}

        while True:
            dt = self.clock.tick(FPS)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:
                        self.reset()
                    elif not self.game_over:
                        if event.key == pygame.K_p:
                            self.paused = not self.paused
                        elif not self.paused:
                            if event.key == pygame.K_UP:
                                self.rotate_piece()
                            elif event.key == pygame.K_SPACE:
                                self.hard_drop()
                            elif event.key == pygame.K_c:
                                self.hold()
                            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                                dx = -1 if event.key == pygame.K_LEFT else 1
                                self.move(dx)
                                keys_held[event.key] = 0
                            elif event.key == pygame.K_DOWN:
                                keys_held[event.key] = 0

                if event.type == pygame.KEYUP:
                    keys_held.pop(event.key, None)

            # DAS（延迟自动换挡）处理左右连续移动
            if not self.paused and not self.game_over:
                for key in list(keys_held):
                    keys_held[key] += dt
                    if key in (pygame.K_LEFT, pygame.K_RIGHT):
                        if keys_held[key] >= das_delay:
                            elapsed = keys_held[key] - das_delay
                            reps = int(elapsed // das_interval)
                            if reps > 0:
                                dx = -1 if key == pygame.K_LEFT else 1
                                self.move(dx)
                                keys_held[key] -= das_interval
                    elif key == pygame.K_DOWN:
                        if keys_held[key] >= 50:
                            self.soft_drop()
                            keys_held[key] = 0

            self.update(dt)
            self.draw()


if __name__ == "__main__":
    Game().run()
