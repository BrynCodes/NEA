from math import pi, sin, cos
from typing import Literal

import numpy as np
from pygame import Vector2 as vect
from pygame.constants import SRCALPHA

from NEA_Characters import loadFrames, PlayerData
from NEA_Constants import *

FILEPATH = ASSETSPATH / 'HUD'


class ItemBox(py.sprite.Sprite):

    def __init__(self, itemType: Literal['gun', 'item'], item, pos, *groups):
        super().__init__(*groups)

        self.col = None
        self.image = py.Surface((80, 80), SRCALPHA)
        self.rect = self.image.get_rect(center=pos)

        self.col = (41, 41, 41)

        self.itemImageRect = None
        self.itemImage = None
        if item:
            self.loadItem(item, itemType)
            self.item = True
        else:
            self.item = False

        self.dt = None

    def highlight(self):
        self.col = (51, 51, 51)

    def loadItem(self, item, itemType):
        imagePath = ASSETSPATH / 'Gun'

        data = GUN_DATA if itemType == 'gun' else ITEM_DATA
        itemData = [g for g in data if g['name'] == item]
        itemData = itemData[0] if itemData else None
        if itemData is None:
            raise Exception(f'{item} is not An Item')
        if itemType == 'gun':

            self.itemImage = py.image.load(imagePath / itemData['filename']).convert_alpha()
            self.itemImage = py.transform.rotate(self.itemImage, 22.5)
            self.itemImage = py.transform.flip(self.itemImage, True, False)
        else:
            self.itemImage = py.Surface((32, 32))

        self.itemImageRect = self.itemImage.get_frect(center=(40, 40))

    def update(self, dt):
        self.dt = dt

        py.draw.rect(self.image, self.col, py.Rect(0, 0, 80, 80), border_radius=8)
        if self.item:
            self.image.blit(self.itemImage, self.itemImageRect)
        self.col = (41, 41, 41)


class PlayerBox:

    def __init__(self):
        self.dt = None

        self.animationCount = 0
        self.characterImages = loadFrames('Player')[0]['S']
        self.characterImages = [py.transform.scale_by(image, 3) for image in self.characterImages.copy()]
        self.characterImage = self.characterImages[self.animationCount]
        self.characterImageRect = self.characterImage.get_rect(center=(160, 160))

    def animatePlayer(self):
        self.animationCount = (self.animationCount + 3 * self.dt) % 2
        self.characterImage = self.characterImages[int(self.animationCount)]

    def update(self, surface, dt):
        self.dt = dt
        py.draw.rect(surface, (45, 45, 45), py.Rect(16, 16, 288, 288), border_radius=15)

        self.animatePlayer()
        surface.blit(self.characterImage, self.characterImageRect)


class InventorySlots(py.sprite.Sprite):
    def __init__(self, playerData, itemType, pos, *groups):
        super().__init__(*groups)

        self.playerData = playerData

        self.image = py.Surface((112, 496))
        self.rect = self.image.get_rect(center=pos)
        self.image.fill((61, 61, 61))

        self.itemBoxes = py.sprite.Group()

        self.items = np.array([ItemBox(itemType, '', (56, 56 + (96 * i)), self.itemBoxes) for i in range(5)])
        self.dt = None

    def update(self, dt):
        self.dt = dt
        for item in self.items:
            if item.rect.collidepoint(py.mouse.get_pos()):
                item.highlight()
        self.itemBoxes.update(dt)
        self.itemBoxes.draw(self.image)


class PlayerInfoBox(py.sprite.Sprite):
    def __init__(self, playerData: PlayerData, *groups):
        super().__init__(*groups)

        self.playerData = playerData
        self.playerBox = PlayerBox()
        self.equippedItems = py.sprite.Group()
        ItemBox('gun', playerData.equippedGun, (112, 425), self.equippedItems)
        ItemBox('item', playerData.equippedItem, (208, 425), self.equippedItems)

        self.image = py.Surface((320, 496))
        self.rect = self.image.get_rect(midleft=(32, CENTER[1]))
        self.image.fill((61, 61, 61))

        self.dt = None

    def renderText(self):
        cashText = FONT.render(f'CASH: ${self.playerData.cash}', False, '#D4AF37')
        self.image.blit(cashText, cashText.get_rect(midtop=(160, 320)))

    def update(self, dt):
        self.dt = dt
        self.renderText()
        self.equippedItems.update(dt)
        self.equippedItems.draw(self.image)
        self.playerBox.update(self.image, dt)


class HUD:

    def __init__(self, player):

        self.sprites = py.sprite.Group()

        self.reloadAngle = 0
        self.dt = None
        self.player = player
        playerData = self.player.playerData

        self.healthOutline = py.image.load(FILEPATH / 'HealthBarOutline.png').convert_alpha()
        self.healthOutlineRect = self.healthOutline.get_frect(bottomleft=(112, 704))

        self.portrait = py.image.load(FILEPATH / 'portrait.png').convert_alpha()
        self.portraitRect = self.portrait.get_frect(bottomleft=(16, 704))

        self.cursorImg = py.Surface((16, 8), SRCALPHA)
        self.cursorRect = self.cursorImg.get_frect()

        HUDHealthBar(player, self.sprites)

        ItemBox('gun', playerData.equippedGun, (1120, 656), self.sprites)
        ItemBox('item', playerData.equippedItem, (1216, 656), self.sprites)

    def drawPie(self, dt, win):
        self.reloadAngle += 2 * dt * pi / 1.511
        self.reloadAngle %= pi * 2
        points = [(294, 642)]
        numPoints = max(10, int(self.reloadAngle * 30))
        for i in range(numPoints + 1):
            polygonAngle = pi / 2 + self.reloadAngle * i / numPoints
            points.append((294 + 10 * cos(polygonAngle), 642 - 10 * sin(polygonAngle)))
            if len(points) > 2:
                py.draw.polygon(win, 'white', points)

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
        if self.player.gun.reloading:
            self.drawPie(dt, win)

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
