import pygame

from src.entities import Soldier
from src.settings import BG_COLOR, FPS, PLAYER_SPEED, SCREEN_HEIGHT, SCREEN_WIDTH

pygame.init()

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()

player = Soldier(200, 200, 2, PLAYER_SPEED)

moving_left = False
moving_right = False
jump = False

running = True
while running:
    clock.tick(FPS)

    player.update_animation()
    player.move(moving_left, moving_right, jump)

    if moving_left or moving_right:
        player.update_action(1)
    else:
        player.update_action(0)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_a:
                moving_left = True
            if event.key == pygame.K_d:
                moving_right = True
            if event.key == pygame.K_w or event.key == pygame.K_SPACE:
                jump = True

        if event.type == pygame.KEYUP:
            if event.key == pygame.K_a:
                moving_left = False
            if event.key == pygame.K_d:
                moving_right = False
            if event.key == pygame.K_w or event.key == pygame.K_SPACE:
                jump = False

    screen.fill(BG_COLOR)
    pygame.draw.line(screen, (255, 0, 0), (0, 300), (SCREEN_WIDTH, 300))
    player.draw(screen)
    pygame.display.update()

pygame.quit()
