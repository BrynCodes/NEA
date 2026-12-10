from enum import Enum, auto
from math import radians, cos
from random import randint, choice, uniform

from NEA_Constants import *
from NEA_Characters import Character


FILEPATH = ASSETSPATH / 'HUD'

from pygame import Vector2 as vect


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


class AlertSignal(py.sprite.Sprite):

    def __init__(self, character, *groups):
        super().__init__(*groups)

        self.exlamation = py.image.load(FILEPATH / 'exlamation.png').convert_alpha()
        self.question = py.image.load(FILEPATH / 'question.png').convert_alpha()
        self.ogImage = self.exlamation.copy()
        self.image = self.exlamation.copy()
        self.dt = None
        self.ySort = 1000
        self.properties = []
        self.character = character
        self.rect = self.image.get_frect(center=character.onScreenPos.midtop + vect(-40, -12))
        self.onScreenPos = self.rect.copy()
        self.hidden = False
        self.blank = py.Surface((64, 8), py.SRCALPHA)

    def applyVisibility(self):
        if self.character.hidden:
            self.image = self.blank
        else:
            self.image = self.ogImage.copy()

    def updateScreenPos(self, offset):
        self.onScreenPos.center = self.character.onScreenPos.midtop + vect(-40, -12)
        self.applyVisibility()
        return self.onScreenPos

    def update(self, dt):
        self.dt = dt

        if self.character.getInvestigating() and not self.character.getAlerted():
            self.ogImage = self.question.copy()
        else:
            self.ogImage = self.exlamation.copy()

            self.image.set_alpha(self.character.getAlerted())


class HealthBar(py.sprite.Sprite):

    def __init__(self, character, *groups):
        super().__init__(*groups)

        self.ogImage = py.Surface((64, 8)).convert_alpha()
        self.image = self.ogImage.copy()
        self.image.fill('#848484')
        self.dt = None
        self.ySort = 1000
        self.properties = []
        self.character = character
        self.rect = self.image.get_frect(center=character.onScreenPos.midtop + vect(0, -12))
        self.onScreenPos = self.rect.copy()
        self.displayedHealth = self.character.getHealth('percent')
        self.hidden = False
        self.blank = py.Surface((64, 8), py.SRCALPHA)
        self.showHealth()

    def showHealth(self):
        self.image = self.ogImage.copy()
        py.draw.rect(self.image, '#00000000', (2, 2, 60, 4))
        py.draw.rect(self.image, 'red', (2, 2, 60 * self.displayedHealth, 4))

    def applyVisibility(self):
        if self.character.hidden:
            self.image = self.blank
        else:
            self.showHealth()

    def updateScreenPos(self, offset):
        self.onScreenPos.center = self.character.onScreenPos.midtop + vect(0, -12)
        self.applyVisibility()
        return self.onScreenPos

    def update(self, dt):
        self.dt = dt
        targetHealth = self.character.getHealth('percent')
        if targetHealth > self.displayedHealth:
            self.displayedHealth = min(targetHealth, self.displayedHealth + dt * 2)
        elif targetHealth < self.displayedHealth:
            self.displayedHealth = max(targetHealth, self.displayedHealth - dt * 2)
