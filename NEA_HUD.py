from math import pi, sin, cos
from typing import Literal

from pygame import Vector2 as vect
from pygame.constants import SRCALPHA, K_q, K_r

from NEA_Constants import *

FILEPATH = ASSETSPATH / 'HUD'


class ItemBox(py.sprite.Sprite):

    def __init__(self, itemType: Literal['gun', 'item', 'dynamic'], item, pos, scale, *groups):
        super().__init__(*groups)

        self.hightlighted = False
        self.item = None
        self.col = (41, 41, 41)
        self.size = 80 * scale
        self.scale = scale

        self.image = py.Surface((self.size, self.size), SRCALPHA)
        self.rect = self.image.get_rect(center=pos)

        self.col = (41, 41, 41)

        self.itemImageRect = None
        self.itemImage = None
        self.updateItem(item, itemType)

        self.dt = None

    def highlight(self, mousePos):
        mousePos -= vect(self.rect.topleft)
        if 0 <= mousePos[0] <= self.size and 0 <= mousePos[1] <= self.size:
            self.col = (51, 51, 51)
            self.hightlighted = True
            return True
        self.col = (41, 41, 41)
        self.hightlighted = False
        return False

    def updateItem(self, item, itemType):
        if item:
            self.loadItem(item, itemType)
            self.item = True
        else:
            self.item = False

    def findItemData(self, item, itemType):                     #### FIX
        if itemType != 'dynamic':
            datas = [GUN_DATA if itemType == 'gun' else ITEM_DATA]
        else:
            datas = [GUN_DATA, ITEM_DATA]
        itemData = []
        for data in datas:
            itemData.append([g for g in data if g['name'] == item])

        return itemData[0][0] if itemData else None

    def loadItem(self, item, itemType):

        imagePath = ASSETSPATH / f'{itemType.capitalize()}s'
        itemData = self.findItemData(item, itemType)
        if itemData is None:
            raise Exception(f'{item} is not An Item')
        if itemType == 'gun':

            self.itemImage = py.image.load(imagePath / itemData['filename']).convert_alpha()
            self.itemImage = py.transform.rotate(self.itemImage, 22.5)
            self.itemImage = py.transform.flip(self.itemImage, True, False)
        else:
            self.itemImage = py.image.load(imagePath / itemData['filename']).convert_alpha()

        if self.size != 1:
            self.itemImage = py.transform.scale_by(self.itemImage, self.scale)

        self.itemImageRect = self.itemImage.get_frect(center=(self.size // 2, self.size // 2))

    def update(self, dt):
        self.dt = dt

        py.draw.rect(self.image, self.col, py.Rect(0, 0, self.size, self.size), border_radius=self.size // 10)
        if self.item:
            self.image.blit(self.itemImage, self.itemImageRect)


class TimerCircle:

    def __init__(self, center, time):
        self.angle = 0
        self.center = center
        self.time = time

    def drawPie(self, dt, win):
        self.angle += 2 * dt * pi / self.time
        self.angle %= pi * 2
        points = [self.center]
        numPoints = max(10, int(self.angle * 30))
        for i in range(numPoints + 1):
            polygonAngle = pi / 2 + self.angle * i / numPoints
            points.append((self.center[0] + 10 * cos(polygonAngle), self.center[1] - 10 * sin(polygonAngle)))
            if len(points) > 2:
                py.draw.polygon(win, 'white', points)


class HUD:

    def __init__(self, player):

        self.sprites = py.sprite.Group()

        self.dt = None
        self.player = player
        playerData = self.player.playerData

        self.reloadTimer = TimerCircle((294, 642), 1.511)

        self.healthOutline = py.image.load(FILEPATH / 'HealthBarOutline.png').convert_alpha()
        self.healthOutlineRect = self.healthOutline.get_frect(bottomleft=(112, 704))

        self.portrait = py.image.load(FILEPATH / 'portrait.png').convert_alpha()
        self.portraitRect = self.portrait.get_frect(bottomleft=(16, 704))

        self.cursorImg = py.Surface((16, 8), SRCALPHA)
        self.cursorRect = self.cursorImg.get_frect()

        HUDHealthBar(player, self.sprites)

        self.qButton = py.image.load(FILEPATH / 'Q_Button_0.png').convert_alpha()
        self.qButtonPressed = py.image.load(FILEPATH / 'Q_Button_1.png').convert_alpha()
        self.qButtonRect = self.qButton.get_rect(midbottom=(1216, 616))

        self.rButton = py.image.load(FILEPATH / 'R_Button_0.png').convert_alpha()
        self.rButtonPressed = py.image.load(FILEPATH / 'R_Button_1.png').convert_alpha()
        self.rButtonRect = self.qButton.get_rect(midbottom=(1120, 616))

        ItemBox('gun', playerData.equippedGun, (1120, 656), 1, self.sprites)
        ItemBox('item', playerData.equippedItem, (1216, 656), 1, self.sprites)

    def cursor(self, win):
        self.cursorRect.center = py.mouse.get_pos() - vect(0, 16)
        win.blit(self.cursorImg, self.cursorRect)
        percentage = (self.player.gun.fireDelay - self.player.gun.fireTimer) / self.player.gun.fireDelay
        py.draw.rect(self.cursorImg, '#00000000', (0, 0, 16, 2))
        if percentage < 1:
            py.draw.rect(self.cursorImg, 'White', (0, 0, (16 * percentage), 2))

    def update(self, dt, win):
        self.dt = dt
        self.sprites.update(dt)
        self.sprites.draw(win)

        win.blit(self.healthOutline, self.healthOutlineRect)
        win.blit(self.portrait, self.portraitRect)
        win.blit(FONT.render(self.player.getAmmo('str'), False, 'White'), (143, 618))

        keys = py.key.get_pressed()
        if keys[K_q]:
            win.blit(self.qButtonPressed, self.qButtonRect)
        else:
            win.blit(self.qButton, self.qButtonRect)
        if keys[K_r]:
            win.blit(self.rButtonPressed, self.rButtonRect)
        else:
            win.blit(self.rButton, self.rButtonRect)

        if self.player.gun.reloading:
            self.reloadTimer.drawPie(dt, win)

        self.cursor(win)


class HUDHealthBar(py.sprite.Sprite):

    def __init__(self, player, *groups):
        super().__init__(*groups)

        self.images = {}
        imagePath = FILEPATH / 'HealthBars'

        for file in imagePath.glob('HealthBar*.png'):
            self.images[int(file.stem[9:])] = py.image.load(file).convert_alpha()

        self.player = player
        self.displayedHealth = 100

        self.image = self.images[100]
        self.rect = self.image.get_frect(bottomleft=(124, 692))

    @staticmethod
    def roundToNearestPercent(percent):
        return round(round(percent / 100 * 38) / 38 * 100)

    def update(self, dt):
        self.dt = dt
        targetHealth = self.player.getHealth('percent') * 100

        if targetHealth > self.displayedHealth:
            self.displayedHealth = min(targetHealth, self.displayedHealth + dt * 200)
        elif targetHealth < self.displayedHealth:
            self.displayedHealth = max(targetHealth, self.displayedHealth - dt * 200)

        self.image = self.images[self.roundToNearestPercent(self.displayedHealth)]
