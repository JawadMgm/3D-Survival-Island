from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time

# Player 
player_pos = [0, 5, 0]          
gun_angle = 180                 
player_life = 5.0               
max_life = 5.0                  
stamina = 100.0                
is_sprinting = False            

#Camera 
camera_angle = 0             
camera_height = 450            
is_first_person = False       
recoil_v = 0                    # Camera recoil offset (for shooting effect)

#Game State 
is_alive = True            
is_won = False                 
is_paused = False              
start_time = time.time()       
final_time = 0                  

# Resource & Stats 
wood_count = 0                  # max 10
stone_count = 0                 # max 10
ammo_count = 30                 
kills = 0                      
GRID_LIMIT = 580             

# Visual Effect Timers 
muzzle_timer = 0              
damage_timer = 0           

# World Objects
has_house = False               # hasnt built the house yet
volcano_pos = [350, 350]        
pond_pos = [-350, -350]        

# Dynamic Object 
enemies = []                    
bullets = []                   
hit_particles = []             
trees = []                      
rocks = []                      
health_packs = []               
clouds = []                    
stars = []                      


def setup_island():

    global trees, rocks, clouds, stars, enemies, health_packs
    
    # stars in the sky
    stars = []
    for _ in range(80):
        x = random.randint(-1200, 1200)     
        y = random.randint(600, 1000)      
        z = random.randint(-1200, 1200)     
        brightness = random.random()       
        stars.append([x, y, z, brightness])
    
    # moving clouds
    clouds = []
    for _ in range(12):
        x = random.randint(-1000, 1000)     
        y = 500                             
        z = random.randint(-1000, 1000)    
        speed = random.uniform(0.1, 0.4)    
        clouds.append([x, y, z, speed])
    
    # trees (avoid volcano and pond)
    trees = []
    while len(trees) < 15:
        tx = random.randint(-480, 480)      
        tz = random.randint(-480, 480)   

        dist_volcano = math.sqrt((tx - volcano_pos[0])**2 + (tz - volcano_pos[1])**2)
        dist_pond = math.sqrt((tx - pond_pos[0])**2 + (tz - pond_pos[1])**2)

        if dist_volcano > 220 and dist_pond > 180:
            trees.append([tx, tz, True])   
    
    # rocks (avoid volcano and pond)
    rocks = []
    while len(rocks) < 15:
        rx = random.randint(-480, 480)     
        rz = random.randint(-480, 480)      
        
        dist_volcano = math.sqrt((rx - volcano_pos[0])**2 + (rz - volcano_pos[1])**2)
        dist_pond = math.sqrt((rx - pond_pos[0])**2 + (rz - pond_pos[1])**2)
        
        if dist_volcano > 220 and dist_pond > 180:
            rocks.append([rx, rz, True])    
    
    # 5 enemies 
    enemies = []
    for _ in range(5):
        ex = random.randint(-500, 500)      
        ez = random.randint(-500, 500)      
        scale = 1.0                         
        pulse = 0.01                       
        enemies.append([ex, ez, scale, pulse])
    
    # 3 health packs 
    health_packs = []
    for _ in range(3):
        hx = random.randint(-400, 400)     
        hz = random.randint(-400, 400)      
        is_available = True                
        health_packs.append([hx, hz, is_available])


def draw_ui_text(x, y, text, color=(1, 1, 1)):
    glColor3f(color[0], color[1], color[2])
    
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)  
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_hud_elements():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, 1000, 0, 800)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    # Draw Damage Flash Effect 
    if damage_timer > 0:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(1, 0, 0, 0.3) 
        glBegin(GL_QUADS)
        glVertex2f(0, 0)
        glVertex2f(1000, 0)
        glVertex2f(1000, 800)
        glVertex2f(0, 800)
        glEnd()
        glDisable(GL_BLEND)
    
    # Draw Health Bar 
    health_ratio = player_life / max_life
    
    # Color-code based on health percentage
    if health_ratio > 0.6:
        glColor3f(0, 1, 0)      # green (healthy)
    elif health_ratio > 0.3:
        glColor3f(1, 1, 0)      # yellow (warning)
    else:
        glColor3f(1, 0, 0)      # red (critical)
    
    # Draw health bar
    bar_width = health_ratio * 200
    glBegin(GL_QUADS)
    glVertex2f(10, 750)
    glVertex2f(10 + bar_width, 750)
    glVertex2f(10 + bar_width, 765)
    glVertex2f(10, 765)
    glEnd()
    
    # Stamina Bar 
    glColor3f(0, 0.6, 1)  
    stamina_width = stamina * 2  
    glBegin(GL_QUADS)
    glVertex2f(10, 730)
    glVertex2f(10 + stamina_width, 730)
    glVertex2f(10 + stamina_width, 740)
    glVertex2f(10, 740)
    glEnd()
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def draw_3d_world():

    # Volcano
    glColor3f(1.0, 0.2, 0.0)  
    glPushMatrix()
    glTranslatef(volcano_pos[0], 0.1, volcano_pos[1])
    
    # lava pool
    glBegin(GL_QUADS)
    glVertex3f(-120, 0, -120)
    glVertex3f(120, 0, -120)
    glVertex3f(120, 0, 120)
    glVertex3f(-120, 0, 120)
    glEnd()
    
    #  volcano cone
    glColor3f(0.3, 0.1, 0.0)  
    glRotatef(-90, 1, 0, 0)   
    gluCylinder(gluNewQuadric(), 130, 80, 45, 20, 20)  # (base, top, height, slices, stacks)
    glPopMatrix()
    
    # Draw Pond 
    glColor3f(0.3, 0.7, 0.9) 
    glPushMatrix()
    glTranslatef(pond_pos[0], 0.1, pond_pos[1])
    
    # Draw water surface 
    glBegin(GL_QUADS)
    glVertex3f(-100, 0, -100)
    glVertex3f(100, 0, -100)
    glVertex3f(100, 0, 100)
    glVertex3f(-100, 0, 100)
    glEnd()
    glPopMatrix()
    
    # Draw Ground Plane
    glBegin(GL_QUADS)
    glColor3f(0.1, 0.2, 0.1)  
    glVertex3f(-600, 0, -600)
    glVertex3f(600, 0, -600)
    glVertex3f(600, 0, 600)
    glVertex3f(-600, 0, 600)
    glEnd()
    
    # Draw Stars 
    glPointSize(2)
    glBegin(GL_POINTS)
    for s in stars:
        # Use star's brightness value for twinkling
        glColor3f(s[3], s[3], s[3])  
        glVertex3f(s[0], s[1], s[2])
    glEnd()
    
    # Draw Clouds 
    for c in clouds:
        glPushMatrix()
        glTranslatef(c[0], c[1], c[2])
        glColor3f(0.2, 0.2, 0.4)  
        gluSphere(gluNewQuadric(), 45, 12, 12)  # (radius, slices, stacks)
        glPopMatrix()
    
    #Draw Moon
    glColor3f(0.9, 0.9, 1.0)  
    glPushMatrix()
    glTranslatef(0, 350, -950)  
    gluSphere(gluNewQuadric(), 85, 25, 25)
    glPopMatrix()
    
    # Player Character
    glPushMatrix()
    glTranslatef(player_pos[0], 0, player_pos[2])
    glRotatef(gun_angle, 0, 1, 0) 
    
    # player down if dead or won
    if not is_alive or is_won:
        glRotatef(90, 1, 0, 0)
    
    # body 
    glColor3f(0.5, 0.0, 0.5)
    glPushMatrix()
    glScalef(12, 22, 8)  
    glutSolidCube(1)
    glPopMatrix()
    
    # left leg 
    glColor3f(1.0, 1.0, 0.0)
    glPushMatrix()
    glTranslatef(-4, -14, 0)
    glScalef(4, 10, 4)
    glutSolidCube(1)
    glPopMatrix()
    
    # right leg 
    glPushMatrix()
    glTranslatef(4, -14, 0)
    glScalef(4, 10, 4)
    glutSolidCube(1)
    glPopMatrix()
    
    # head 
    glColor3f(0.1, 0.1, 0.1)
    glPushMatrix()
    glTranslatef(0, 18, 0)
    gluSphere(gluNewQuadric(), 7, 20, 20)
    glPopMatrix()
    
    # gun 
    glColor3f(0.7, 0.7, 0.7)
    glPushMatrix()
    glTranslatef(6, 6, 3)  
    gluCylinder(gluNewQuadric(), 2, 1.5, 22, 10, 10) 
    
    # Draw muzzle flash if recently fired
    if muzzle_timer > 0:
        glTranslatef(0, 0, 22)  
        glColor3f(1, 1, 0)      
        gluSphere(gluNewQuadric(), 6, 10, 10)
    glPopMatrix()
    glPopMatrix()  
    
    # House (if built)
    if has_house:
        glPushMatrix()
        glTranslatef(0, 30, 0) 
        
        # house body
        glColor3f(0.4, 0.2, 0.1)
        glutSolidCube(60)
        
        #  roof (red cone)
        glTranslatef(0, 30, 0)
        glColor3f(0.5, 0.1, 0)
        glRotatef(-90, 1, 0, 0)
        glutSolidCone(50, 45, 4, 1)
        glPopMatrix()
    
    # Draw Enemies 
    for e in enemies:
        glPushMatrix()
        glTranslatef(e[0], 12, e[1])
        glScalef(e[2], e[2], e[2])  # Apply breathing
        glColor3f(0.8, 0, 0)      
        gluSphere(gluNewQuadric(), 12, 16, 16)
        glPopMatrix()
    
    # Draw Trees 
    for t in trees:
        if t[2]:  # Only draw if tree is visible (not collected)
            glPushMatrix()
            glTranslatef(t[0], 0, t[1])
            
            # Draw trunk 
            glColor3f(0.4, 0.2, 0.1)
            glRotatef(-90, 1, 0, 0)
            gluCylinder(gluNewQuadric(), 6, 6, 40, 10, 10)
            
            # Draw leaves 
            glTranslatef(0, 0, 40)
            glColor3f(0.0, 0.5, 0.0)
            gluSphere(gluNewQuadric(), 20, 12, 12)
            glPopMatrix()
    
    # Draw Rocks 
    for r in rocks:
        if r[2]:  # Only draw if rock is visible (not collected)
            glPushMatrix()
            glTranslatef(r[0], 10, r[1])
            glColor3f(0.5, 0.5, 0.5)  
            glutSolidCube(20)
            glPopMatrix()
    
    # Draw Bullets 
    for b in bullets:
        glPushMatrix()
        glTranslatef(b[0], 12, b[1])
        glColor3f(1, 1, 0)  
        glutSolidCube(6)
        glPopMatrix()
    
    # Draw Hit Particles 
    for p in hit_particles:
        glPushMatrix()
        glTranslatef(p[0], p[1], p[2])
        glColor3f(1, 0.5, 0)  
        glutSolidCube(2)
        glPopMatrix()
    
    # Draw Health Packs 
    for hp in health_packs:
        if hp[2]:  # only if health pack is available
            glPushMatrix()
            glTranslatef(hp[0], 5, hp[1])
            glColor3f(1, 1, 1)  
            glutSolidCube(10)
            glPopMatrix()

def mouse_handler(button, state, x, y):
    global bullets, ammo_count, muzzle_timer, recoil_v, is_first_person
    
    # Left mouse button - Shoot
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        if not is_paused and is_alive and ammo_count > 0:                 # Check if game is active and player has ammo
            bullets.append([player_pos[0], player_pos[2], gun_angle])     # Create new bullet at player position with current gun angle
            ammo_count -= 1                                        
            muzzle_timer = 3   # Show muzzle flash for 3 frames
            recoil_v = 15      # Camera recoil kick
    
    # Right mouse button - Toggle camera mode
    elif button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        is_first_person = not is_first_person

def special_handler(key, x, y):
    global camera_angle, camera_height

    if key == GLUT_KEY_LEFT:
        camera_angle += 5       
    elif key == GLUT_KEY_RIGHT:
        camera_angle -= 5      
    elif key == GLUT_KEY_UP:
        camera_height += 10    
    elif key == GLUT_KEY_DOWN:
        camera_height -= 10     

def keyboard_handler(key, x, y):
    global player_pos, gun_angle, is_alive, is_won, is_paused
    global wood_count, stone_count, has_house, is_sprinting
    global stamina, final_time
    
    # Reset Game 
    if key in [b'r', b'R']:
        reset_game()
        return
    
    # Pause Game 
    if key in [b'p', b'P']:
        if not is_won and is_alive:
            is_paused = not is_paused
        return
    
    # Sprint
    if key in [b'f', b'F']:
        is_sprinting = not is_sprinting
    
    # Don't process movement if game is not active
    if not is_alive or is_won or is_paused:
        return
    
    # Movement Speed
    # Check if player is in water (pond area)
    dist_to_pond = math.sqrt(
        (player_pos[0] - pond_pos[0])**2 + 
        (player_pos[2] - pond_pos[1])**2
    )
    
    # Base speed: normal on land, slow in water
    if dist_to_pond > 110:
        base_speed = 12  # Normal speed
    else:
        base_speed = 4   # Slow in water
    
    # Apply sprint multiplier if sprinting with stamina
    if is_sprinting and stamina > 0:
        base_speed *= 1.8      # 80% faster
        stamina -= 0.6         # Drain stamina
    else:
        is_sprinting = False   # Can't sprint without stamina
        stamina = min(100.0, stamina + 0.3)  # Regenerate stamina
    
    # New Position
    # Convert gun angle to radians for trigonometry
    rad = math.radians(gun_angle)
    # Current position
    nx = player_pos[0]
    nz = player_pos[2]
    
    # Movement Keys 
    if key in [b'w', b'W']: 
        nx += math.sin(rad) * base_speed
        nz += math.cos(rad) * base_speed
    
    if key in [b's', b'S']:  
        nx -= math.sin(rad) * base_speed
        nz -= math.cos(rad) * base_speed
    
    if key in [b'a', b'A']:  
        gun_angle += 10
    
    if key in [b'd', b'D']:  
        gun_angle -= 10
    
    # Apply Movement (with boundary check) 
    if abs(nx) < GRID_LIMIT:
        player_pos[0] = nx
    
    if abs(nz) < GRID_LIMIT:
        player_pos[2] = nz
    
    # Resource Gathering 
    if key in [b'e', b'E']:
        # Check trees
        for t in trees:
            if t[2] and wood_count < 10:  # If tree exists and not at limit
                # Calculate distance to tree
                dist = math.sqrt(
                    (player_pos[0] - t[0])**2 + 
                    (player_pos[2] - t[1])**2
                )
                # If close enough, collect
                if dist < 65:
                    t[2] = False       # Hide tree
                    wood_count += 1    # Add wood
        # Check rocks
        for r in rocks:
            if r[2] and stone_count < 10:  # If rock exists and not at limit
                # Calculate distance to rock
                dist = math.sqrt(
                    (player_pos[0] - r[0])**2 + 
                    (player_pos[2] - r[1])**2
                )
                
                # If close enough, collect
                if dist < 65:
                    r[2] = False        # Hide rock
                    stone_count += 1    # Add stone
    
    #  Win Condition 
    if wood_count >= 10 and stone_count >= 10 and not is_won:
        has_house = True                      
        is_won = True                       
        final_time = int(time.time() - start_time)  

def idle():
    global player_life, is_alive, recoil_v, muzzle_timer, damage_timer
    global kills, ammo_count, hit_particles, bullets, enemies
    global stars, clouds
    
    # Don't update game if not active
    if not is_alive or is_won or is_paused:
        glutPostRedisplay()
        return
    
    # Update Visual Effect Timers 
    recoil_v *= 0.8 
    
    if muzzle_timer > 0:
        muzzle_timer -= 1 
    
    if damage_timer > 0:
        damage_timer -= 1  
    
    # Update Star Twinkling 
    for s in stars:
        s[3] = random.random()  
    
    # Update Cloud Movement
    for c in clouds:
        c[0] += c[3] 
        if c[0] > 1200:
            c[0] = -1200
    
    # Volcano Damage 
    dist_to_volcano = math.sqrt(
        (player_pos[0] - volcano_pos[0])**2 + 
        (player_pos[2] - volcano_pos[1])**2
    )
    # If player is too close, take damage
    if dist_to_volcano < 140:
        player_life -= 0.08     
        damage_timer = 5        
    
    # Health Pack Collection 
    for hp in health_packs:
        if hp[2]:  
            dist = math.sqrt(
                (player_pos[0] - hp[0])**2 + 
                (player_pos[2] - hp[1])**2
            )
            
            # If close enough, collect it
            if dist < 40:
                hp[2] = False  
                player_life = min(5.0, player_life + 2.0) 
    
    # Enemy AI & Collision 
    for e in enemies:
        dx = player_pos[0] - e[0]
        dz = player_pos[2] - e[1]
        dist = math.sqrt(dx**2 + dz**2)
        
        # Move enemy toward player
        if dist > 0:
            e[0] += (dx / dist) * 0.05  
            e[1] += (dz / dist) * 0.05  
        
        # Check if enemy touches player
        if dist < 20:
            player_life -= 1        
            damage_timer = 10       
            # Respawn enemy at random location
            e[0] = random.randint(-500, 500)
            e[1] = random.randint(-500, 500)
    
    # Bullet Movement & Collision 
    for b in bullets[:]:  
        rad = math.radians(b[2])
        b[0] += math.sin(rad) * 22  
        b[1] += math.cos(rad) * 22  

        for e in enemies: 
            dist = math.sqrt((b[0] - e[0])**2 + (b[1] - e[1])**2)    
            
            # If hit 
            if dist < 30:
                # create Hit Particles 
                for _ in range(5):
                    vx = random.uniform(-2, 2)
                    vy = 2  
                    vz = random.uniform(-2, 2)
                    lifetime = 15
                    # Add particle at enemy position
                    hit_particles.append([e[0], 12, e[1], vx, vy, vz, lifetime])
                
                #  Update Game Stats
                kills += 1         
                ammo_count += 5   
                # Respawn enemy at random location
                e[0] = random.randint(-500, 500)
                e[1] = random.randint(-500, 500)
                # Remove bullet
                bullets.remove(b)
                break  
    
    # Update Hit Particles
    for p in hit_particles[:]:  
        p[0] += p[3]  
        p[1] += p[4]  
        p[2] += p[5]  
        p[6] -= 1
        if p[6] <= 0:
            hit_particles.remove(p)
    
    # Check Death 
    if player_life <= 0:
        is_alive = False
    glutPostRedisplay()

def reset_game():

    global player_life, is_alive, is_won, is_paused
    global player_pos, wood_count, stone_count, ammo_count
    global kills, start_time, bullets, gun_angle, final_time
    global has_house, stamina, is_sprinting

    player_life = 5
    is_alive = True
    is_won = False
    is_paused = False
    wood_count = 0
    stone_count = 0
    ammo_count = 30
    kills = 0
    final_time = 0
    stamina = 100.0
    is_sprinting = False
    has_house = False
    start_time = time.time()
    player_pos = [0, 5, 0]
    gun_angle = 180
    bullets = []
    setup_island()


def display():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glClearColor(0.0, 0.1, 0.3, 1)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(65, 1.25, 0.1, 3000)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    if is_first_person:
        rad = math.radians(gun_angle)
        cam_x = player_pos[0]
        cam_y = 25 + recoil_v 
        cam_z = player_pos[2]
        target_x = player_pos[0] + math.sin(rad)
        target_y = 25 + recoil_v
        target_z = player_pos[2] + math.cos(rad)
        
        gluLookAt(
            cam_x, cam_y, cam_z,        
            target_x, target_y, target_z, 
            0, 1, 0                     
        )
    else:
        c_rad = math.radians(camera_angle)
        cam_x = math.sin(c_rad) * 900
        cam_y = camera_height
        cam_z = math.cos(c_rad) * 900

        gluLookAt(
            cam_x, cam_y, cam_z, 
            0, 0, 0,               
            0, 1, 0               
        )
    
    # Draw Everything 
    draw_3d_world()    
    draw_hud_elements() 

    if is_won:
        dur = final_time  
    else:
        dur = int(time.time() - start_time)  
    
    draw_ui_text(10, 775, "LIFE STATUS")
    draw_ui_text(10, 710, f"STAMINA: {int(stamina)}% (Toggle F to Sprint)")
    draw_ui_text(10, 680, f"WOOD: {wood_count}/10 | STONE: {stone_count}/10 (Gather with E)")
    draw_ui_text(750, 770, f"KILLS: {kills} | AMMO: {ammo_count}")
    draw_ui_text(750, 740, f"TIME: {dur}s")
    
    if is_paused:
        draw_ui_text(420, 450, "PAUSED", color=(1, 1, 0))
    
    if is_won:
        draw_ui_text(300, 450, f"MISSION COMPLETE! FINAL TIME: {dur}s", color=(0, 1, 0))
    
    if not is_alive:
        draw_ui_text(380, 400, "GAME OVER - Press R", color=(1, 0, 0))
    
    glutSwapBuffers()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(1000, 800)
    glutCreateWindow(b"3D Survival Pro: Mission Island")
    glEnable(GL_DEPTH_TEST)
    glutDisplayFunc(display)           
    glutKeyboardFunc(keyboard_handler) 
    glutSpecialFunc(special_handler)   
    glutMouseFunc(mouse_handler)      
    glutIdleFunc(idle)                
    setup_island()
    glutMainLoop()

if __name__ == "__main__":
    main()