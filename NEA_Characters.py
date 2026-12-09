import json
from enum import Enum, auto
from functools import lru_cache
from math import radians, cos
from os import listdir
from random import randint, choice, uniform, choices

from pygame import Vector2 as vect
from pygame.constants import *

from NEA_Constants import *
from NEA_Sprites import Gun
from NEA_UI import HealthBar, LineOfSight, AlertSignal

with open('Data/guns.json', 'r') as gunJson:
    GUN_DATA = json.load(gunJson)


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
        self.speed = 300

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


class State(Enum):
    PATROL = auto()
    INVESTIGATE = auto()
    ATTACK = auto()


class Enemy(Character):
    COS_VIEW = cos(radians(80))

    def __init__(self, groupData, pos, *, dirName='Enemy', health=100, groups=()):
        super().__init__(groupData, pos, dirName=dirName, health=health, groups=(groupData.unseeables, *groups))

        self.state = State.PATROL

        self.healthBar = HealthBar(self)
        self.alertedSignal = AlertSignal(self)
        groupData.allSprites.addSpecial(self.healthBar, self.alertedSignal)

        self.playerVect = vect()
        self.relPlayerVect = vect()
        self.posVect = vect(self.rect.center)
        self.distanceToPlayer = 0

        self.reactionTimer = 0
        self.waitTimer = 0
        self.positionIndex = 0
        self.strafeDir = 1
        self.strafeTimer = 0
        self.aimJitter = vect()
        self.jitterTimer = 0

        self.investigateTimer = 0
        self.lastKnownPos = None
        self.lastHealth = self.health
        self.lastNoiseID = self.groupData.noiseID

        self.preciseFacingVect = vect()
        self.movementPositions = [pos]
        self.speed -= 100
        self.gun.fireDelay += 0.1

        self.dying = False
        self.dead = False

    def getInvestigating(self):
        return self.state is State.INVESTIGATE

    def getAlerted(self):
        if self.state is not State.ATTACK:
            return self.reactionTimer * 255
        else:
            return 255

    def canSeePlayer(self):
        if self.distanceToPlayer == 0:
            return True
        if self.distanceToPlayer > 550:
            return False
        if self.distanceToPlayer > 130 and self.state is not State.ATTACK:
            if self.facingVect.dot(self.relPlayerVect.normalize()) <= self.COS_VIEW:
                return False
        return self.hasLineOfSight()

    def hasLineOfSight(self):
        wallCheckRect = py.FRect(min(self.posVect.x, self.playerVect.x), min(self.posVect.y, self.playerVect.y),
                                 abs(self.relPlayerVect.x),
                                 abs(self.relPlayerVect.y)).inflate(32, 32)
        wallsInVision = [wall.hitbox for wall in self.walls if wall.hitbox.colliderect(wallCheckRect)]
        if not wallsInVision:
            return True
        step = self.relPlayerVect.normalize() * 24
        point = self.posVect.copy()
        for i in range(int(self.distanceToPlayer // 24)):
            point += step
            if any([wall.collidepoint(point) for wall in wallsInVision]):
                return False

        return True

    def attack(self):
        self.preciseFacingVect = self.relPlayerVect

        self.jitterTimer -= self.dt
        if self.jitterTimer <= 0:
            self.aimJitter = vect(randint(-40, 40),
                                  randint(-40, 40))
            self.jitterTimer = 0.5
        self.gun.rotateToTarget(vect(CENTER) + self.aimJitter)

        if self.distanceToPlayer < 1:
            self.direction = vect()
        elif self.distanceToPlayer > 360:
            self.direction = self.relPlayerVect.normalize()
        elif self.distanceToPlayer < 220:
            self.direction = -self.relPlayerVect.normalize()
        else:
            self.strafeTimer -= self.dt
            if self.strafeTimer <= 0:
                self.strafeDir = choice((-1, 1))
                self.strafeTimer = uniform(0.8, 1.6)
            self.direction = vect(-self.relPlayerVect.y, self.relPlayerVect.x).normalize() * self.strafeDir

        self.gun.fire(self.groupData)

    def moveTo(self, target, stopDistance=8):
        targetDir = vect(target) - self.posVect
        if targetDir.length() <= max(stopDistance, self.speed * self.dt):
            self.direction = vect()
            return True
        self.direction = targetDir.normalize()
        return False

    def patrol(self):
        self.gun.rotateToTarget(vect(self.onScreenPos.center) + self.facingVect * 100)
        if len(self.movementPositions) > 1:
            if self.waitTimer > 0:
                self.waitTimer -= self.dt
                self.direction = vect()

            elif self.moveTo(self.movementPositions[self.positionIndex]):
                self.positionIndex = (self.positionIndex + 1) % len(self.movementPositions)
                self.waitTimer = 1.0
        else:
            self.moveTo(self.movementPositions[0])

    def investigate(self, pos, lookTime):
        self.lastKnownPos = vect(pos)
        self.investigateTimer = lookTime
        self.state = State.INVESTIGATE

    def investigating(self):
        self.gun.rotateToTarget(vect(self.onScreenPos.center) + self.facingVect * 100)
        self.investigateTimer -= self.dt
        if self.investigateTimer <= 0:
            self.lastKnownPos = None
            self.state = State.PATROL
        if self.lastKnownPos is not None and not self.moveTo(self.lastKnownPos, 30):
            return

    def investigationPoints(self):
        if self.lastHealth > self.health and self.state is not State.ATTACK:
            self.investigate(self.playerVect.copy(), 3)
        self.lastHealth = self.health

        noiseID = self.groupData.noiseID
        if noiseID != self.lastNoiseID:
            self.lastNoiseID = noiseID
            if self.state is not State.ATTACK:
                if (self.groupData.noisePos - self.posVect).length_squared() < 490000:
                    self.investigate(self.groupData.noisePos, 2.5)

    def input(self):
        self.preciseFacingVect = vect()
        self.updatePlayerVariables()
        self.investigationPoints()

        if self.canSeePlayer():
            if self.state is not State.ATTACK:
                self.reactionTimer += self.dt
                if self.reactionTimer >= 0.5:
                    self.reactionTimer = 0
                    self.state = State.ATTACK
            self.lastKnownPos = self.playerVect.copy()

        elif self.state is State.ATTACK:
            self.investigate(self.lastKnownPos, 4)
            self.reactionTimer = 0

        if self.state is State.ATTACK:
            self.attack()
        elif self.state is State.INVESTIGATE:
            self.investigating()
        else:
            self.patrol()

    def updatePlayerVariables(self):
        self.posVect = vect(self.rect.center)
        self.playerVect = vect(self.groupData.player.rect.center)
        self.relPlayerVect = self.playerVect - self.posVect
        self.distanceToPlayer = self.relPlayerVect.length()

    def addPos(self, pos):
        self.movementPositions.append(pos)

    def updateFacing(self):
        self.faceTowards(self.preciseFacingVect if self.preciseFacingVect else self.direction)

    def startDeath(self):
        self.healthBar.kill()
        self.alertedSignal.kill()
        super().startDeath()


class Player(Character):

    def __init__(self, groupData, pos=(315, 315)):
        super().__init__(groupData, pos, dirName='Player')

        groupData.player = self
        self.lineOfSight = LineOfSight(groupData.seeables, groupData.unseeables)
        self.onScreenPos.center = CENTER

        # self.audioMixer = audioMixer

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
            # if not py.mixer.get_busy():
            #     self.audioMixer.playSound('footsteps')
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
