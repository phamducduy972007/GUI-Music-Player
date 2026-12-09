import os
import random
import sys
import pygame

# Constants
WIN_WIDTH, WIN_HEIGHT = 900, 550
TOP_COLOR = (30, 177, 250)
BOTTOM_COLOR = (29, 77, 181)
WHITE, BLACK, YELLOW = (255, 255, 255), (0, 0, 0), (255, 255, 0)

ALBUM_SIZE = 240
ALBUM_X = [20, 275, 20, 275]
ALBUM_Y = [20, 20, 275, 275]
ALBUMS_PER_PAGE = 4

TRACK_X = 550
TRACK_START_Y = 90
TRACK_GAP = 35

# Rectangles: (x, y, width, height)
SHUFFLE_RECT = (550, 338, 140, 28)
REPEAT_RECT = (710, 338, 140, 28)
BAR_RECT = (550, 405, 300, 8)
PREV_RECT = (550, 455, 45, 45)
PAUSE_RECT = (680, 455, 45, 45)
NEXT_RECT = (800, 455, 45, 45)
VOL_RECT = (610, 522, 240, 8)
PAGE_PREV_RECT = (20, 522, 35, 24)
PAGE_NEXT_RECT = (170, 522, 35, 24)

GENRE = {"POP": 1, "CLASSIC": 2, "JAZZ": 3, "ROCK": 4}
GENRE_NAMES = {number: name for name, number in GENRE.items()}
REPEAT_MODES = ["OFF", "ONE", "ALL"]

# State
albums = []
selected_album = None
playing_album = None
playing_track = None
is_paused = False
shuffle_on = False
repeat_mode = "ALL"
page = 0
song_length = 0
error_message = ""

font = None
images = {}


class Track:
    def __init__(self, title, location):
        self.title = title
        self.location = location


class Album:
    def __init__(self, title, artist, genre, artwork, tracks):
        self.title = title
        self.artist = artist
        self.genre = genre
        self.artwork = artwork
        self.tracks = tracks


# ---------- Setup ----------
def init():
    global font 
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((WIN_WIDTH, WIN_HEIGHT))
    pygame.display.set_caption("GUI Music Player")
    font = pygame.font.SysFont(None, 24)

    for name in ("pre", "pause", "unpause", "next"):
        image = pygame.image.load(f"images/{name}.png").convert_alpha()
        images[name] = pygame.transform.smoothscale(image, PREV_RECT[2:])
    return screen


def draw_background(screen):
    y = 0
    while y < WIN_HEIGHT:
        ratio = y / WIN_HEIGHT
        r = int(TOP_COLOR[0] + (BOTTOM_COLOR[0] - TOP_COLOR[0]) * ratio)
        g = int(TOP_COLOR[1] + (BOTTOM_COLOR[1] - TOP_COLOR[1]) * ratio)
        b = int(TOP_COLOR[2] + (BOTTOM_COLOR[2] - TOP_COLOR[2]) * ratio)
        pygame.draw.line(screen, (r, g, b), (0, y), (WIN_WIDTH, y))
        y += 1


def load_albums(filename="albums.txt"):
    albums.clear()
    with open(filename, "r", encoding="utf-8") as f:
        num_albums = int(f.readline().strip())

        for _ in range(num_albums):
            title = f.readline().strip()
            artist = f.readline().strip()
            genre = int(f.readline().strip())
            artwork_file = f.readline().strip()

            image = pygame.image.load(f"images/{artwork_file}").convert()
            artwork = pygame.transform.smoothscale(image, (ALBUM_SIZE, ALBUM_SIZE))

            num_tracks = int(f.readline().strip())
            tracks = []
            for _ in range(num_tracks):
                track_title = f.readline().strip()
                track_path = f.readline().strip()
                tracks.append(Track(track_title, track_path))

            albums.append(Album(title, artist, genre, artwork, tracks))


# ---------- Playback ----------
def start_track(album_index, track_index):
    global selected_album, playing_album, playing_track
    global is_paused, song_length, error_message
    location = albums[album_index].tracks[track_index].location
    pygame.mixer.music.stop()
    is_paused = False
    try:
        pygame.mixer.music.load(location)
        song_length = pygame.mixer.Sound(location).get_length()
        pygame.mixer.music.play()
    except (pygame.error, FileNotFoundError) as e:
        print("Unable to play the song:", location, e)
        error_message = "Cannot play: " + albums[album_index].tracks[track_index].title
        playing_album = playing_track = None
        return
    error_message = ""
    selected_album = playing_album = album_index
    playing_track = track_index


def change_track(step):
    if playing_track is None:
        return
    count = len(albums[playing_album].tracks)
    if shuffle_on and count > 1:
        new_track = random.choice([i for i in range(count) if i != playing_track])
    else:
        new_track = (playing_track + step) % count
    start_track(playing_album, new_track)


def toggle_pause():
    global is_paused
    if playing_track is None:
        return
    if is_paused:
        pygame.mixer.music.unpause()
    else:
        pygame.mixer.music.pause()
    is_paused = not is_paused


def set_volume(value):
    pygame.mixer.music.set_volume(max(0.0, min(1.0, value)))


def update():
    """Move on when the current song has finished."""
    global playing_album, playing_track
    if playing_track is None or is_paused or pygame.mixer.music.get_busy():
        return
    last = len(albums[playing_album].tracks) - 1
    if repeat_mode == "ONE":
        start_track(playing_album, playing_track)
    elif repeat_mode == "OFF" and not shuffle_on and playing_track == last:
        playing_album = playing_track = None
    else:
        change_track(1)


# ---------- Drawing ----------
def mouse_over(rect):
    return pygame.Rect(rect).collidepoint(pygame.mouse.get_pos())


def album_slots():
    """Return (album index, rectangle) for each album on the current page."""
    start = page * ALBUMS_PER_PAGE
    count = len(albums[start:start + ALBUMS_PER_PAGE])
    return [(start + s, (ALBUM_X[s], ALBUM_Y[s], ALBUM_SIZE, ALBUM_SIZE)) for s in range(count)]


def track_rect(index):
    return (TRACK_X - 8, TRACK_START_Y + index * TRACK_GAP, 338, TRACK_GAP - 4)


def page_count():
    return max(1, (len(albums) + ALBUMS_PER_PAGE - 1) // ALBUMS_PER_PAGE)


def draw_text(screen, text, x, y, color=WHITE):
    screen.blit(font.render(text, True, color), (x, y))


def draw_button(screen, text, rect):
    color = (50, 100, 190) if mouse_over(rect) else (20, 50, 120)
    pygame.draw.rect(screen, color, rect, border_radius=6)
    draw_text(screen, text, rect[0] + 10, rect[1] + rect[3] // 2 - 8)


def draw_bar(screen, rect, ratio):
    x, y, w, h = rect
    pygame.draw.rect(screen, (200, 200, 200), rect)
    pygame.draw.rect(screen, YELLOW, (x, y, int(w * max(0, min(1, ratio))), h))


def format_time(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def draw_albums(screen):
    for index, rect in album_slots():
        screen.blit(albums[index].artwork, rect[:2])
        border = pygame.Rect(rect).inflate(6, 6)
        if index == selected_album:
            pygame.draw.rect(screen, WHITE, border, 3)
        elif mouse_over(rect):
            pygame.draw.rect(screen, YELLOW, border, 3)
    draw_button(screen, "<", PAGE_PREV_RECT)
    draw_text(screen, f"Page {page + 1}/{page_count()}", 75, 526)
    draw_button(screen, ">", PAGE_NEXT_RECT)


def draw_track_list(screen):
    if selected_album is None:
        draw_text(screen, "Select an album", TRACK_X, 30)
        return
    album = albums[selected_album]
    draw_text(screen, album.title, TRACK_X, 25)
    draw_text(screen, f"{album.artist} - {GENRE_NAMES.get(album.genre, '?')}",
              TRACK_X, 50, (210, 230, 255))
    for i, track in enumerate(album.tracks):
        rect = track_rect(i)
        if mouse_over(rect):
            pygame.draw.rect(screen, (120, 200, 255), rect, border_radius=6)
        playing = playing_album == selected_album and playing_track == i
        draw_text(screen, track.title, TRACK_X, rect[1] + 8, YELLOW if playing else BLACK)


def draw_player(screen):
    draw_button(screen, "Shuffle: " + ("ON" if shuffle_on else "OFF"), SHUFFLE_RECT)
    draw_button(screen, "Repeat: " + repeat_mode, REPEAT_RECT)
    if error_message:
        draw_text(screen, error_message, TRACK_X, 375, YELLOW)
    if playing_track is not None:
        title = albums[playing_album].tracks[playing_track].title
        draw_text(screen, "Now playing: " + title, TRACK_X, 375) if is_paused == False else draw_text(screen, "Stop playing: " + title, TRACK_X, 375)
        elapsed = max(0, pygame.mixer.music.get_pos() / 1000)
        draw_bar(screen, BAR_RECT, elapsed / song_length if song_length else 0)
        draw_text(screen, f"{format_time(elapsed)} / {format_time(song_length)}", TRACK_X, 422)
        screen.blit(images["pre"], PREV_RECT[:2])
        screen.blit(images["unpause" if is_paused else "pause"], PAUSE_RECT[:2])
        screen.blit(images["next"], NEXT_RECT[:2])
    draw_text(screen, "Vol", TRACK_X, VOL_RECT[1] - 4)
    draw_bar(screen, VOL_RECT, pygame.mixer.music.get_volume())


def draw(screen):
    draw_background(screen)
    draw_albums(screen)
    draw_track_list(screen)
    draw_player(screen)
    pygame.display.flip()


# ---------- Input ----------
def handle_mouse_click():
    global selected_album, shuffle_on, repeat_mode, page
    if mouse_over(SHUFFLE_RECT):
        shuffle_on = not shuffle_on
    elif mouse_over(REPEAT_RECT):
        repeat_mode = REPEAT_MODES[(REPEAT_MODES.index(repeat_mode) + 1) % len(REPEAT_MODES)]
    elif mouse_over(PAGE_PREV_RECT):
        page = max(0, page - 1)
    elif mouse_over(PAGE_NEXT_RECT):
        page = min(page_count() - 1, page + 1)
    elif mouse_over(pygame.Rect(VOL_RECT).inflate(0, 12)):
        set_volume((pygame.mouse.get_pos()[0] - VOL_RECT[0]) / VOL_RECT[2])
    elif playing_track is not None and mouse_over(PREV_RECT):
        change_track(-1)
    elif playing_track is not None and mouse_over(PAUSE_RECT):
        toggle_pause()
    elif playing_track is not None and mouse_over(NEXT_RECT):
        change_track(1)
    else:
        for index, rect in album_slots():
            if mouse_over(rect):
                selected_album = index
                return
        if selected_album is not None:
            for i in range(len(albums[selected_album].tracks)):
                if mouse_over(track_rect(i)):
                    start_track(selected_album, i)
                    return


def handle_key(key):
    if key == pygame.K_SPACE:
        toggle_pause()
    elif key == pygame.K_RIGHT:
        change_track(1)
    elif key == pygame.K_LEFT:
        change_track(-1)
    elif key == pygame.K_UP:
        set_volume(pygame.mixer.music.get_volume() + 0.1)
    elif key == pygame.K_DOWN:
        set_volume(pygame.mixer.music.get_volume() - 0.1)


def main():
    screen = init()
    load_albums()
    clock = pygame.time.Clock()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                handle_mouse_click()
            elif event.type == pygame.KEYDOWN:
                handle_key(event.key)
        update()
        draw(screen)
        clock.tick(60)


if __name__ == "__main__":
    main()