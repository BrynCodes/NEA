from itertools import zip_longest

import numpy as np
import pygame as py
from pygame import SYSTEM_CURSOR_ARROW
from pygame import Vector2 as vect
from pygame.constants import SRCALPHA

from NEA_Characters import loadFrames, PlayerData
from NEA_HUD import ItemBox
from NEA_Sprites import TextSprite
from NEA_Constants import *

FILEPATH = ASSETSPATH / 'HUD'

SHOPFONT = py.Font(ASSETSPATH / 'BoldPixels.ttf', 40)


class InventorySlots(py.sprite.Sprite):
    def __init__(self, playerData, itemType, pos, globalItemBoxGroup, *groups):
        super().__init__(*groups)

        self.playerData = playerData
        self.itemType = itemType

        self.image = py.Surface((112, 496))
        self.rect = self.image.get_rect(center=pos)
        self.image.fill((61, 61, 61))

        self.itemBoxGroup = py.sprite.Group()

        self.itemBoxes = np.array(
            [ItemBox(itemType, '', (56, 56 + (96 * i)), 1, self.itemBoxGroup, globalItemBoxGroup) for i in range(5)])
        self.dt = None

    def update(self, dt):
        self.dt = dt

        if self.itemType == 'item':
            items = self.playerData.items
        else:
            items = self.playerData.guns

        for itemBox, item in zip_longest(self.itemBoxes, items):
            itemBox.updateItem(item, self.itemType)
            if itemBox.highlight(py.mouse.get_pos() - vect(self.rect.topleft)) and py.mouse.get_just_pressed()[
                0] and item is not None:
                self.playerData.swap(self.itemType, item)

        self.itemBoxGroup.update(dt)
        self.itemBoxGroup.draw(self.image)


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


class PlayerInfoBox(py.sprite.Sprite):
    def __init__(self, playerData: PlayerData, globalItemBoxGroup, *groups):
        super().__init__(*groups)

        self.playerData = playerData
        self.playerBox = PlayerBox()
        self.spriteGroup = py.sprite.Group()
        self.equippedGun = ItemBox('gun', playerData.equippedGun, (112, 440), 1, self.spriteGroup, globalItemBoxGroup)
        self.equippedItem = ItemBox('item', playerData.equippedItem, (208, 440), 1, self.spriteGroup,
                                    globalItemBoxGroup)
        self.cashText = TextSprite(FONT, f'CASH: ${self.playerData.cash}', '#D4AF37', (160, 375), False,
                                   self.spriteGroup)
        self.healthText = TextSprite(FONT, f'HEALTH: ♥{self.playerData.health}', 'White', (160, 334), False,
                                     self.spriteGroup)

        self.image = py.Surface((320, 496))
        self.rect = self.image.get_rect(midleft=(32, CENTER[1]))
        self.image.fill((61, 61, 61))

        self.dt = None

    def update(self, dt):
        self.dt = dt
        self.equippedItem.updateItem(self.playerData.equippedItem, 'item')
        self.equippedGun.updateItem(self.playerData.equippedGun, 'gun')
        mousePos = py.mouse.get_pos() - vect(self.rect.topleft)
        self.equippedGun.highlight(mousePos.copy())
        self.equippedItem.highlight(mousePos.copy())

        self.healthText.updateText(f'CASH: ${self.playerData.cash}')
        self.healthText.updateText(f'HEALTH: ♥{self.playerData.health}')

        self.spriteGroup.update(dt)
        self.spriteGroup.draw(self.image)
        self.playerBox.update(self.image, dt)


class ItemInfo(py.sprite.Sprite):

    def __init__(self, itemBoxGroup, *groups):
        super().__init__(*groups)
        self.descriptionSprites = py.sprite.Group()
        self.itemBoxGroup = itemBoxGroup

        self.itemBox = ItemBox('dynamic', '', (136, 136), 3)

        self.image = py.Surface((592, 272), SRCALPHA)
        self.rect = self.image.get_rect(topleft=(672, 32))
        self.currentItem = ''
        self.currentItemType = ''

    def updateItem(self):
        for itemBox in self.itemBoxGroup:
            if itemBox.getHighlighted():
                item, itemType = itemBox.getItem()
                if item != self.currentItem:
                    self.itemBox.updateItem(item, itemType)
                    self.currentItemType = itemType
                    self.currentItem = item
                    self.description()
                    return

    def description(self):
        self.descriptionSprites = py.sprite.Group()
        if self.currentItemType == 'gun':
            data = [g for g in GUN_DATA if g['name'] == self.currentItem][0]

            TextSprite(SHOPFONT, data['name'], 'White', (383.5, 35.5), False, self.descriptionSprites)


    def update(self, dt):
        py.draw.rect(self.image, (50, 50, 50), py.Rect(0, 0, 592, 272), border_radius=30)
        self.updateItem()

        self.itemBox.update(dt)
        self.image.blit(self.itemBox.image, self.itemBox.rect)
        self.descriptionSprites.draw(self.image)


class Shop:

    def __init__(self, playerData, game):
        py.mouse.set_cursor(SYSTEM_CURSOR_ARROW)

        self.allSprites = py.sprite.Group()
        self.itemBoxGroup = py.sprite.Group()

        PlayerInfoBox(playerData, self.itemBoxGroup, self.allSprites)

        InventorySlots(playerData, 'item', (568, CENTER[1]), self.itemBoxGroup, self.allSprites)
        InventorySlots(playerData, 'gun', (440, CENTER[1]), self.itemBoxGroup, self.allSprites)
        TextSprite(SHOPFONT, 'GUNS', 'White', (440, 80), False, self.allSprites)
        TextSprite(SHOPFONT, 'ITEMS', 'White', (568, 80), False, self.allSprites)
        ItemInfo(self.itemBoxGroup, self.allSprites)

    def update(self, win, dt):
        win.fill((20, 20, 20))
        py.draw.rect(win, (50, 50, 50), py.Rect(16, 32, 640, 656), border_radius=30)

        self.allSprites.update(dt)
        self.allSprites.draw(win)
