import pygame
import random
from enum import Enum
from typing import List, Dict, Tuple, Optional, Set

# 常量定义
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 608
GRID_COLS = 12
GRID_ROWS = 7
CELL_SIZE = 64

# 颜色定义
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
DARK_GRAY = (64, 64, 64)
BROWN = (139, 69, 19)
GOLD = (255, 215, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
PURPLE = (128, 0, 128)
ORANGE = (255, 165, 0)
CYAN = (0, 255, 255)

# 方向定义
class Direction(Enum):
    UP = 0
    RIGHT = 1
    DOWN = 2
    LEFT = 3

# 方向偏移
DIRECTION_OFFSET = {
    Direction.UP: (0, -1),
    Direction.RIGHT: (1, 0),
    Direction.DOWN: (0, 1),
    Direction.LEFT: (-1, 0)
}

# 相反方向
OPPOSITE_DIRECTION = {
    Direction.UP: Direction.DOWN,
    Direction.RIGHT: Direction.LEFT,
    Direction.DOWN: Direction.UP,
    Direction.LEFT: Direction.RIGHT
}

# 牌类型
class CardType(Enum):
    PATH = "path"
    BLOCK = "block"
    BOMB = "bomb"
    TREASURE_HUNT = "treasure_hunt"

# 通路牌形状
class PathShape(Enum):
    STRAIGHT_H = "straight_h"  # 横向一字
    STRAIGHT_V = "straight_v"  # 纵向一字
    T_UP = "t_up"              # T字向上
    T_RIGHT = "t_right"        # T字向右
    T_DOWN = "t_down"          # T字向下
    T_LEFT = "t_left"          # T字向左
    CROSS = "cross"            # 十字

# 形状对应的方向
SHAPE_DIRECTIONS = {
    PathShape.STRAIGHT_H: {Direction.LEFT, Direction.RIGHT},
    PathShape.STRAIGHT_V: {Direction.UP, Direction.DOWN},
    PathShape.T_UP: {Direction.UP, Direction.LEFT, Direction.RIGHT},
    PathShape.T_RIGHT: {Direction.RIGHT, Direction.UP, Direction.DOWN},
    PathShape.T_DOWN: {Direction.DOWN, Direction.LEFT, Direction.RIGHT},
    PathShape.T_LEFT: {Direction.LEFT, Direction.UP, Direction.DOWN},
    PathShape.CROSS: {Direction.UP, Direction.RIGHT, Direction.DOWN, Direction.LEFT}
}

# 身份类型
class Role(Enum):
    MINER = "miner"
    IMPOSTER = "imposter"

# 格子状态
class CellState(Enum):
    EMPTY = "empty"
    START = "start"
    QUESTION = "question"
    TREASURE = "treasure"
    PATH = "path"
    BLOCK = "block"

# 牌类
class Card:
    def __init__(self, card_type: CardType, path_shape: Optional[PathShape] = None):
        self.card_type = card_type
        self.path_shape = path_shape
        self.is_block = card_type == CardType.BLOCK
    
    def get_directions(self) -> Set[Direction]:
        if self.path_shape and self.path_shape in SHAPE_DIRECTIONS:
            return SHAPE_DIRECTIONS[self.path_shape]
        return set()
    
    def rotate(self, times: int = 1):
        if self.path_shape:
            for _ in range(times % 4):
                self.path_shape = self._rotate_shape(self.path_shape)
    
    def _rotate_shape(self, shape: PathShape) -> PathShape:
        rotation_map = {
            PathShape.STRAIGHT_H: PathShape.STRAIGHT_V,
            PathShape.STRAIGHT_V: PathShape.STRAIGHT_H,
            PathShape.T_UP: PathShape.T_RIGHT,
            PathShape.T_RIGHT: PathShape.T_DOWN,
            PathShape.T_DOWN: PathShape.T_LEFT,
            PathShape.T_LEFT: PathShape.T_UP,
            PathShape.CROSS: PathShape.CROSS
        }
        return rotation_map[shape]
    
    def __str__(self):
        if self.card_type == CardType.BOMB:
            return "炸弹"
        elif self.card_type == CardType.TREASURE_HUNT:
            return "寻宝"
        else:
            block_str = "堵路" if self.is_block else "通路"
            shape_names = {
                PathShape.STRAIGHT_H: "横向一字",
                PathShape.STRAIGHT_V: "纵向一字",
                PathShape.T_UP: "T字向上",
                PathShape.T_RIGHT: "T字向右",
                PathShape.T_DOWN: "T字向下",
                PathShape.T_LEFT: "T字向左",
                PathShape.CROSS: "十字"
            }
            return f"{block_str}-{shape_names.get(self.path_shape, '未知')}"

# 格子类
class Cell:
    def __init__(self, col: int, row: int):
        self.col = col
        self.row = row
        self.state = CellState.EMPTY
        self.card: Optional[Card] = None
        self.is_treasure = False
        self.is_revealed = False
        self.connected_directions: Set[Direction] = set()
        self.visual_directions: Set[Direction] = set()
    
    def place_card(self, card: Card):
        self.card = card
        self.visual_directions = card.get_directions().copy()
        if card.card_type == CardType.PATH:
            self.state = CellState.PATH
            self.connected_directions = card.get_directions().copy()
        elif card.card_type == CardType.BLOCK:
            self.state = CellState.BLOCK
            self.connected_directions = set()
    
    def remove_card(self):
        self.card = None
        self.state = CellState.EMPTY
        self.connected_directions = set()
        self.visual_directions = set()

# 玩家类
class Player:
    def __init__(self, player_id: int, name: str):
        self.player_id = player_id
        self.name = name
        self.role: Optional[Role] = None
        self.hand: List[Card] = []
        self.selected_card_index: Optional[int] = None
        self.knows_treasure_positions: Set[Tuple[int, int]] = set()
    
    def add_card(self, card: Card):
        self.hand.append(card)
    
    def remove_card(self, index: int) -> Card:
        return self.hand.pop(index)
    
    def get_card(self, index: int) -> Optional[Card]:
        if 0 <= index < len(self.hand):
            return self.hand[index]
        return None
    
    def hand_count(self) -> int:
        return len(self.hand)

# 游戏类
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("挖宝铺路游戏")
        self.clock = pygame.time.Clock()
        try:
            self.font = pygame.font.SysFont("microsoftyahei", 24)
            self.large_font = pygame.font.SysFont("microsoftyahei", 36)
        except:
            try:
                self.font = pygame.font.SysFont("simsun", 24)
                self.large_font = pygame.font.SysFont("simsun", 36)
            except:
                self.font = pygame.font.Font(None, 24)
                self.large_font = pygame.font.Font(None, 36)
        
        self.reset_game()
    
    def reset_game(self):
        # 创建棋盘
        self.grid: List[List[Cell]] = []
        for row in range(GRID_ROWS):
            row_cells = []
            for col in range(GRID_COLS):
                cell = Cell(col, row)
                row_cells.append(cell)
            self.grid.append(row_cells)
        
        # 设置起点 (第一列第四行，索引从0开始)
        start_cell = self.grid[3][0]
        start_cell.state = CellState.START
        start_cell.connected_directions = {Direction.RIGHT}
        start_cell.visual_directions = {Direction.RIGHT}
        
        # 设置问号牌 (最后一列的第1、4、7行，索引从0开始是0,3,6)
        question_positions = [(11, 0), (11, 3), (11, 6)]
        treasure_pos = random.choice(question_positions)
        
        for col, row in question_positions:
            cell = self.grid[row][col]
            cell.state = CellState.QUESTION
            if (col, row) == treasure_pos:
                cell.is_treasure = True
        
        # 创建牌堆
        self.deck: List[Card] = self._create_deck()
        random.shuffle(self.deck)
        
        # 创建玩家
        self.players: List[Player] = [
            Player(0, "玩家1"),
            Player(1, "玩家2"),
            Player(2, "玩家3")
        ]
        
        # 分配身份
        imposter_index = random.randint(0, 2)
        for i, player in enumerate(self.players):
            if i == imposter_index:
                player.role = Role.IMPOSTER
            else:
                player.role = Role.MINER
        
        # 初始发牌 (每人5张)
        for _ in range(5):
            for player in self.players:
                if self.deck:
                    player.add_card(self.deck.pop())
        
        # 游戏状态
        self.current_player_index = 0
        self.game_over = False
        self.winner: Optional[Role] = None
        self.phase = "select_card"  # select_card, place_card, use_bomb, use_treasure_hunt, select_target
        self.selected_card: Optional[Card] = None
        self.selected_card_index: Optional[int] = None
        self.rotation_count = 0
        self.message = ""
        self.hovered_cell: Optional[Tuple[int, int]] = None
        self.show_id_confirmation = True
        self.id_confirmation_player = 0
    
    def _create_deck(self) -> List[Card]:
        deck = []
        
        # 通路牌：各6张
        path_shapes = [
            PathShape.STRAIGHT_H,
            PathShape.STRAIGHT_V,
            PathShape.T_UP,
            PathShape.T_RIGHT,
            PathShape.T_DOWN,
            PathShape.T_LEFT,
            PathShape.CROSS
        ]
        
        for shape in path_shapes:
            for _ in range(6):
                deck.append(Card(CardType.PATH, shape))
        
        # 堵路牌：各3张
        for shape in path_shapes:
            for _ in range(3):
                deck.append(Card(CardType.BLOCK, shape))
        
        # 炸弹：3张
        for _ in range(3):
            deck.append(Card(CardType.BOMB))
        
        # 寻宝：3张
        for _ in range(3):
            deck.append(Card(CardType.TREASURE_HUNT))
        
        return deck
    
    def get_current_player(self) -> Player:
        return self.players[self.current_player_index]
    
    def can_place_card(self, cell: Cell, card: Card) -> bool:
        if cell.state not in [CellState.EMPTY]:
            return False
        
        if card.card_type in [CardType.BOMB, CardType.TREASURE_HUNT]:
            return False
        
        # 检查是否与相邻格子相连通
        card_directions = card.get_directions()
        has_connection = False
        all_directions_valid = True
        
        for direction in Direction:
            offset = DIRECTION_OFFSET[direction]
            adj_col = cell.col + offset[0]
            adj_row = cell.row + offset[1]
            
            # 检查当前牌是否有这个方向
            card_has_this_direction = direction in card_directions
            
            # 检查相邻格子是否存在
            adj_exists = (0 <= adj_col < GRID_COLS and 0 <= adj_row < GRID_ROWS)
            
            if adj_exists:
                adj_cell = self.grid[adj_row][adj_col]
                
                # 检查相邻格子是否有相反方向的视觉通路（用于放置规则检查）
                adj_has_opposite_visual = OPPOSITE_DIRECTION[direction] in adj_cell.visual_directions
                
                if card_has_this_direction:
                    # 当前牌有这个方向
                    # 检查相邻格子的情况
                    if adj_has_opposite_visual:
                        # 相邻格子有相反方向的视觉通路，可以连接
                        has_connection = True
                    else:
                        # 相邻格子没有相反方向的视觉通路
                        # 检查相邻格子是否是空的、起点、或问号牌
                        # 空的、起点、问号牌都可以视为"空地"
                        if adj_cell.state in [CellState.EMPTY, CellState.START, CellState.QUESTION]:
                            # 但起点和问号牌可能有自己的方向
                            # 实际上，只要相邻格子没有相反方向的阻碍，就是可以的
                            pass
                        else:
                            # 相邻格子有牌但没有相反方向的视觉通路
                            # 这种情况需要进一步判断
                            # 如果相邻格子有牌，且当前牌有这个方向，但相邻格子没有相反方向
                            # 这是允许的（相当于朝向空地）
                            pass
                else:
                    # 当前牌没有这个方向
                    # 检查相邻格子是否有相反方向的视觉通路
                    if adj_has_opposite_visual:
                        # 相邻格子有相反方向的视觉通路，但当前牌没有这个方向
                        # 这是不允许的，因为会断开通路
                        all_directions_valid = False
            else:
                # 超出边界，视为空地
                pass
        
        # 需要至少有一个连接，且所有方向都有效
        return has_connection and all_directions_valid
    
    def place_card(self, cell: Cell, card: Card):
        cell.place_card(card)
        self._check_win_condition()
    
    def use_bomb(self, cell: Cell) -> bool:
        if cell.card and cell.state in [CellState.PATH, CellState.BLOCK]:
            cell.remove_card()
            return True
        return False
    
    def use_treasure_hunt(self, cell: Cell, player: Player) -> bool:
        if cell.state == CellState.QUESTION:
            player.knows_treasure_positions.add((cell.col, cell.row))
            return True
        return False
    
    def draw_card(self, player: Player):
        if self.deck:
            player.add_card(self.deck.pop())
    
    def next_turn(self):
        self.current_player_index = (self.current_player_index + 1) % 3
        self.phase = "select_card"
        self.selected_card = None
        self.selected_card_index = None
        self.rotation_count = 0
        self.message = f"{self.get_current_player().name}的回合"
    
    def _check_win_condition(self):
        # 检查是否有从起点到宝藏的路径
        start_cell = self.grid[3][0]
        visited = set()
        queue = [(start_cell, [])]
        
        while queue:
            cell, path = queue.pop(0)
            cell_key = (cell.col, cell.row)
            
            if cell_key in visited:
                continue
            visited.add(cell_key)
            
            # 检查是否到达宝藏位置
            if cell.state == CellState.QUESTION and cell.is_treasure:
                self.game_over = True
                self.winner = Role.MINER
                self.message = "矿工获胜！找到了宝藏！"
                cell.is_revealed = True
                return
            
            # 检查相邻格子
            for direction in cell.connected_directions:
                offset = DIRECTION_OFFSET[direction]
                adj_col = cell.col + offset[0]
                adj_row = cell.row + offset[1]
                
                if 0 <= adj_col < GRID_COLS and 0 <= adj_row < GRID_ROWS:
                    adj_cell = self.grid[adj_row][adj_col]
                    
                    # 检查相邻格子是否有相反方向的连通
                    if OPPOSITE_DIRECTION[direction] in adj_cell.connected_directions:
                        if (adj_col, adj_row) not in visited:
                            queue.append((adj_cell, path + [(adj_col, adj_row)]))
                    
                    # 检查问号牌
                    if adj_cell.state == CellState.QUESTION:
                        # 如果是问号牌，检查是否可以到达
                        # 问号牌默认所有方向都是连通的
                        if (adj_col, adj_row) not in visited:
                            queue.append((adj_cell, path + [(adj_col, adj_row)]))
    
    def _check_draw_condition(self) -> bool:
        # 检查牌堆是否为空且所有玩家都没有牌
        if len(self.deck) == 0:
            all_hands_empty = all(len(p.hand) == 0 for p in self.players)
            if all_hands_empty:
                self.game_over = True
                self.winner = Role.IMPOSTER
                self.message = "内鬼获胜！所有牌都用完了！"
                return True
        return False
    
    def get_valid_placements(self, card: Card) -> List[Tuple[int, int]]:
        valid = []
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                cell = self.grid[row][col]
                if self.can_place_card(cell, card):
                    valid.append((col, row))
        return valid
    
    def get_valid_bomb_targets(self) -> List[Tuple[int, int]]:
        valid = []
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                cell = self.grid[row][col]
                if cell.card and cell.state in [CellState.PATH, CellState.BLOCK]:
                    valid.append((col, row))
        return valid
    
    def get_valid_treasure_hunt_targets(self) -> List[Tuple[int, int]]:
        valid = []
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                cell = self.grid[row][col]
                if cell.state == CellState.QUESTION and not cell.is_revealed:
                    valid.append((col, row))
        return valid
    
    # 绘制相关方法
    def draw_cell(self, cell: Cell, x: int, y: int, is_hovered: bool = False):
        rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)
        
        # 背景颜色
        if cell.state == CellState.START:
            pygame.draw.rect(self.screen, GREEN, rect)
        elif cell.state == CellState.QUESTION:
            if cell.is_revealed:
                if cell.is_treasure:
                    pygame.draw.rect(self.screen, GOLD, rect)
                else:
                    pygame.draw.rect(self.screen, GRAY, rect)
            else:
                pygame.draw.rect(self.screen, YELLOW, rect)
        elif cell.state == CellState.PATH:
            pygame.draw.rect(self.screen, BROWN, rect)
        elif cell.state == CellState.BLOCK:
            pygame.draw.rect(self.screen, RED, rect)
        else:
            pygame.draw.rect(self.screen, LIGHT_GRAY, rect)
        
        # 边框
        border_color = BLUE if is_hovered else BLACK
        pygame.draw.rect(self.screen, border_color, rect, 2)
        
        # 绘制路径
        if cell.state == CellState.START:
            # 起点只有向右的通路
            self._draw_path_directions(rect, {Direction.RIGHT}, GREEN)
        elif cell.state == CellState.PATH and cell.card:
            self._draw_path_directions(rect, cell.card.get_directions(), BROWN)
        elif cell.state == CellState.BLOCK and cell.card:
            # 堵路牌显示方向但中心是红的
            self._draw_blocked_path(rect, cell.card.get_directions())
        
        # 绘制文字
        if cell.state == CellState.START:
            text = self.font.render("起点", True, BLACK)
            text_rect = text.get_rect(center=rect.center)
            self.screen.blit(text, text_rect)
        elif cell.state == CellState.QUESTION:
            if cell.is_revealed:
                if cell.is_treasure:
                    text = self.font.render("宝藏", True, BLACK)
                else:
                    text = self.font.render("空地", True, BLACK)
            else:
                text = self.font.render("?", True, BLACK)
            text_rect = text.get_rect(center=rect.center)
            self.screen.blit(text, text_rect)
    
    def _draw_path_directions(self, rect: pygame.Rect, directions: Set[Direction], bg_color):
        center_x = rect.centerx
        center_y = rect.centery
        
        # 绘制中心圆点
        pygame.draw.circle(self.screen, GOLD, (center_x, center_y), 8)
        
        # 绘制通路
        path_width = 12
        for direction in directions:
            if direction == Direction.UP:
                pygame.draw.rect(self.screen, GOLD, 
                               (center_x - path_width//2, rect.top, path_width, center_y - rect.top))
            elif direction == Direction.RIGHT:
                pygame.draw.rect(self.screen, GOLD,
                               (center_x, center_y - path_width//2, rect.right - center_x, path_width))
            elif direction == Direction.DOWN:
                pygame.draw.rect(self.screen, GOLD,
                               (center_x - path_width//2, center_y, path_width, rect.bottom - center_y))
            elif direction == Direction.LEFT:
                pygame.draw.rect(self.screen, GOLD,
                               (rect.left, center_y - path_width//2, center_x - rect.left, path_width))
    
    def _draw_blocked_path(self, rect: pygame.Rect, directions: Set[Direction]):
        center_x = rect.centerx
        center_y = rect.centery
        
        # 绘制通路到边缘的路径（和通路牌一样），用灰色
        path_width = 12
        for direction in directions:
            if direction == Direction.UP:
                pygame.draw.rect(self.screen, GRAY, 
                               (center_x - path_width//2, rect.top, path_width, center_y - rect.top))
            elif direction == Direction.RIGHT:
                pygame.draw.rect(self.screen, GRAY,
                               (center_x, center_y - path_width//2, rect.right - center_x, path_width))
            elif direction == Direction.DOWN:
                pygame.draw.rect(self.screen, GRAY,
                               (center_x - path_width//2, center_y, path_width, rect.bottom - center_y))
            elif direction == Direction.LEFT:
                pygame.draw.rect(self.screen, GRAY,
                               (rect.left, center_y - path_width//2, center_x - rect.left, path_width))
        
        # 中心画红色的X表示堵死
        pygame.draw.line(self.screen, RED, 
                        (center_x - 10, center_y - 10), 
                        (center_x + 10, center_y + 10), 4)
        pygame.draw.line(self.screen, RED, 
                        (center_x + 10, center_y - 10), 
                        (center_x - 10, center_y + 10), 4)
        pygame.draw.circle(self.screen, BLACK, (center_x, center_y), 10, 2)
    
    def draw_card_preview(self, card: Card, x: int, y: int, size: int = 60):
        rect = pygame.Rect(x, y, size, size)
        
        if card.card_type == CardType.BOMB:
            pygame.draw.rect(self.screen, ORANGE, rect)
            pygame.draw.rect(self.screen, BLACK, rect, 2)
            text = self.font.render("炸弹", True, BLACK)
            text_rect = text.get_rect(center=rect.center)
            self.screen.blit(text, text_rect)
        elif card.card_type == CardType.TREASURE_HUNT:
            pygame.draw.rect(self.screen, PURPLE, rect)
            pygame.draw.rect(self.screen, BLACK, rect, 2)
            text = self.font.render("寻宝", True, WHITE)
            text_rect = text.get_rect(center=rect.center)
            self.screen.blit(text, text_rect)
        else:
            # 通路牌或堵路牌
            bg_color = GRAY if card.is_block else BROWN
            pygame.draw.rect(self.screen, bg_color, rect)
            pygame.draw.rect(self.screen, BLACK, rect, 2)
            
            # 绘制路径预览（使用更适合小尺寸的绘制方式）
            if card.get_directions():
                # 直接在完整尺寸上绘制，不缩小
                center_x = rect.centerx
                center_y = rect.centery
                directions = card.get_directions()
                
                if card.is_block:
                    # 堵路牌：用明显的颜色绘制路径到边缘，然后中心画X
                    path_width = 10
                    # 使用更明显的颜色（深灰色）绘制路径
                    for direction in directions:
                        if direction == Direction.UP:
                            pygame.draw.rect(self.screen, DARK_GRAY, 
                                           (center_x - path_width//2, rect.top + 2, path_width, center_y - rect.top - 2))
                        elif direction == Direction.RIGHT:
                            pygame.draw.rect(self.screen, DARK_GRAY,
                                           (center_x, center_y - path_width//2, rect.right - center_x - 2, path_width))
                        elif direction == Direction.DOWN:
                            pygame.draw.rect(self.screen, DARK_GRAY,
                                           (center_x - path_width//2, center_y, path_width, rect.bottom - center_y - 2))
                        elif direction == Direction.LEFT:
                            pygame.draw.rect(self.screen, DARK_GRAY,
                                           (rect.left + 2, center_y - path_width//2, center_x - rect.left - 2, path_width))
                    
                    # 中心画红色的X表示堵死（小一点）
                    pygame.draw.line(self.screen, RED, 
                                    (center_x - 8, center_y - 8), 
                                    (center_x + 8, center_y + 8), 3)
                    pygame.draw.line(self.screen, RED, 
                                    (center_x + 8, center_y - 8), 
                                    (center_x - 8, center_y + 8), 3)
                    pygame.draw.circle(self.screen, BLACK, (center_x, center_y), 8, 2)
                else:
                    # 通路牌：用金色绘制路径
                    path_width = 10
                    # 绘制中心圆点
                    pygame.draw.circle(self.screen, GOLD, (center_x, center_y), 6)
                    
                    # 绘制通路到边缘
                    for direction in directions:
                        if direction == Direction.UP:
                            pygame.draw.rect(self.screen, GOLD, 
                                           (center_x - path_width//2, rect.top + 2, path_width, center_y - rect.top - 2))
                        elif direction == Direction.RIGHT:
                            pygame.draw.rect(self.screen, GOLD,
                                           (center_x, center_y - path_width//2, rect.right - center_x - 2, path_width))
                        elif direction == Direction.DOWN:
                            pygame.draw.rect(self.screen, GOLD,
                                           (center_x - path_width//2, center_y, path_width, rect.bottom - center_y - 2))
                        elif direction == Direction.LEFT:
                            pygame.draw.rect(self.screen, GOLD,
                                           (rect.left + 2, center_y - path_width//2, center_x - rect.left - 2, path_width))
    
    def draw_board(self):
        board_x = (WINDOW_WIDTH - GRID_COLS * CELL_SIZE) // 2
        board_y = 50
        
        for row in range(GRID_ROWS):
            for col in range(GRID_COLS):
                cell = self.grid[row][col]
                x = board_x + col * CELL_SIZE
                y = board_y + row * CELL_SIZE
                is_hovered = (self.hovered_cell == (col, row))
                self.draw_cell(cell, x, y, is_hovered)
    
    def draw_player_info(self):
        # 绘制当前玩家信息
        current_player = self.get_current_player()
        info_text = f"当前回合: {current_player.name}"
        if current_player.role:
            role_text = f"身份: {'内鬼' if current_player.role == Role.IMPOSTER else '矿工'}"
        else:
            role_text = "身份: 未知"
        
        info_surface = self.large_font.render(info_text, True, BLACK)
        role_surface = self.font.render(role_text, True, BLACK)
        
        self.screen.blit(info_surface, (10, 10))
        self.screen.blit(role_surface, (10, 45))
        
        # 绘制牌堆信息
        deck_text = f"牌堆剩余: {len(self.deck)} 张"
        deck_surface = self.font.render(deck_text, True, BLACK)
        self.screen.blit(deck_surface, (WINDOW_WIDTH - 150, 10))
        
        # 绘制消息
        if self.message:
            msg_surface = self.large_font.render(self.message, True, RED if self.game_over else BLUE)
            msg_rect = msg_surface.get_rect(centerx=WINDOW_WIDTH//2, y=10)
            self.screen.blit(msg_surface, msg_rect)
    
    def draw_hand(self):
        player = self.get_current_player()
        hand_count = player.hand_count()
        
        if hand_count == 0:
            return
        
        # 手牌区域在底部
        card_width = 60
        card_height = 60
        spacing = 10
        total_width = hand_count * card_width + (hand_count - 1) * spacing
        start_x = (WINDOW_WIDTH - total_width) // 2
        start_y = WINDOW_HEIGHT - card_height - 20
        
        for i, card in enumerate(player.hand):
            x = start_x + i * (card_width + spacing)
            y = start_y
            
            # 高亮选中的牌
            if self.selected_card_index == i:
                pygame.draw.rect(self.screen, CYAN, (x-3, y-3, card_width+6, card_height+6), 3)
            
            self.draw_card_preview(card, x, y, card_width)
            
            # 绘制牌的索引
            index_text = self.font.render(str(i+1), True, BLACK)
            self.screen.blit(index_text, (x + 2, y + 2))
    
    def draw_phase_info(self):
        phase_texts = {
            "select_card": "请选择要打出的牌 (点击手牌或按数字键)",
            "place_card": "请选择放置位置 (点击棋盘，R键旋转)",
            "use_bomb": "请选择要炸毁的牌",
            "use_treasure_hunt": "请选择要查看的问号牌",
            "select_target": "请选择目标"
        }
        
        text = phase_texts.get(self.phase, "")
        if text:
            surface = self.font.render(text, True, BLACK)
            self.screen.blit(surface, (10, WINDOW_HEIGHT - 100))
        
        # 显示选中的牌预览
        if self.selected_card:
            preview_x = WINDOW_WIDTH - 80
            preview_y = WINDOW_HEIGHT - 100
            self.draw_card_preview(self.selected_card, preview_x, preview_y, 60)
    
    def draw_id_confirmation(self):
        if not self.show_id_confirmation:
            return
        
        player = self.players[self.id_confirmation_player]
        
        # 绘制半透明背景
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        overlay.set_alpha(200)
        overlay.fill(WHITE)
        self.screen.blit(overlay, (0, 0))
        
        # 绘制确认信息
        title = self.large_font.render(f"请 {player.name} 查看身份", True, BLACK)
        title_rect = title.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 - 80))
        self.screen.blit(title, title_rect)
        
        role_text = f"你的身份是: {'内鬼' if player.role == Role.IMPOSTER else '矿工'}"
        role = self.large_font.render(role_text, True, RED if player.role == Role.IMPOSTER else GREEN)
        role_rect = role.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2))
        self.screen.blit(role, role_rect)
        
        if player.role == Role.IMPOSTER:
            hint = self.font.render("你的目标: 阻止矿工找到宝藏", True, BLACK)
        else:
            hint = self.font.render("你的目标: 找到通往宝藏的路径", True, BLACK)
        hint_rect = hint.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 + 40))
        self.screen.blit(hint, hint_rect)
        
        instruction = self.font.render("点击屏幕或按空格键继续", True, BLUE)
        instruction_rect = instruction.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 + 80))
        self.screen.blit(instruction, instruction_rect)
    
    def handle_event(self, event):
        if self.show_id_confirmation:
            if event.type == pygame.MOUSEBUTTONDOWN or event.type == pygame.KEYDOWN:
                self.id_confirmation_player += 1
                if self.id_confirmation_player >= 3:
                    self.show_id_confirmation = False
                    self.message = f"{self.get_current_player().name}的回合"
            return
        
        if self.game_over:
            if event.type == pygame.MOUSEBUTTONDOWN or event.type == pygame.KEYDOWN:
                self.reset_game()
            return
        
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.handle_click(event.pos)
        elif event.type == pygame.KEYDOWN:
            self.handle_key(event.key)
        elif event.type == pygame.MOUSEMOTION:
            self.handle_mouse_motion(event.pos)
    
    def handle_click(self, pos):
        player = self.get_current_player()
        
        # 检查是否点击了手牌（任何阶段都可以点击手牌切换选择）
        hand_count = player.hand_count()
        if hand_count > 0:
            card_width = 60
            card_height = 60
            spacing = 10
            total_width = hand_count * card_width + (hand_count - 1) * spacing
            start_x = (WINDOW_WIDTH - total_width) // 2
            start_y = WINDOW_HEIGHT - card_height - 20
            
            for i in range(hand_count):
                x = start_x + i * (card_width + spacing)
                y = start_y
                rect = pygame.Rect(x, y, card_width, card_height)
                
                if rect.collidepoint(pos):
                    # 如果点击的是已选中的牌，则取消选择
                    if self.selected_card_index == i:
                        self.phase = "select_card"
                        self.selected_card = None
                        self.selected_card_index = None
                        self.rotation_count = 0
                    else:
                        # 否则选择新的牌
                        self.select_card(i)
                    return
        
        # 检查是否点击了棋盘
        board_x = (WINDOW_WIDTH - GRID_COLS * CELL_SIZE) // 2
        board_y = 50
        
        if pos[1] >= board_y and pos[1] < board_y + GRID_ROWS * CELL_SIZE:
            col = (pos[0] - board_x) // CELL_SIZE
            row = (pos[1] - board_y) // CELL_SIZE
            
            if 0 <= col < GRID_COLS and 0 <= row < GRID_ROWS:
                self.handle_board_click(col, row)
    
    def handle_board_click(self, col: int, row: int):
        cell = self.grid[row][col]
        player = self.get_current_player()
        
        if self.phase == "place_card" and self.selected_card:
            if self.can_place_card(cell, self.selected_card):
                self.place_card(cell, self.selected_card)
                player.remove_card(self.selected_card_index)
                self._check_draw_condition()
                if not self.game_over:
                    self.next_turn()
        
        elif self.phase == "use_bomb" and self.selected_card:
            if cell.card and cell.state in [CellState.PATH, CellState.BLOCK]:
                if self.use_bomb(cell):
                    player.remove_card(self.selected_card_index)
                    self.next_turn()
        
        elif self.phase == "use_treasure_hunt" and self.selected_card:
            if cell.state == CellState.QUESTION:
                if self.use_treasure_hunt(cell, player):
                    player.remove_card(self.selected_card_index)
                    # 显示结果
                    if cell.is_treasure:
                        self.message = f"{player.name} 发现这里是宝藏！"
                    else:
                        self.message = f"{player.name} 发现这里是空地！"
                    self.next_turn()
    
    def handle_key(self, key):
        player = self.get_current_player()
        
        # 数字键在任何阶段都可以切换选择手牌
        if pygame.K_1 <= key <= pygame.K_9:
            card_index = key - pygame.K_1
            if card_index < player.hand_count():
                # 如果点击的是已选中的牌，则取消选择
                if self.selected_card_index == card_index:
                    self.phase = "select_card"
                    self.selected_card = None
                    self.selected_card_index = None
                    self.rotation_count = 0
                else:
                    self.select_card(card_index)
            return
        
        if self.phase == "select_card":
            # 跳过回合
            if key == pygame.K_SPACE:
                if self.deck:
                    self.draw_card(player)
                    self.message = f"{player.name} 跳过并抽了一张牌"
                else:
                    self.message = f"{player.name} 跳过回合"
                self._check_draw_condition()
                if not self.game_over:
                    self.next_turn()
        
        elif self.phase == "place_card":
            # R键旋转牌
            if key == pygame.K_r and self.selected_card:
                self.selected_card.rotate(1)
                self.rotation_count = (self.rotation_count + 1) % 4
            
            # ESC取消选择
            if key == pygame.K_ESCAPE:
                self.phase = "select_card"
                self.selected_card = None
                self.selected_card_index = None
                self.rotation_count = 0
        
        elif self.phase in ["use_bomb", "use_treasure_hunt"]:
            # ESC取消选择
            if key == pygame.K_ESCAPE:
                self.phase = "select_card"
                self.selected_card = None
                self.selected_card_index = None
    
    def handle_mouse_motion(self, pos):
        # 更新悬停的格子
        board_x = (WINDOW_WIDTH - GRID_COLS * CELL_SIZE) // 2
        board_y = 50
        
        if pos[1] >= board_y and pos[1] < board_y + GRID_ROWS * CELL_SIZE:
            col = (pos[0] - board_x) // CELL_SIZE
            row = (pos[1] - board_y) // CELL_SIZE
            
            if 0 <= col < GRID_COLS and 0 <= row < GRID_ROWS:
                self.hovered_cell = (col, row)
            else:
                self.hovered_cell = None
        else:
            self.hovered_cell = None
    
    def select_card(self, index: int):
        player = self.get_current_player()
        card = player.get_card(index)
        
        if card:
            self.selected_card_index = index
            self.selected_card = card
            
            if card.card_type == CardType.BOMB:
                self.phase = "use_bomb"
            elif card.card_type == CardType.TREASURE_HUNT:
                self.phase = "use_treasure_hunt"
            else:
                self.phase = "place_card"
                # 重置旋转
                self.rotation_count = 0
    
    def draw(self):
        self.screen.fill(WHITE)
        
        self.draw_board()
        self.draw_player_info()
        self.draw_hand()
        self.draw_phase_info()
        
        if self.show_id_confirmation:
            self.draw_id_confirmation()
        
        pygame.display.flip()
    
    def run(self):
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                else:
                    self.handle_event(event)
            
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()

# 启动游戏
if __name__ == "__main__":
    game = Game()
    game.run()
