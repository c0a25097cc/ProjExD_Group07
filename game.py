import os
import sys
import pygame as pg

# カレントディレクトリの設定
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# 定数定義
TILE_SIZE = 40  # 1マスのサイズ（ピクセル）


class Map:
    """
    2次元文字列リストによる地図管理および描画を行うクラス
    各タイルの pg.Surface 取得・適応（設定・変更）に対応
    """
    def __init__(self, grid: list[list[str]]):
        self.grid = grid
        self.tile_dict: dict[str, dict] = {}
        
        # システム初期コードの登録
        self.register_tile_code("#", {"name": "壁", "passable": False, "color": (80, 80, 80)})
        self.register_tile_code("0", {"name": "なし", "passable": True, "color": (230, 230, 230)})
        self.register_tile_code("S", {"name": "スタート", "passable": True, "color": (100, 220, 100)})
        self.register_tile_code("G", {"name": "ゴール", "passable": True, "color": (255, 215, 0)})

    def register_tile_code(self, code: str, tile_info: dict) -> None:
        """新規地図コード（オーバーライド可能）を登録する関数"""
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

    def get_tile(self, x: int, y: int) -> str:
        """特定の番地(x, y)の地図コードを取得する関数"""
        if 0 <= y < len(self.grid) and 0 <= x < len(self.grid[y]):
            return self.grid[y][x]
        return "#"

    def set_tile(self, x: int, y: int, code: str) -> None:
        """指定された番地(x, y)の地図コードを変更する関数"""
        if 0 <= y < len(self.grid) and 0 <= x < len(self.grid[y]):
            self.grid[y][x] = code

    # --- 【新規】 pg.Surface 取得・適応メソッド群 ---

    def get_surface_by_code(self, code: str) -> pg.Surface | None:
        """指定したタイルコードに対応する pg.Surface を取得する関数"""
        info = self.tile_dict.get(code)
        if info:
            return info.get("surface")
        return None

    def get_surface_at(self, x: int, y: int) -> pg.Surface | None:
        """特定の番地(x, y)に配置されているタイルの pg.Surface を取得する関数"""
        code = self.get_tile(x, y)
        return self.get_surface_by_code(code)

    def set_surface_by_code(self, code: str, surface: pg.Surface | str) -> None:
        """指定したタイルコードに新しい pg.Surface（または画像パス）を適応・更新する関数"""
        surf = pg.image.load(surface) if isinstance(surface, str) else surface
        if code in self.tile_dict:
            self.tile_dict[code]["surface"] = surf
        else:
            self.register_tile_code(code, {"img": surf, "passable": True})

    def set_surface_at(self, x: int, y: int, surface: pg.Surface | str, new_code: str | None = None) -> None:
        """特定の番地(x, y)に新しい pg.Surface を直接適応（個別設定）する関数"""
        if new_code is None:
            new_code = f"custom_{x}_{y}"
        self.set_surface_by_code(new_code, surface)
        self.set_tile(x, y, new_code)

    # -----------------------------------------------

    def is_passable(self, x: int, y: int) -> bool:
        """指定番地が通り抜け可能かを判定する"""
        code = self.get_tile(x, y)
        info = self.tile_dict.get(code, {"passable": False})
        return info.get("passable", False)

    def draw(self, screen: pg.Surface) -> None:
        """地図の再描画を行う関数"""
        for y, row in enumerate(self.grid):
            for x, code in enumerate(row):
                info = self.tile_dict.get(code, {"color": (200, 200, 200)})
                rect = pg.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)

                base_color = info.get("color", (230, 230, 230))
                pg.draw.rect(screen, base_color, rect)

                # pg.Surfaceが存在する場合はマス目中央にblit描画
                if "surface" in info:
                    img_surf = info["surface"]
                    img_rect = img_surf.get_rect(center=rect.center)
                    screen.blit(img_surf, img_rect)

                pg.draw.rect(screen, (180, 180, 180), rect, 1)


class Player:
    """プレイヤーの位置座標および pg.Surface 描画を管理するクラス"""
    def __init__(self, init_x: int = 1, init_y: int = 1, img: pg.Surface | str | None = None):
        self.pos: list[int] = [init_x, init_y]
        self.surface: pg.Surface | None = None
        if img:
            self.set_surface(img)

    def get_pos(self) -> list[int]:
        return self.pos

    def set_pos(self, x: int, y: int) -> None:
        self.pos[0] = x
        self.pos[1] = y

    def get_surface(self) -> pg.Surface | None:
        """プレイヤーの現在の pg.Surface を取得する関数"""
        return self.surface

    def set_surface(self, img: pg.Surface | str) -> None:
        """プレイヤーの pg.Surface（または画像パス）を設定・適応する関数"""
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


class EscapeGame:
    """ゲーム全体の管理クラス"""
    def __init__(self, cols: int = 15, rows: int = 7):
        pg.init()
        self.cols = cols
        self.rows = rows
        self.screen = pg.display.set_mode((self.cols * TILE_SIZE, self.rows * TILE_SIZE))
        pg.display.set_caption("暗闇の迷路タワーからの脱出")
        self.clock = pg.time.Clock()
        self.state = "TITLE"

        default_grid = [
            ["#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#"],
            ["#", "S", "0", "0", "#", "0", "0", "0", "0", "0", "0", "0", "0", "G", "#"],
            ["#", "#", "#", "0", "#", "0", "#", "#", "#", "#", "#", "0", "#", "#", "#"],
            ["#", "0", "0", "0", "0", "0", "#", "0", "0", "0", "#", "0", "0", "0", "#"],
            ["#", "0", "#", "#", "#", "#", "#", "0", "#", "0", "#", "#", "#", "0", "#"],
            ["#", "0", "0", "0", "0", "0", "0", "0", "#", "0", "0", "0", "0", "0", "#"],
            ["#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#", "#"],
        ]
        self.game_map = Map(default_grid)
        self.player = Player()
        # こうかとん画像をプレイヤーに適応したい場合は以下のようにセット可能
        # self.player.set_surface("fig/3.png")

        self.font = pg.font.Font(None, 60)
        self.sub_font = pg.font.Font(None, 36)

    def start_game(self) -> None:
        grid = self.game_map.get_map()
        for y, row in enumerate(grid):
            for x, code in enumerate(row):
                if code == "S":
                    self.player.set_pos(x, y)
                    break
        self.state = "PLAYING"

    def get_player_tile_code(self) -> str:
        pos = self.player.get_pos()
        return self.game_map.get_tile(pos[0], pos[1])

    def update(self) -> None:
        if self.state == "PLAYING":
            if self.get_player_tile_code() == "G":
                self.state = "CLEAR"

    def gameover(self) -> None:
        self.state = "GAMEOVER"

    def handle_input(self, event: pg.event.Event) -> None:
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
        self.screen.fill((30, 30, 30))
        width = self.cols * TILE_SIZE
        height = self.rows * TILE_SIZE

        if self.state == "TITLE":
            txt = self.font.render("Escape Maze Game", True, (255, 255, 255))
            sub = self.sub_font.render("Press SPACE to Start", True, (200, 200, 200))
            self.screen.blit(txt, (width // 2 - 200, height // 2 - 50))
            self.screen.blit(sub, (width // 2 - 135, height // 2 + 30))

        elif self.state == "PLAYING":
            self.game_map.draw(self.screen)
            self.player.draw(self.screen)

        elif self.state == "CLEAR":
            txt = self.font.render("GAME CLEAR!", True, (255, 215, 0))
            sub = self.sub_font.render("Press SPACE to Title", True, (200, 200, 200))
            self.screen.blit(txt, (width // 2 - 150, height // 2 - 50))
            self.screen.blit(sub, (width // 2 - 130, height // 2 + 30))

        pg.display.update()

    def run(self) -> None:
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