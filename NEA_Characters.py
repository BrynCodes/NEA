from dataclasses import dataclass
from functools import lru_cache
from os import listdir
from random import choices

from pygame import Vector2 as vect
from pygame.constants import *

from NEA_Constants import *
from NEA_LineOfSight import LineOfSight
from NEA_Sprites import Gun


@lru_cache(maxsize=None)
def loadFrames(dirName):
    idleImages = {'N': [], 'S': [], 'E': [], 'W': []}
    walkingImages = {'N': [], 'S': [], 'E': [], 'W': []}
    deathImages = {'N': [], 'S': [], 'E': [], 'W': []}

    path = ASSETSPATH / 'Characters' / dirName
    for file in sorted(listdir(path)):
        if 'IDLE' in file:
            imageDict = idleImages
        elif 'WALKING' in file:
            imageDict = walkingImages
        elif 'DEATH' in file:
            imageDict = deathImages

        for direction, array in imageDict.items():
            if f'_{direction}_' in file:
                array.append(py.transform.scale_by(py.image.load(f'{path}/{file}').convert_alpha(), 1.2))
    return idleImages, walkingImages, deathImages


class GroupData:

    def __init__(self, allSprites, walls, seeables, unseeables, characterGroup, gameState):
        self.allSprites = allSprites
        self.walls = walls
        self.seeables = seeables
        self.unseeables = unseeables
        self.characterGroup = characterGroup
        self.gameState = gameState
        self.player = None
        self.noiseID = 0
        self.noisePos = None


class Character(py.sprite.Sprite):

    def __init__(self, groupData, pos, *, dirName='', health=100, groups=(), gun='rand'):
        super().__init__(groupData.allSprites, groupData.characterGroup, *groups)

        self.groupData = groupData
        self.facing = 'N'
        self.facingVect = vect(0, -1)
        self.animationCount = 0

        if dirName:
            self.idleImages, self.walkingImages, self.deathImages = loadFrames(dirName)
            self.image = self.idleImages[self.facing][0]
            self.animation = True
        else:
            self.image = py.Surface((64, 64), SRCALPHA)
            self.image.fill('light blue')
            self.animation = False

        self.ogImage = self.image.copy()
        self.rect: py.FRect = self.image.get_frect(center=pos)
        self.onScreenPos = self.image.get_frect(center=pos)
        self.hitBox = self.rect.inflate(-40, -40)
        self.direction = vect()
        self.dt = None
        self.ySort = self.rect.centery
        self.properties = []
        self.fullHealth = health
        self.health = health
        self.hidden = False
        self.speed = 0
        self.protection = 1

        self.gunAuto = False
        self.gun = Gun(self, self.getGunData(gun), groupData.allSprites, *groups)
        groupData.allSprites.addSpecial(self.gun)

        self.dead = False
        self.dying = False
        self.deathFrames = []

    def getGunData(self, gun):
        if gun == 'rand':
            gunData = choices(GUN_DATA, weights=[g['chance'] for g in GUN_DATA])[0]
        else:
            gunData = [g for g in GUN_DATA if g['name'] == gun][0]

        self.speed = gunData['walkSpeed']
        self.gunAuto = gunData['auto']
        return gunData

    def getHealth(self, healthType):
        if healthType == 'percent':
            return self.health / self.fullHealth
        elif healthType == 'full':
            return self.fullHealth
        return self.health

    def changeHealth(self, amount):
        if amount < 0:
            amount *= self.protection
        if self.health + amount < 0:
            self.health = 0
        elif self.health + amount > self.fullHealth:
            self.health = self.fullHealth
        else:
            self.health += amount

    def collisionCheck(self, axis):
        for wall in py.sprite.spritecollide(self, self.walls, False):
            if wall.hitbox.colliderect(self.hitBox):
                if axis == 'x':
                    if self.direction.x > 0:
                        self.hitBox.right = wall.hitbox.left
                    elif self.direction.x < 0:
                        self.hitBox.left = wall.hitbox.right
                    self.rect.centerx = self.hitBox.centerx
                elif axis == 'y':
                    if self.direction.y > 0:
                        self.hitBox.bottom = wall.hitbox.top
                    elif self.direction.y < 0:
                        self.hitBox.top = wall.hitbox.bottom
                    self.rect.centery = self.hitBox.centery

    def walk(self):
        self.rect.centerx += self.direction.x * self.speed * self.dt
        self.hitBox.centerx = self.rect.centerx
        self.collisionCheck('x')
        self.rect.centery += self.direction.y * self.speed * self.dt
        self.hitBox.centery = self.rect.centery
        self.collisionCheck('y')

    def faceTowards(self, vector):
        if abs(vector.x) >= abs(vector.y):
            if vector.x > 0:
                self.facing = 'E'
                self.facingVect = vect(1, 0)
            elif vector.x < 0:
                self.facing = 'W'
                self.facingVect = vect(-1, 0)
        else:
            if vector.y > 0:
                self.facing = 'S'
                self.facingVect = vect(0, 1)

            elif vector.y < 0:
                self.facing = 'N'
                self.facingVect = vect(0, -1)

    def updateFacing(self):
        self.faceTowards(self.direction)

    def animate(self):
        frames, rate = ((self.walkingImages[self.facing], 8) if self.direction else (self.idleImages[self.facing], 3))
        self.animationCount = (self.animationCount + rate * self.dt) % len(frames)
        self.ogImage = frames[int(self.animationCount)]

    def input(self):
        pass

    def updateScreenPos(self, offset):
        self.onScreenPos.topleft = self.rect.topleft - offset
        return self.onScreenPos

    @property
    def walls(self):
        return self.groupData.walls

    def startDeath(self):
        self.dying = True
        self.gun.kill()
        self.remove(self.groupData.characterGroup)
        self.deathFrames = self.deathImages[self.facing]
        pos = self.onScreenPos.center
        self.onScreenPos = self.deathFrames[2].get_frect(center=pos)
        self.direction = vect()
        self.animationCount = 0
        self.ySort = self.rect.centery

    def deathAnimation(self, dt):
        last = len(self.deathFrames) - 1
        self.animationCount = min(self.animationCount + 6 * dt, last)
        self.ogImage = self.deathFrames[int(self.animationCount)]
        if int(self.animationCount) >= 2:
            self.dead = True

    def update(self, dt):
        if self.dead:
            return
        if self.dying:
            self.deathAnimation(dt)
            return
        if not self.health:
            self.startDeath()
            return
        self.dt = dt
        self.input()
        self.walk()
        self.updateFacing()
        if self.animation:
            self.animate()
        self.ySort = self.rect.centery


@dataclass
class PlayerData:
    cash: int
    health: int
    equippedGun: str
    equippedItem: str
    items: list[str]
    guns: list[str]

    def swap(self, itemType, item):
        equippedItem, items = (self.equippedGun, self.guns) if itemType == 'gun' else (self.equippedItem, self.items)
        temp = equippedItem
        equippedItem = item
        for i in range(len(items)):
            if items[i] == item:
                items[i] = temp
        if itemType == 'gun':
            self.equippedGun = equippedItem
            self.guns = items
        else:
            self.items = items
            self.equippedItem = equippedItem


class Player(Character):

    def __init__(self, groupData, playerData: PlayerData, pos=(315, 315)):
        super().__init__(groupData, pos, dirName='Player', gun=playerData.equippedGun, health=playerData.health)

        groupData.player = self
        self.playerData = playerData
        self.lineOfSight = LineOfSight(groupData)
        self.onScreenPos.center = CENTER
        self.item = playerData.equippedItem
        itemData = [i for i in ITEM_DATA if i['name'] == self.item][0]
        self.itemCooldownMax = itemData['cooldown']
        self.itemTimerMax = itemData['timer']
        self.itemTimer = 0
        self.itemCooldown = 0

        self.ogSpeed = self.speed
        self.ogProtection = self.protection
        self.ogDmg = self.gun.dmg

        # self.audioMixer = audioMixer

    def itemControls(self):
        if py.key.get_just_pressed()[K_q] and self.itemTimer <= 0 and self.itemCooldown <= 0:
            match self.item:
                case 'Health Potion':
                    self.changeHealth(100)
                case 'Damage Potion':
                    self.gun.dmg *= 2
                case 'Protection Potion':
                    self.protection -= 0.5
                case 'Speed Potion':
                    self.speed += 100
                case 'Instant Reload':
                    self.gun.bulletNum = self.gun.bulletMax

            self.itemCooldown = self.itemCooldownMax
            self.itemTimer = self.itemTimerMax
        elif self.itemTimer > 0:
            self.itemTimer -= self.dt
        elif self.itemCooldown > 0:
            self.itemCooldown -= self.dt
            self.speed = self.ogSpeed
            self.protection = self.ogProtection
            self.gun.dmg = self.ogDmg

    def gunControls(self):
        buttonPress = py.mouse.get_pressed() if self.gunAuto else py.mouse.get_just_pressed()
        self.gun.rotateToTarget(py.mouse.get_pos())
        if buttonPress[0]:
            self.gun.fire(self.groupData)
        if py.key.get_just_pressed()[K_r]:
            self.gun.reload()

    def getAmmo(self, returnType):
        if returnType == 'str':
            return f'{self.gun.bulletNum}/{self.gun.bulletMax}'
        return 'x'

    def animate(self):
        super().animate()
        self.image = self.ogImage.copy()

    def input(self):
        self.itemControls()
        self.gunControls()
        keys = py.key.get_pressed()
        inputDir = vect()
        if keys[K_w]:
            inputDir.y = -1
        if keys[K_s]:
            inputDir.y = 1
        if keys[K_a]:
            inputDir.x = -1
        if keys[K_d]:
            inputDir.x = 1
        if inputDir:
            inputDir.normalize_ip()
        self.direction = inputDir

    def deathAnimation(self, dt):
        last = len(self.deathFrames) - 1
        self.animationCount = min(self.animationCount + 6 * dt, last)
        self.image = self.deathFrames[int(self.animationCount)]
        if int(self.animationCount) >= 2:
            self.dead = True

    def update(self, dt):
        if self.dead:
            self.groupData.gameState.gameOverTextDisplay = True
        if not self.health:
            self.groupData.gameState.gameOver = True
        super().update(dt)
