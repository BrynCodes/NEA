from itertools import zip_longest

import numpy as np
from pygame import SYSTEM_CURSOR_ARROW
from pygame import Vector2 as vect
from pygame.constants import SRCALPHA, DIRECTION_TTB

from NEA_Characters import loadFrames, PlayerData
from NEA_Constants import *
from NEA_HUD import ItemBox
from NEA_Sprites import TextSprite

FILEPATH = ASSETSPATH / 'HUD'

INFOTITLEFONT = py.Font(ASSETSPATH / 'BoldPixels.ttf', 40)
SHOPFONT = py.Font(ASSETSPATH / 'BoldPixels.ttf', 40)
INFOFONT = py.Font(ASSETSPATH / 'BoldPixels.ttf', 30)
SHOPFONT.set_direction(DIRECTION_TTB)


class InventorySlots(py.sprite.Sprite):
    def __init__(self, playerData, itemType, pos, globalItemBoxGroup, *groups):
        super().__init__(*groups)

        self.playerData = playerData
        self.itemType = itemType

        self.image = py.Surface((112, 496), SRCALPHA)
        self.rect = self.image.get_rect(topleft=pos)

        self.itemBoxGroup = py.sprite.Group()

        self.itemBoxes = np.array(
            [ItemBox(itemType, '', (56, 56 + (96 * i)), 1, self.itemBoxGroup, globalItemBoxGroup) for i in range(5)])
        self.dt = None

    def update(self, dt):
        self.dt = dt
        py.draw.rect(self.image, '#3D3D3D', py.Rect(0, 0, 112, 496), border_radius=15)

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
        py.draw.rect(surface, (41, 41, 41), py.Rect(16, 16, 288, 288), border_radius=15)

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
        self.cashText = TextSprite(FONT, f'CASH: ${self.playerData.cash}', '#D4AF37', (48, 350.5), False,
                                   self.spriteGroup)
        self.healthText = TextSprite(FONT, f'HEALTH: ♥{self.playerData.health}', 'White', (6, 309.5), False,
                                     self.spriteGroup)

        self.image = py.Surface((320, 496), SRCALPHA)
        self.rect = self.image.get_rect(topleft=(16, 32))

        self.dt = None

    def update(self, dt):
        self.dt = dt
        py.draw.rect(self.image, '#3D3D3D', py.Rect(0, 0, 320, 496), border_radius=30)
        self.equippedItem.updateItem(self.playerData.equippedItem, 'item')
        self.equippedGun.updateItem(self.playerData.equippedGun, 'gun')
        mousePos = py.mouse.get_pos() - vect(self.rect.topleft)
        self.equippedGun.highlight(mousePos.copy())
        self.equippedItem.highlight(mousePos.copy())

        self.cashText.updateText(f'CASH: ${self.playerData.cash}')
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
                if item != self.currentItem and item is not None:
                    self.itemBox.updateItem(item, itemType)
                    self.currentItemType = itemType
                    self.currentItem = item
                    self.description()
                    return

    def description(self):
        self.descriptionSprites = py.sprite.Group()
        if self.currentItemType == 'gun':
            data = [g for g in GUN_DATA if g['name'] == self.currentItem][0]
            TextSprite(INFOFONT, f'DAMAGE: {data['damage']}', '#AAAAAA', (272, 51), False, self.descriptionSprites)
            TextSprite(INFOFONT, f'Bullets: {data['bullets']}', '#AAAAAA', (272, 71), False, self.descriptionSprites)
            TextSprite(INFOFONT, f'AUTO: {data['auto']}', '#AAAAAA', (272, 91), False, self.descriptionSprites)
        else:

            data = [i for i in ITEM_DATA if i['name'] == self.currentItem][0]
            TextSprite(INFOFONT, f'TIMER: {data['timer']}', '#AAAAAA', (272, 51), False, self.descriptionSprites)
            TextSprite(INFOFONT, f'COOLDOWN: {data['cooldown']}', '#AAAAAA', (272, 71), False, self.descriptionSprites)

        TextSprite(INFOTITLEFONT, data['name'], 'White', (272, 16), False, self.descriptionSprites)
        TextSprite(INFOFONT, data['description'], '#777777', (272, 131), False, self.descriptionSprites)

    def update(self, dt):
        py.draw.rect(self.image, '#3D3D3D', py.Rect(0, 0, 592, 272), border_radius=30)
        self.updateItem()

        self.itemBox.update(dt)
        self.image.blit(self.itemBox.image, self.itemBox.rect)
        self.descriptionSprites.draw(self.image)


class ShopMenu(py.sprite.Sprite):

    def __init__(self, globalItemBoxGroup, *groups):
        super().__init__(*groups)
        self.dt = None
        self.image = py.Surface((592, 304), SRCALPHA)
        self.rect = self.image.get_rect(topleft=(672, 384))
        self.items = []
        self.guns = ['P90']
        self.gunBoxes = py.sprite.Group()
        self.itemBoxes = py.sprite.Group()

        for i in range(3):
            for j in range(3):
                ItemBox('gun', '', (56 + (96 * i), 56 + (96 * j)), 1, globalItemBoxGroup, self.gunBoxes)

        for i in range(3):
            for j in range(3):
                ItemBox('item', '', (344 + (96 * i), 56 + (96 * j)), 1, globalItemBoxGroup, self.itemBoxes)

    def updateItemBoxes(self, itemBoxes, items, itemType):
        for itemBox, item in zip_longest(itemBoxes, items):
            itemBox.updateItem(item, itemType)
            if itemBox.highlight(py.mouse.get_pos() - vect(self.rect.topleft)) and py.mouse.get_just_pressed()[
                0] and item is not None:
                print('click')

        itemBoxes.update(self.dt)
        itemBoxes.draw(self.image)


    def update(self, dt):
        self.dt = dt
        py.draw.rect(self.image, '#3D3D3D', py.Rect(0, 0, 592, 304), border_radius=30)
        py.draw.aaline(self.image, '#AAAAAA', (296, 8), (296, 296), 4)
        self.updateItemBoxes(self.itemBoxes, self.items, 'item')
        self.updateItemBoxes(self.gunBoxes, self.guns, 'gun')

class Shop:

    def __init__(self, playerData, game):
        py.mouse.set_cursor(SYSTEM_CURSOR_ARROW)

        self.allSprites = py.sprite.Group()
        self.itemBoxGroup = py.sprite.Group()

        PlayerInfoBox(playerData, self.itemBoxGroup, self.allSprites)

        InventorySlots(playerData, 'gun', (384, 32), self.itemBoxGroup, self.allSprites)
        InventorySlots(playerData, 'item', (544, 32), self.itemBoxGroup, self.allSprites)
        TextSprite(SHOPFONT, 'GUNS', 'White', (350, 208), False, self.allSprites)
        TextSprite(SHOPFONT, 'ITEMS', 'White', (510, 188), False, self.allSprites)
        TextSprite(FONT, 'SHOP', 'White', (814, 338), False, self.allSprites)
        ShopMenu(self.itemBoxGroup, self.allSprites)
        ItemInfo(self.itemBoxGroup, self.allSprites)

    def update(self, win, dt):
        win.fill((20, 20, 20))
        self.allSprites.update(dt)
        self.allSprites.draw(win)
