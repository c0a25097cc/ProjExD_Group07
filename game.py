import copy
import os
import sys
import random
import pygame as pg

# カレントディレクトリの設定
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# 定数定義
TILE_SIZE = 40  # 1マスのサイズ（ピクセル）


class Map:
    """
    2次元文字列リストによる地図管理および描画を行うクラス
    グリッドサイズの動的変更・マップの差し替え・pg.Surface対応
    """
    def __init__(self, grid: list[list[str]]):
        self.tile_dict: dict[str, dict] = {}
        
        # システム初期コードの登録
        self.register_tile_code("#", {"name": "壁", "passable": False, "color": (80, 80, 80)})
        self.register_tile_code("0", {"name": "なし", "passable": True, "color": (230, 230, 230)})
        self.register_tile_code("S", {"name": "スタート", "passable": True, "color": (100, 220, 100)})
        self.register_tile_code("G", {"name": "ゴール", "passable": True, "color": (255, 215, 0)})

        # 地図データの設定
        self.set_grid(grid)

    def set_grid(self, grid: list[list[str]]) -> None:
        """
        新しい2次元リストを受け取り、マップデータとグリッドサイズ（縦横マス数）を更新する関数
        """
        self.grid = grid
        self.rows = len(grid)
        self.cols = len(grid[0]) if self.rows > 0 else 0

    def change_size(self, cols: int, rows: int) -> None:
        """
        指定されたマス数（cols, rows）で枠付きの新しい空マップを自動生成して差し替える関数
        """
        cols = max(3, cols)
        rows = max(3, rows)
        new_grid = [["0" for _ in range(cols)] for _ in range(rows)]
        for y in range(rows):
            for x in range(cols):
                if x == 0 or x == cols - 1 or y == 0 or y == rows - 1:
                    new_grid[y][x] = "#"
        new_grid[1][1] = "S"
        new_grid[rows - 2][cols - 2] = "G"
        self.set_grid(new_grid)

    def register_tile_code(self, code: str, tile_info: dict) -> None:
        """新規地図コードを登録する関数"""
        info = tile_info.copy()
        if "img" in info:
            if isinstance(info["img"], str):
                info["surface"] = pg.image.load(info["img"])
            elif isinstance(info["img"], pg.Surface):
                info["surface"] = info["img"]
        self.tile_dict[code] = info

    def get_map(self) -> list[list[str]]:
        """現時点での地図全体（2次元リスト）を返す関数"""
        return self.grid

    def get_size(self) -> tuple[int, int]:
        """現在のマップのグリッドサイズ (横マス数, 縦マス数) を返す関数"""
        return self.cols, self.rows

    def get_tile(self, x: int, y: int) -> str:
        """特定の番地(x, y)の地図コードを取得する関数"""
        if 0 <= y < self.rows and 0 <= x < self.cols:
            return self.grid[y][x]
        return "#"

    def set_tile(self, x: int, y: int, code: str) -> None:
        """指定された番地(x, y)の地図コードを変更する関数"""
        if 0 <= y < self.rows and 0 <= x < self.cols:
            self.grid[y][x] = code

    def get_surface_by_code(self, code: str) -> pg.Surface | None:
        """指定したコードに対応する pg.Surface を取得する関数"""
        info = self.tile_dict.get(code)
        return info.get("surface") if info else None

    def get_surface_at(self, x: int, y: int) -> pg.Surface | None:
        """特定番地(x, y)のタイルの pg.Surface を取得する関数"""
        code = self.get_tile(x, y)
        return self.get_surface_by_code(code)

    def set_surface_by_code(self, code: str, surface: pg.Surface | str) -> None:
        """指定コードに新しい pg.Surface を適応する関数"""
        surf = pg.image.load(surface) if isinstance(surface, str) else surface
        if code in self.tile_dict:
            self.tile_dict[code]["surface"] = surf
        else:
            self.register_tile_code(code, {"img": surf, "passable": True})

    def set_surface_at(self, x: int, y: int, surface: pg.Surface | str, new_code: str | None = None) -> None:
        """特定番地(x, y)の画像だけを個別適応する関数"""
        if new_code is None:
            new_code = f"custom_{x}_{y}"
        self.set_surface_by_code(new_code, surface)
        self.set_tile(x, y, new_code)

    def is_passable(self, x: int, y: int) -> bool:
        """指定番地が通り抜け可能かを判定する"""
        code = self.get_tile(x, y)
        info = self.tile_dict.get(code, {"passable": False})
        return info.get("passable", False)

    def draw(self, screen: pg.Surface) -> None:
        """地図全体の再描画を行う関数"""
        for y, row in enumerate(self.grid):
            for x, code in enumerate(row):
                info = self.tile_dict.get(code, {"color": (200, 200, 200)})
                rect = pg.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)

                base_color = info.get("color", (230, 230, 230))
                pg.draw.rect(screen, base_color, rect)

                if "surface" in info:
                    img_surf = info["surface"]
                    img_rect = img_surf.get_rect(center=rect.center)
                    screen.blit(img_surf, img_rect)

                pg.draw.rect(screen, (180, 180, 180), rect, 1)


class Player:
    """プレイヤーの位置座標および描画を管理するクラス"""
    def __init__(self, init_x: int = 1, init_y: int = 1, img: pg.Surface | str | None = None):
        self.pos: list[int] = [init_x, init_y]
        self.surface: pg.Surface | None = None
        if img:
            self.set_surface(img)

    def get_pos(self) -> list[int]:
        return self.pos

    def set_pos(self, x: int, y: int) -> None:
        """プレイヤーの位置座標を更新する関数"""
        self.pos[0] = x
        self.pos[1] = y

    def get_surface(self) -> pg.Surface | None:
        return self.surface

    def set_surface(self, img: pg.Surface | str) -> None:
        if isinstance(img, str):
            self.surface = pg.image.load(img)
        elif isinstance(img, pg.Surface):
            self.surface = img

    def draw(self, screen: pg.Surface) -> None:
        center_x = self.pos[0] * TILE_SIZE + TILE_SIZE // 2
        center_y = self.pos[1] * TILE_SIZE + TILE_SIZE // 2

        if self.surface:
            rect = self.surface.get_rect(center=(center_x, center_y))
            screen.blit(self.surface, rect)
        else:
            pg.draw.circle(screen, (230, 50, 50), (center_x, center_y), TILE_SIZE // 3)


class Maze:
    """
    迷路に関連したクラス
    """

    def __main__(self):
        pass

    def create_maze(self, maps: list[list[str]]) -> list[list[str]]:
        """
        迷路生成の関数（壁伸ばし法による）
        引数: maps マップのリストを list[list[str]]で受け取る
        戻り値: 生成したマップの list[list[str]]を返す
        """
        map = copy.deepcopy(maps)

        h = len(map)
        w = len(map[0])

        start_p = []
                
        # '#'がある場所を起点の候補にする
        for i in range(0, h, 2):
            for j in range(0, w, 2):
                if map[i][j] == '#':
                    start_p.append((i, j))

        # 候補がある限り繰り返す
        while len(start_p) > 0:
            # ランダムに起点を選択
            i, j = random.choice(start_p)
            
            # 進める方向（2マス先まで空白である方向）を探して方向基準リストに格納
            dt = []
            # 下
            if i + 2 < h:
                if map[i + 1][j] == '0' and map[i + 2][j] == '0':
                    dt.append((1, 0))
            # 上
            if i - 2 >= 0:
                if map[i - 1][j] == '0' and map[i - 2][j] == '0':
                    dt.append((-1, 0))
            # 右
            if j + 2 < w:
                if map[i][j + 1] == '0' and map[i][j + 2] == '0':
                    dt.append((0, 1))
            # 左
            if j - 2 >= 0:
                if map[i][j - 1] == '0' and map[i][j - 2] == '0':
                    dt.append((0, -1))

            # 伸ばせない場合は候補を外す．ランダムで候補を回しなおす
            if len(dt) == 0:
                start_p.remove((i, j))
                continue

            # 方向基準リストからランダムに選定して，２マス分を壁にする
            di, dj = random.choice(dt)
            map[i + di][j + dj] = '#'
            ni = i + di * 2
            nj = j + dj * 2
            map[ni][nj] = '#'

            #移動先に新しい壁が出来たので，その壁を候補にする
            start_p.append((ni, nj))

        return map


class EscapeGame:
    """ゲーム全体の管理および柔軟なマップ切り替え・リセットを統括するクラス"""
    def __init__(self, default_grid: list[list[str]] | None = None):
        pg.init()
        
        if default_grid is None:
            default_grid = [
                ["#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#"],
                ["#", "S", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "#"],
                ["#", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "0", "G", "#"],
                ["#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#"],
            ]

        self.default_grid = default_grid
        self.game_map = Map(default_grid)
        self.player = Player()
        self.font = pg.font.Font(None, 60)
        self.sub_font = pg.font.Font(None, 36)
        self.state = "TITLE"
        self.clock = pg.time.Clock()
        self.cnt = 0

        self.maze = Maze()
        
        # 画面解像度を現在のマップサイズに合わせる
        self.update_screen_size()

    def update_screen_size(self) -> None:
        """マップのグリッドサイズに合わせて Pygame の画面解像度を更新する関数"""
        cols, rows = self.game_map.get_size()
        self.screen = pg.display.set_mode((cols * TILE_SIZE, rows * TILE_SIZE))
        pg.display.set_caption("暗闇の迷路タワーからの脱出")

    def change_map(self, new_grid: list[list[str]]) -> None:
        """
        新しいマップデータ（2次元リスト）を受け取り、マップの更新と画面のリサイズを行う関数
        """
        self.game_map.set_grid(new_grid)
        self.update_screen_size()

    def reset_game(self, new_grid: list[list[str]] | None = None) -> None:
        """
        ゲームの状態を初期化（リセット）する関数
        マップデータを指定した場合は新しいマップへ変更したうえでリセットする
        """
        if new_grid is not None:
            self.change_map(new_grid)
        self.cnt = 0
            
        # スタート位置 (S) を探してプレイヤーを配置
        grid = self.game_map.get_map()
        self.game_map.set_grid(self.maze.create_maze(self.default_grid))
        start_found = False
        for y, row in enumerate(grid):
            for x, code in enumerate(row):
                if code == "S":
                    self.player.set_pos(x, y)
                    start_found = True
                    break
            if start_found:
                break
        
        if not start_found:
            self.player.set_pos(1, 1)

    def start_game(self) -> None:
        """ゲーム開始処理"""
        self.reset_game()
        self.state = "PLAYING"

    def game_over(self) -> None:
        """【復元】ゲームオーバー処理"""
        self.state = "GAMEOVER"

    def game_clear(self) -> None:
        """ゲームクリア処理"""
        self.state = "CLEAR"

    def get_player_tile_code(self) -> str:
        """現在のプレイヤーの足元にあるタイルコードを取得する関数"""
        pos = self.player.get_pos()
        return self.game_map.get_tile(pos[0], pos[1])

    def update(self) -> None:
        """状態更新および判定関数"""
        if self.state == "PLAYING":
            if self.get_player_tile_code() == "G":
                self.game_clear()

    def handle_input(self, event: pg.event.Event) -> None:
        """入力処理"""
        if event.type == pg.KEYDOWN:
            if self.state == "TITLE":
                if event.key == pg.K_SPACE:
                    self.start_game()

            elif self.state == "PLAYING":
                dx, dy = 0, 0
                if event.key in (pg.K_UP, pg.K_w):
                    dy = -1
                elif event.key in (pg.K_DOWN, pg.K_s):
                    dy = 1
                elif event.key in (pg.K_LEFT, pg.K_a):
                    dx = -1
                elif event.key in (pg.K_RIGHT, pg.K_d):
                    dx = 1

                if dx != 0 or dy != 0:
                    pos = self.player.get_pos()
                    nx, ny = pos[0] + dx, pos[1] + dy
                    if self.game_map.is_passable(nx, ny):
                        self.player.set_pos(nx, ny)

            elif self.state in ("GAMEOVER", "CLEAR"):
                if event.key == pg.K_SPACE:
                    self.state = "TITLE"

    def draw(self) -> None:
        """画面描画"""
        self.screen.fill((30, 30, 30))
        cols, rows = self.game_map.get_size()
        width = cols * TILE_SIZE
        height = rows * TILE_SIZE

        if self.state == "TITLE":
            txt = self.font.render("Escape Maze Game", True, (255, 255, 255))
            sub = self.sub_font.render("Press SPACE to Start", True, (200, 200, 200))
            self.screen.blit(txt, (width // 2 - 200, height // 2 - 50))
            self.screen.blit(sub, (width // 2 - 135, height // 2 + 30))
            self.cnt = 0

        elif self.state == "PLAYING":
            self.cnt += 1
            self.game_map.draw(self.screen)
            self.player.draw(self.screen)

        elif self.state == "GAMEOVER":
            txt = self.font.render("GAME OVER", True, (255, 50, 50))
            sub = self.sub_font.render("Press SPACE to Title", True, (200, 200, 200))
            self.screen.blit(txt, (width // 2 - 140, height // 2 - 50))
            self.screen.blit(sub, (width // 2 - 130, height // 2 + 30))

        elif self.state == "CLEAR":
            txt = self.font.render("GAME CLEAR!", True, (255, 215, 0))
            sub = self.sub_font.render("Press SPACE to Title", True, (200, 200, 200))
            self.screen.blit(txt, (width // 2 - 150, height // 2 - 50))
            self.screen.blit(sub, (width // 2 - 130, height // 2 + 30))

        pg.display.update()

    def run(self) -> None:
        """メインループ"""
        while True:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()
                self.handle_input(event)

            self.update()
            self.draw()
            self.clock.tick(30)


if __name__ == "__main__":
    game = EscapeGame()
    game.run()