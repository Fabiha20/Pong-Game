from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *

import math
import random
import sys

# ------------------------------
# Constants and global settings
# ------------------------------
WINDOW_W, WINDOW_H = 1000, 800
ASPECT = WINDOW_W / WINDOW_H

# Camera-related variables
camera_pos = (0.0, 500.0, 500.0)
cam_orbit_angle = 0.0  # horizontal orbit angle around origin for third-person
cam_height = 500.0     # z of camera in third-person mode
cam_radius = 900.0
follow_first_person = False  # toggled with right mouse button

fovY = 120.0  # Field of view
GRID_LENGTH = 600  # Length of grid half-extent
rand_var = 423

# ------------------------------
# Game state
# ------------------------------
random.seed(7)

# Player
player_pos_x = 0.0
player_pos_y = 0.0
player_angle_deg = 0.0  # 0 points along +Y
player_move_speed = 8.0
player_turn_speed = 5.0
player_alive = True

# HUD / scoring
player_life = 5
player_score = 0
bullets_missed = 0

# Bullets
bullets = []  # list of dicts: {x, y, angle_deg}
bullet_speed = 20.0
bullet_size = 16.0
bullet_cooldown_frames = 6
bullet_cooldown_counter = 0

# Enemies
NUM_ENEMIES = 5
enemies = []  # list of dicts: {x, y, base_r, phase}
enemy_speed = 2.8
enemy_touch_radius = 40.0

# Cheat modes
cheat_mode = False
cheat_vision = False
cheat_rotate_speed = 3.5
cheat_fire_angle_eps_deg = 5.0

# Game control
game_over = False

# ---------------------------------
# Utility helpers (no OpenGL calls)
# ---------------------------------

def clamp(value, vmin, vmax):
    return max(vmin, min(vmax, value))


def angle_to_vector_deg(angle_deg):
    rad = math.radians(angle_deg)
    return math.sin(rad), math.cos(rad)  # x, y on XY plane (z up)


def vector_to_angle_deg(dx, dy):
    return math.degrees(math.atan2(dx, dy))


def distance_xy(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


# ---------------------------------
# Text drawing (given)
# ---------------------------------

def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()

    # Set up an orthographic projection that matches window coordinates
    gluOrtho2D(0, WINDOW_W, 0, WINDOW_H)  # left, right, bottom, top

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    # Draw text at (x, y) in screen coordinates
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))

    # Restore original projection and modelview matrices
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


# ---------------------------------
# Scene drawing helpers
# ---------------------------------

def draw_checker_grid():
    # Dynamic checkerboard made of 4 big quads subdivided logically by color
    tile = 60
    half = GRID_LENGTH
    glBegin(GL_QUADS)
    for y in range(-half, half, tile):
        for x in range(-half, half, tile):
            is_light = ((x // tile) + (y // tile)) % 2 == 0
            if is_light:
                glColor3f(1.0, 1.0, 1.0)
            else:
                glColor3f(0.7, 0.5, 0.95)
            glVertex3f(x, y, 0)
            glVertex3f(x + tile, y, 0)
            glVertex3f(x + tile, y + tile, 0)
            glVertex3f(x, y + tile, 0)
    glEnd()


def draw_boundaries():
    # Four vertical colored walls around the checkerboard edges
    h = 160.0
    half = GRID_LENGTH

    # Left wall (blue)
    glColor3f(0.2, 0.2, 1.0)
    glBegin(GL_QUADS)
    glVertex3f(-half, -half, 0)
    glVertex3f(-half, half, 0)
    glVertex3f(-half, half, h)
    glVertex3f(-half, -half, h)
    glEnd()

    # Right wall (green)
    glColor3f(0.2, 1.0, 0.2)
    glBegin(GL_QUADS)
    glVertex3f(half, half, 0)
    glVertex3f(half, -half, 0)
    glVertex3f(half, -half, h)
    glVertex3f(half, half, h)
    glEnd()

    # Bottom wall (cyan)
    glColor3f(0.0, 0.9, 0.9)
    glBegin(GL_QUADS)
    glVertex3f(-half, -half, 0)
    glVertex3f(half, -half, 0)
    glVertex3f(half, -half, h)
    glVertex3f(-half, -half, h)
    glEnd()

    # Top wall (lime)
    glColor3f(0.2, 1.0, 0.4)
    glBegin(GL_QUADS)
    glVertex3f(half, half, 0)
    glVertex3f(-half, half, 0)
    glVertex3f(-half, half, h)
    glVertex3f(half, half, h)
    glEnd()


# ------------- Player -------------

def draw_player_model(lie_down=False):
    # Player composed of: head(sphere), body(cuboid), arms(cylinders), legs(cuboids)
    # Local origin: player center on ground; body extends along +Z
    glPushMatrix()

    if lie_down:
        glRotatef(90, 1, 0, 0)  # lay on the floor

    # Body
    glPushMatrix()
    glColor3f(0.4, 0.6, 0.3)
    glTranslatef(0, 0, 60)
    glScalef(40, 30, 120)
    glutSolidCube(1.0)
    glPopMatrix()

    # Head
    glColor3f(0.1, 0.1, 0.1)
    glPushMatrix()
    glTranslatef(0, 0, 135)
    gluSphere(gluNewQuadric(), 28, 16, 16)
    glPopMatrix()

    # Arms (cylinders)
    glColor3f(0.95, 0.85, 0.75)
    # Right arm
    glPushMatrix()
    glTranslatef(32, 0, 100)
    glRotatef(90, 0, 1, 0)
    gluCylinder(gluNewQuadric(), 10, 10, 50, 10, 1)
    glPopMatrix()
    # Left arm
    glPushMatrix()
    glTranslatef(-32, 0, 100)
    glRotatef(-90, 0, 1, 0)
    gluCylinder(gluNewQuadric(), 10, 10, 50, 10, 1)
    glPopMatrix()

    # Legs
    glColor3f(0.1, 0.2, 0.9)
    glPushMatrix()
    glTranslatef(14, 0, 20)
    glScalef(18, 18, 40)
    glutSolidCube(1.0)
    glPopMatrix()

    glPushMatrix()
    glTranslatef(-14, 0, 20)
    glScalef(18, 18, 40)
    glutSolidCube(1.0)
    glPopMatrix()

    glPopMatrix()


def draw_player():
    glPushMatrix()
    glTranslatef(player_pos_x, player_pos_y, 0)
    glRotatef(player_angle_deg, 0, 0, 1)

    # Gun: a cylinder in front
    glPushMatrix()
    glColor3f(0.85, 0.85, 0.85)
    glTranslatef(0, 35, 95)
    glRotatef(90, 1, 0, 0)
    gluCylinder(gluNewQuadric(), 6, 6, 40, 12, 1)
    glPopMatrix()

    draw_player_model(lie_down=game_over)

    glPopMatrix()


# ------------- Enemies -------------

def spawn_enemy_far_from_player():
    span = GRID_LENGTH - 80
    while True:
        ex = random.uniform(-span, span)
        ey = random.uniform(-span, span)
        if distance_xy(ex, ey, player_pos_x, player_pos_y) > 250:
            break
    return {
        "x": ex,
        "y": ey,
        "base_r": 26.0,
        "phase": random.uniform(0, math.pi * 2.0),
    }


def ensure_enemies():
    while len(enemies) < NUM_ENEMIES:
        enemies.append(spawn_enemy_far_from_player())


def update_enemies():
    if game_over:
        return
    for e in enemies:
        # move towards player
        dx = player_pos_x - e["x"]
        dy = player_pos_y - e["y"]
        dist = math.hypot(dx, dy) + 1e-6
        step = enemy_speed
        e["x"] += (dx / dist) * step
        e["y"] += (dy / dist) * step

        # player collision
        if distance_xy(e["x"], e["y"], player_pos_x, player_pos_y) < enemy_touch_radius:
            on_player_hit()
            # push enemy away and respawn
            e.update(spawn_enemy_far_from_player())


def draw_enemies():
    t = glutGet(GLUT_ELAPSED_TIME) / 1000.0
    for e in enemies:
        s = 1.0 + 0.25 * math.sin(t * 2.0 + e["phase"])  # pulsate
        radius_outer = e["base_r"] * s
        radius_inner = radius_outer * 0.45

        glPushMatrix()
        glTranslatef(e["x"], e["y"], radius_outer)
        glColor3f(0.9, 0.0, 0.0)
        gluSphere(gluNewQuadric(), radius_outer, 14, 12)
        glColor3f(0.0, 0.0, 0.0)
        gluSphere(gluNewQuadric(), radius_inner, 14, 12)
        glPopMatrix()


# ------------- Bullets -------------

def fire_bullet():
    global bullet_cooldown_counter
    if game_over:
        return
    if bullet_cooldown_counter > 0:
        return
    bx, by = player_pos_x, player_pos_y
    bullets.append({"x": bx, "y": by, "angle_deg": player_angle_deg})
    bullet_cooldown_counter = bullet_cooldown_frames


def update_bullets():
    global bullets, bullets_missed, player_score
    if game_over:
        return

    updated = []
    half = GRID_LENGTH
    for b in bullets:
        vx, vy = angle_to_vector_deg(b["angle_deg"])
        b["x"] += vx * bullet_speed
        b["y"] += vy * bullet_speed

        # Out of bounds -> missed
        if abs(b["x"]) > half or abs(b["y"]) > half:
            bullets_missed += 1
            continue

        # Collision with enemy
        hit = False
        for e in enemies:
            if distance_xy(b["x"], b["y"], e["x"], e["y"]) < 30.0:
                hit = True
                player_score += 1
                e.update(spawn_enemy_far_from_player())
                break
        if hit:
            continue
        updated.append(b)
    bullets = updated


def draw_bullets():
    glColor3f(1.0, 0.3, 0.0)
    for b in bullets:
        glPushMatrix()
        glTranslatef(b["x"], b["y"], 16)
        glScalef(bullet_size, bullet_size, bullet_size)
        glutSolidCube(1.0)
        glPopMatrix()


# ------------- Game logic -------------

def on_player_hit():
    global player_life, game_over
    if game_over:
        return
    player_life -= 1
    if player_life <= 0:
        game_over = True


def reset_game():
    global player_pos_x, player_pos_y, player_angle_deg
    global player_life, player_score, bullets_missed
    global bullets, enemies, game_over
    player_pos_x = 0.0
    player_pos_y = 0.0
    player_angle_deg = 0.0
    player_life = 5
    player_score = 0
    bullets_missed = 0
    bullets = []
    enemies.clear()
    ensure_enemies()
    game_over = False


# ------------- Input handlers -------------

def keyboardListener(key, x, y):
    global player_pos_x, player_pos_y, player_angle_deg
    global cheat_mode, cheat_vision

    if key == b'w' and not game_over:
        vx, vy = angle_to_vector_deg(player_angle_deg)
        player_pos_x += vx * player_move_speed
        player_pos_y += vy * player_move_speed

    if key == b's' and not game_over:
        vx, vy = angle_to_vector_deg(player_angle_deg)
        player_pos_x -= vx * player_move_speed
        player_pos_y -= vy * player_move_speed

    if key == b'a' and not game_over:
        player_angle_deg += player_turn_speed

    if key == b'd' and not game_over:
        player_angle_deg -= player_turn_speed

    if key == b'c':
        cheat_mode = not cheat_mode

    if key == b'v':
        cheat_vision = not cheat_vision

    if key == b'r':
        reset_game()


def specialKeyListener(key, x, y):
    global cam_orbit_angle, cam_height
    # Move camera up (UP arrow key)
    if key == GLUT_KEY_UP:
        cam_height += 10.0
    # Move camera down (DOWN arrow key)
    if key == GLUT_KEY_DOWN:
        cam_height -= 10.0
        cam_height = clamp(cam_height, 120.0, 1200.0)
    # moving camera left (LEFT arrow key)
    if key == GLUT_KEY_LEFT:
        cam_orbit_angle -= 2.0
    # moving camera right (RIGHT arrow key)
    if key == GLUT_KEY_RIGHT:
        cam_orbit_angle += 2.0


def mouseListener(button, state, x, y):
    global follow_first_person
    # Left mouse button fires a bullet
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        fire_bullet()
    # Right mouse button toggles camera tracking mode
    if button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        follow_first_person = not follow_first_person


# ------------- Camera setup -------------

def compute_third_person_camera():
    ang = math.radians(cam_orbit_angle)
    cx = math.cos(ang) * cam_radius
    cy = math.sin(ang) * cam_radius
    cz = cam_height
    return cx, cy, cz


def compute_first_person_camera():
    eye_height = 130.0
    cx = player_pos_x
    cy = player_pos_y
    cz = eye_height
    return cx, cy, cz


def setupCamera():
    global camera_pos, fovY
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    # Adjust perspective; cheat vision narrows FOV in first-person cheat mode
    effective_fov = 90.0 if (follow_first_person and cheat_mode and cheat_vision) else fovY
    gluPerspective(effective_fov, ASPECT, 0.1, 3000.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    if follow_first_person:
        x, y, z = compute_first_person_camera()
        camera_pos = (x, y, z)
        vx, vy = angle_to_vector_deg(player_angle_deg)
        center_x = x + vx * 100.0
        center_y = y + vy * 100.0
        center_z = z
    else:
        x, y, z = compute_third_person_camera()
        camera_pos = (x, y, z)
        center_x, center_y, center_z = 0.0, 0.0, 0.0

    gluLookAt(x, y, z, center_x, center_y, center_z, 0, 0, 1)


# ------------- Idle update -------------

def idle():
    global bullet_cooldown_counter, player_angle_deg, game_over

    # Cheat mode: rotate and auto-fire when an enemy aligns with the gun
    if cheat_mode and not game_over:
        player_angle_deg += cheat_rotate_speed
        # Check line of sight condition
        for e in enemies:
            dx = e["x"] - player_pos_x
            dy = e["y"] - player_pos_y
            ang_to_enemy = vector_to_angle_deg(dx, dy)
            delta = (ang_to_enemy - player_angle_deg + 540.0) % 360.0 - 180.0
            if abs(delta) < cheat_fire_angle_eps_deg:
                fire_bullet()
                break

    if bullet_cooldown_counter > 0:
        bullet_cooldown_counter -= 1

    update_bullets()
    update_enemies()

    # Game over by misses
    if bullets_missed >= 10:
        game_over = True

    glutPostRedisplay()


# ------------- Rendering -------------

def showScreen():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    glViewport(0, 0, WINDOW_W, WINDOW_H)

    setupCamera()

    # Floor and boundaries
    draw_checker_grid()
    draw_boundaries()

    # Entities
    draw_enemies()
    draw_bullets()
    draw_player()

    # HUD
    draw_text(18, WINDOW_H - 30, f"Player Life Remaining: {player_life}")
    draw_text(18, WINDOW_H - 60, f"Game Score: {player_score}")
    draw_text(18, WINDOW_H - 90, f"Player Bullet Missed: {bullets_missed}")
    draw_text(18, WINDOW_H - 120, f"Mode: {'FIRST' if follow_first_person else 'THIRD'}  |  Cheat: {'ON' if cheat_mode else 'OFF'}")

    glutSwapBuffers()


# ------------- Init and main -------------

def init_game():
    ensure_enemies()


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_W, WINDOW_H)
    glutInitWindowPosition(0, 0)
    glutCreateWindow(b"Bullet Frenzy - PyOpenGL")

    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)

    init_game()
    glutMainLoop()


if __name__ == "__main__":
    main()