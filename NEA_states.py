from pygame.constants import SRCALPHA
from pytmx import TiledTileLayer, TiledObjectGroup, load_pygame

from NEA_Characters import Player, Enemy, GroupData, loadFrames
from NEA_Constants import *
from NEA_Sprites import Group, Tile, CollisionTile
from NEA_UI import HUD

GAMEOVERFONT = py.font.Font(ASSETSPATH / 'BoldPixels.ttf', 100)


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


class PlayerInfo(py.sprite.Sprite):
    def __init__(self, *groups):
        super().__init__(*groups)
        self.image = py.Surface((320, 592))
        self.rect = self.image.get_rect(topleft=(16, 64))
        self.image.fill((61, 61, 61))

        self.animationCount = 0
        self.characterImages = loadFrames('Player')[0]['S']
        self.characterImages = [py.transform.scale_by(image, 5 / 3) for image in self.characterImages.copy()]
        self.characterImage = self.characterImages[self.animationCount]
        self.characterImageRect = self.characterImage.get_rect(center=(160, 160))
        self.dt = None
        self.cashText = FONT.render('CASH: $$$',False,'#D4AF37')
        self.cashTextRect = self.cashText.get_rect(midtop = (160,320))

    def animatePlayer(self):
        self.animationCount = (self.animationCount + 3 * self.dt) % 2
        self.characterImage = self.characterImages[int(self.animationCount)]

    def update(self, dt):
        self.dt = dt
        self.animatePlayer()
        py.draw.rect(self.image, (45, 45, 45), py.Rect(16, 16, 288, 288), border_radius=30)
        self.image.blit(self.characterImage, self.characterImageRect)
        self.image.blit(self.cashText,self.cashTextRect)


class Shop:

    def __init__(self):
        self.allSprites = py.sprite.Group()
        PlayerInfo(self.allSprites)

    def update(self, win, dt):
        win.fill((50, 50, 50))

        self.allSprites.update(dt)
        self.allSprites.draw(win)


class GameState:

    def __init__(self):
        self.gameOverOpacity = 0
        self.gameOverTextDisplay = False
        self.gameOver = False
        self.allSprites = Group()
        self.walls = py.sprite.Group()
        self.seeables = py.sprite.Group()
        self.unseeables = py.sprite.Group()
        self.groupData = GroupData(self.allSprites, self.walls, self.seeables, self.unseeables, py.sprite.Group(), self)
        self.player = Player(self.groupData)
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
                        target = [self.walls, self.unseeables]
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
