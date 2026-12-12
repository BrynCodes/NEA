from pygame.constants import SRCALPHA, SYSTEM_CURSOR_ARROW
from pytmx import TiledTileLayer, TiledObjectGroup, load_pygame

from NEA_Characters import Player, GroupData
from NEA_Constants import *
from NEA_Enemies import Enemy
from NEA_HUD import HUD, PlayerInfoBox, InventorySlots
from NEA_Sprites import Group, Tile, CollisionTile, TextSprite

GAMEOVERFONT = py.Font(ASSETSPATH / 'BoldPixels.ttf', 100)
SHOPFONT = py.Font(ASSETSPATH / 'BoldPixels.ttf', 40)



class State:

    def __init__(self, *states):
        self.states = states

    def update(self, win, dt):
        for state in self.states:
            state.update(win, dt)


class StateManager:

    def __init__(self, state):
        self.prevState = None
        self.state = state
        self.setState(state)
        self.states = None

    def getState(self, category='class'):
        if category == 'class':
            if type(self.state) == tuple:
                return State(*[self.states[i] for i in self.state])
            else:
                return State(self.states[self.state])
        else:
            if type(self.state) == tuple:
                return self.state[1]
            return self.state

    def setState(self, state, *args):
        self.prevState = self.state[-1] if type(self.state) == tuple else self.state
        self.state = state

    def setAllStates(self, states: dict):
        self.states = states


class Shop:

    def __init__(self, playerData):
        py.mouse.set_cursor(SYSTEM_CURSOR_ARROW)

        self.allSprites = py.sprite.Group()

        PlayerInfoBox(playerData, self.allSprites)

        InventorySlots(playerData, 'item', (568, CENTER[1]), self.allSprites)
        InventorySlots(playerData, 'gun', (440, CENTER[1]), self.allSprites)
        TextSprite(SHOPFONT, 'GUNS', 'White', (440, 80), False, self.allSprites)
        TextSprite(SHOPFONT, 'ITEMS', 'White', (568, 80), False, self.allSprites)

    def update(self, win, dt):
        win.fill((20, 20, 20))
        py.draw.rect(win, (50, 50, 50), py.Rect(16, 32, 640, 656), border_radius=30)

        self.allSprites.update(dt)
        self.allSprites.draw(win)


class GameState:

    def __init__(self, playerData):

        self.gameOverOpacity = 0
        self.gameOverTextDisplay = False
        self.gameOver = False
        self.allSprites = Group()
        self.walls = py.sprite.Group()
        self.seeables = py.sprite.Group()
        self.unseeables = py.sprite.Group()
        self.groupData = GroupData(self.allSprites, self.walls, self.seeables, self.unseeables, py.sprite.Group(), self)
        self.player = Player(self.groupData, playerData)
        self.hud = HUD(self.player)

        self.gameOverBG = py.Surface(SCREENSIZE, SRCALPHA)
        self.gameOverText = GAMEOVERFONT.render('GAME OVER', False, 'red')
        self.gameOverTextRect = self.gameOverText.get_frect(center=CENTER)

        self.tileMapSetup()

    def tileMapSetup(self):
        path = ASSETSPATH / 'Tilemaps'
        tmx = load_pygame(path / 'room_01_winding_corridor.tmx')

        bgGroup = py.sprite.Group()
        tiles = py.sprite.Group()

        for layer in tmx.layers:

            if isinstance(layer, TiledTileLayer):
                groups = [bgGroup if layer.name == 'Background' else tiles]
                if layer.name == 'Decoration':
                    groups.append(self.unseeables)

                for x, y, surface in layer.tiles():
                    Tile((x * 64, y * 64), surface, *groups)

            elif isinstance(layer, TiledObjectGroup):
                prop = None
                match layer.name:
                    case 'Enemy Locations':
                        self.renderEnemies(layer)
                        break
                    case 'LineOfSight':
                        target = [self.seeables]
                    case 'Deco Objects':
                        target = [self.walls, self.unseeables]  # self.seeables
                        prop = 'Visible'
                    case _:
                        target = [self.walls]

                for obj in layer:
                    if prop == 'Visible':
                        x = round(obj.x)
                        y = round(obj.y)
                        CollisionTile((x, y), obj.image.convert_alpha(), *target)
                    else:
                        Tile((obj.x, obj.y), py.Surface((obj.width, obj.height)), *target,
                             properties='Invisible')

        self.allSprites.addBg(bgGroup)
        self.allSprites.add(tiles, self.walls, self.seeables)

    def renderEnemies(self, layer):
        enemies = {}
        for point in layer:
            if point.properties['ID'] in enemies:
                enemies[point.properties['ID']].addPos((point.x, point.y))
            else:
                enemies[point.properties['ID']] = Enemy(self.groupData, (point.x, point.y))

    def update(self, win, dt):
        win.fill((26, 26, 26))
        self.allSprites.cDraw(win, self.player, dt, not self.gameOver)
        self.hud.update(dt, win)
        if self.gameOverTextDisplay:
            self.gameOverOpacity += dt * 200
            self.gameOverBG.fill((0, 0, 0, min(255, self.gameOverOpacity)))
            self.gameOverBG.blit(self.gameOverText, self.gameOverTextRect)
            win.blit(self.gameOverBG, (0, 0))
