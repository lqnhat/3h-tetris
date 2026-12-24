"""Cửa sổ game (pygame-ce): khung chương trình và vòng lặp game."""

import time

import pygame

W, H = 960, 720


# --------------------------------------------------------------------- app
class App:
    def __init__(self, surface):
        self.surf = surface
        self.running = True

    # --------------------------------------------------------------- input
    def handle(self, event, now):
        if event.type == pygame.QUIT:
            self.running = False            # ngày sau: gọi quit() để lưu ván trước khi thoát (26/12)

    # ------------------------------------------------------------- drawing
    def draw(self, now):
        self.surf.fill((62, 88, 182))       # ngày sau: nền chuyển màu theo giao diện (phần vẽ của Phát)


def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption('CUSSES')
    app, clock = App(screen), pygame.time.Clock()
    while app.running:
        now = time.monotonic()
        # ngày sau: app.update(now) (25/12)
        for event in pygame.event.get():
            app.handle(event, now)
        app.draw(now)
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()
