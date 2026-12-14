from os import listdir
from random import shuffle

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

    def __init__(self, state, playerData, game):
        self.stateClass = None
        self.state = state
        self.states = None
        self.playerData = playerData
        self.game = game

    def getState(self):
        return self.stateClass

    def setState(self, state):
        self.state = state
        self.stateClass = self.states[self.state](self.playerData, self.game)

    def setAllStates(self, states: dict):
        self.states = states
        self.setState(self.state)


class Transition:

    def __init__(self, funcs, **kwargs):
        self.tintSpeed = 800
        self.funcs = funcs
        self.tint = 'tint'
        self.tintSurf = py.Surface(SCREENSIZE)
        self.tintPercent = 0
        self.props = kwargs
        self.completed = False

    def update(self, win, dt):
        if self.tint == 'untint':
            self.tintPercent -= self.tintSpeed * dt
            if self.tintPercent <= 0:
                self.completed = True

        if self.tint == 'tint':
            self.tintPercent += self.tintSpeed * dt
            if self.tintPercent >= 255:
                if type(self.funcs) == list:
                    for func in self.funcs:
                        func()
                else:
                    self.funcs()
                self.tint = 'untint'

        self.tintPercent = max(0, min(self.tintPercent, 255))
        self.tintSurf.set_alpha(self.tintPercent)
        win.blit(self.tintSurf, (0, 0))


class Shop:

    def __init__(self, playerData, game):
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
    PATH = ASSETSPATH / 'Tilemaps'

    def __init__(self, playerData, game):

        self.game = game

        self.player = None
        self.groupData = None
        self.unseeables = None
        self.seeables = None
        self.walls = None
        self.allSprites = None
        self.playerData = playerData
        self.loadGroups()
        self.hud = HUD(self.player)

        self.gameOverOpacity = 0
        self.gameOverTextDisplay = False
        self.gameOver = False

        self.gameOverBG = py.Surface(SCREENSIZE, SRCALPHA)
        self.gameOverText = GAMEOVERFONT.render('GAME OVER', False, 'red')
        self.gameOverTextRect = self.gameOverText.get_frect(center=CENTER)

        rooms = listdir(self.PATH)
        shuffle(rooms)

        self.tileMapSetup(rooms[0])

    def loadGroups(self):
        self.allSprites = Group()
        self.walls = py.sprite.Group()
        self.seeables = py.sprite.Group()
        self.unseeables = py.sprite.Group()
        self.groupData = GroupData(self.allSprites, self.walls, self.seeables, self.unseeables, py.sprite.Group(), self)
        self.player = Player(self.groupData, self.playerData)

    def tileMapSetup(self, tileMap):
        tmx = load_pygame(self.PATH / tileMap)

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
