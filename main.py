import math
import os
import random
import pygame
import sys

# =====================================================================
# 1. CONFIGURACION GENERAL Y PARAMETROS MODIFICABLES
# =====================================================================
ANCHO_VENTANA = 800
ALTO_VENTANA = 450
FPS = 60  # Fotogramas por segundo estables para equipos de 2018

# Rutas blindadas para ejecutable (.app / .exe) y ejecucion normal
if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CARPETA_SPRITES = os.path.join(BASE_DIR, "sprites")
CARPETA_AUDIO = CARPETA_SPRITES

# Escalas proporcionales
ESCALA_PERSONAJE = 1.5
ESCALA_ZOOMIE = 1.25
ESCALA_BONBON = 1.15
ESCALA_MALDOV = 1.65             # Tamano intimidante para el Jefe Final
ESCALA_DIENTE = 0.72             # Tamano proporcional de los molares giratorios
ESCALA_HUD_ESPADA = 0.42
ESCALA_HUD_VIDA = 0.34
ESCALA_NUBES = 0.36
ESCALA_PLATAFORMAS = 0.62
ESCALA_SUELO = 0.38

# Velocidades del protagonista (pixeles por segundo)
VELOCIDAD_CAMINAR = 160
VELOCIDAD_CORRER = 320

# Fisica de salto y doble salto
GRAVEDAD = 1150
FUERZA_SALTO = -480
MAX_SALTOS = 2

# Velocidad de animaciones (segundos por fotograma)
TIEMPO_FRAME_IDLE = 0.22
TIEMPO_FRAME_WALK = 0.14
TIEMPO_FRAME_RUN = 0.07
TIEMPO_FRAME_ATTACK = 0.11
TIEMPO_FRAME_SPECIAL = 0.15
TIEMPO_FRAME_DIE = 0.24
PAUSA_POST_MUERTE = 0.35
COOLDOWN_ATAQUE = 0.22

# Sistema de combate y vida
ENERGIA_MAXIMA = 3
VIDA_MAX_PROTAGONISTA = 5
TIEMPO_INVULNERABILIDAD = 1.15
VIDA_MAX_ZOOMIE = 3
VIDA_MAX_MALDOV = 2              # Maldov muere con 2 golpes del protagonista

# Inteligencia y turnos de los Zoomies
INTERVALO_ENTRE_TURNOS = 1.10
VELOCIDAD_DESCENSO_ZOOMIE = 210
VELOCIDAD_EMBESTIDA_ZOOMIE = 290
ALCANCE_ATAQUE_ZOOMIE = 135

# Inteligencia del Jefe Final (Maldov) y sus dientes giratorios
DISTANCIA_ACTIVACION_MALDOV = 430
INTERVALO_ATAQUE_MALDOV = 1.25
TOTAL_DIENTES_ATAQUE = 3         # Maximo 3 dientes por secuencia de ataque
INTERVALO_DISPARO_DIENTE = 0.36
VELOCIDAD_DIENTE = 290

COLOR_TEXTO = (45, 45, 65)
COLOR_BASE_SUELO = (255, 255, 255)


# =====================================================================
# 2. FUNCIONES OPTIMIZADAS PARA CARGAR IMAGENES Y GESTIONAR MUSICA
# =====================================================================
def cargar_imagen(nombre_archivo, escala=1.0, tiene_transparencia=True, recortar_bordes=False):
    """
    Carga una imagen una sola vez, aplica escala proporcional sin deformar
    y la convierte al formato nativo de la pantalla para maximo rendimiento.
    """
    ruta = os.path.join(CARPETA_SPRITES, nombre_archivo)
    try:
        img = pygame.image.load(ruta)
        img = img.convert_alpha() if tiene_transparencia else img.convert()
    except FileNotFoundError:
        print(f"ERROR: No se encontro el archivo '{ruta}'.")
        print("Verifica que todas las imagenes esten dentro de la carpeta 'sprites'.")
        pygame.quit()
        sys.exit()

    if recortar_bordes and tiene_transparencia:
        area_visible = img.get_bounding_rect()
        if area_visible.width > 0 and area_visible.height > 0:
            img = img.subsurface(area_visible).copy()

    if escala != 1.0:
        ancho_orig, alto_orig = img.get_size()
        nuevo_tamano = (max(1, int(ancho_orig * escala)), max(1, int(alto_orig * escala)))
        img = pygame.transform.smoothscale(img, nuevo_tamano)

    return img


def cargar_lista_sprites(nombres_archivos, escala):
    """Carga una secuencia de sprites usando la funcion optimizada."""
    return [cargar_imagen(nombre, escala, tiene_transparencia=True) for nombre in nombres_archivos]


def cargar_pantalla_jpg_segura(nombre_archivo, color_relleno=(255, 255, 255)):
    """
    Normaliza el perfil de color de cualquier JPG en macOS a sRGB estandar,
    evita transparencias accidentales y recorta los margenes blancos laterales.
    """
    ruta = os.path.join(CARPETA_SPRITES, nombre_archivo)

    if sys.platform == "darwin" and os.path.exists(ruta):
        os.system(f'sips -m "/System/Library/ColorSync/Profiles/sRGB Profile.icc" "{ruta}" >/dev/null 2>&1')

    try:
        img_cruda = pygame.image.load(ruta)
        img_rgb = pygame.Surface(img_cruda.get_size(), depth=24)
        img_rgb.blit(img_cruda, (0, 0))
    except Exception as e:
        print(f"Aviso al cargar {nombre_archivo}: {e}")
        img_rgb = pygame.Surface((ANCHO_VENTANA, ALTO_VENTANA), depth=24)
        img_rgb.fill(color_relleno)

    w, h = img_rgb.get_size()
    y_muestra = h // 3

    x_inicio = 0
    for x in range(w // 2):
        c = img_rgb.get_at((x, y_muestra))
        if not (c.r > 242 and c.g > 242 and c.b > 242):
            x_inicio = x
            break

    x_fin = w
    for x in range(w - 1, w // 2, -1):
        c = img_rgb.get_at((x, y_muestra))
        if not (c.r > 242 and c.g > 242 and c.b > 242):
            x_fin = x + 1
            break

    ancho_util = max(1, x_fin - x_inicio)
    img_recortada = img_rgb.subsurface((x_inicio, 0, ancho_util, h)).copy()
    img_escalada = pygame.transform.smoothscale(img_recortada, (ANCHO_VENTANA, ALTO_VENTANA))

    superficie_final = pygame.Surface((ANCHO_VENTANA, ALTO_VENTANA)).convert()
    superficie_final.fill(color_relleno)
    superficie_final.blit(img_escalada, (0, 0))
    return superficie_final


class GestorMusica:
    """
    Controla las transiciones de musica del juego sin traslapes:
    - 'cielo': menu de inicio y nivel contra Zoomies (bucle).
    - 'maldov': mientras el Jefe Final Maldov esta vivo y visible en pantalla (bucle).
    - 'game_over': pantalla de derrota (una reproduccion).
    - 'victoria': pantalla de victoria (una reproduccion).
    """
    def __init__(self, carpeta_audio):
        self.carpeta = carpeta_audio
        self.disponible = False
        self.pista_actual = None
        self.pausada = False

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self.disponible = True
        except Exception as e:
            print(f"Aviso: No se pudo inicializar el audio ({e}).")

        self.rutas = {
            "cielo": self._buscar_archivo("vfx_cielo_01"),
            "maldov": self._buscar_archivo("vfx_jefe_maldov"),
            "game_over": self._buscar_archivo("vfx_game_over"),
            "victoria": self._buscar_archivo("vfx_victoria"),
        }

    def _buscar_archivo(self, nombre_base):
        for ext in (".wav", ".mp3", ".ogg", ".WAV", ".MP3", ".OGG", ""):
            candidato = os.path.join(self.carpeta, nombre_base + ext)
            if os.path.isfile(candidato):
                return candidato
        print(f"Aviso: No se encontro el audio '{nombre_base}' en '{self.carpeta}'.")
        return None

    def reproducir(self, clave, bucle=-1, volumen=0.65):
        if not self.disponible:
            return
        if self.pista_actual == clave and pygame.mixer.music.get_busy() and not self.pausada:
            return

        ruta = self.rutas.get(clave)
        if not ruta:
            self.detener()
            return

        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(ruta)
            pygame.mixer.music.set_volume(volumen)
            pygame.mixer.music.play(bucle)
            self.pista_actual = clave
            self.pausada = False
        except Exception as e:
            print(f"Error al reproducir '{clave}': {e}")

    def pausar(self):
        if self.disponible and not self.pausada and pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            self.pausada = True

    def reanudar(self):
        if self.disponible and self.pausada:
            pygame.mixer.music.unpause()
            self.pausada = False

    def detener(self):
        if self.disponible and self.pista_actual is not None:
            pygame.mixer.music.stop()
            self.pista_actual = None
            self.pausada = False


# =====================================================================
# 3. PANTALLA DE INICIO (berryknight.jpg) Y MENU DE PAUSA (pausa.png)
# =====================================================================
class PantallaInicio:
    """
    Pantalla principal de titulo 'Berry Bright Knight' con boton rosa 'Start'.
    """
    def __init__(self):
        self.imagen = cargar_pantalla_jpg_segura("berryknight.jpg", color_relleno=(255, 255, 255))

        self.rect_boton_start = pygame.Rect(
            int(ANCHO_VENTANA * 0.382),
            int(ALTO_VENTANA * 0.652),
            int(ANCHO_VENTANA * 0.236),
            int(ALTO_VENTANA * 0.148),
        )
        self.boton_hover = False

    def actualizar_hover(self, pos_mouse):
        self.boton_hover = self.rect_boton_start.collidepoint(pos_mouse)

    def fue_clic_en_start(self, pos_mouse):
        return self.rect_boton_start.collidepoint(pos_mouse)

    def dibujar(self, superficie):
        superficie.blit(self.imagen, (0, 0))

        if self.boton_hover:
            brillo = pygame.Surface(self.rect_boton_start.size, pygame.SRCALPHA)
            pygame.draw.rect(brillo, (255, 255, 255, 45), brillo.get_rect(), border_radius=12)
            pygame.draw.rect(brillo, (255, 240, 130, 220), brillo.get_rect(), 3, border_radius=12)
            superficie.blit(brillo, self.rect_boton_start.topleft)


class MenuPausa:
    """
    Gestiona:
    - El icono circular 'menu_pause.png' en la esquina superior derecha durante el juego.
    - La superposicion transparente y el cuadro 'pausa.png' con los botones
      interactivos 'Restart' y 'Exit'.
    """
    def __init__(self):
        img_icono = cargar_imagen("menu_pause.png", escala=1.0, tiene_transparencia=True, recortar_bordes=True)
        tam_icono = 36
        self.icono_pausa = pygame.transform.smoothscale(img_icono, (tam_icono, tam_icono))
        self.rect_icono = self.icono_pausa.get_rect(topright=(ANCHO_VENTANA - 14, 10))

        img_panel = cargar_imagen("pausa.png", escala=1.0, tiene_transparencia=True, recortar_bordes=True)
        alto_panel = int(ALTO_VENTANA * 0.60)
        escala_panel = alto_panel / float(img_panel.get_height())
        ancho_panel = max(1, int(img_panel.get_width() * escala_panel))
        self.panel_pausa = pygame.transform.smoothscale(img_panel, (ancho_panel, alto_panel))
        self.rect_panel = self.panel_pausa.get_rect(center=(ANCHO_VENTANA // 2, ALTO_VENTANA // 2))

        # Capa oscura semitransparente para conservar visible el juego pausado
        self.fondo_transparente = pygame.Surface((ANCHO_VENTANA, ALTO_VENTANA), pygame.SRCALPHA)
        self.fondo_transparente.fill((25, 25, 40, 125))

        # Hitboxes exactas de los botones rosas "Restart" y "Exit" dentro de pausa.png
        self.rect_restart = pygame.Rect(
            self.rect_panel.left + int(self.rect_panel.width * 0.262),
            self.rect_panel.top + int(self.rect_panel.height * 0.305),
            int(self.rect_panel.width * 0.484),
            int(self.rect_panel.height * 0.275),
        )
        self.rect_exit = pygame.Rect(
            self.rect_panel.left + int(self.rect_panel.width * 0.262),
            self.rect_panel.top + int(self.rect_panel.height * 0.635),
            int(self.rect_panel.width * 0.484),
            int(self.rect_panel.height * 0.275),
        )

        self.hover_icono = False
        self.hover_restart = False
        self.hover_exit = False

    def actualizar_hover(self, pos_mouse, esta_pausado):
        self.hover_icono = self.rect_icono.collidepoint(pos_mouse)
        if esta_pausado:
            self.hover_restart = self.rect_restart.collidepoint(pos_mouse)
            self.hover_exit = self.rect_exit.collidepoint(pos_mouse)
        else:
            self.hover_restart = False
            self.hover_exit = False

    def hay_hover_activo(self, esta_pausado):
        if esta_pausado:
            return self.hover_icono or self.hover_restart or self.hover_exit
        return self.hover_icono

    def fue_clic_en_icono(self, pos_mouse):
        return self.rect_icono.collidepoint(pos_mouse)

    def obtener_accion_clic(self, pos_mouse):
        if self.rect_restart.collidepoint(pos_mouse):
            return "RESTART"
        if self.rect_exit.collidepoint(pos_mouse):
            return "EXIT"
        if self.rect_icono.collidepoint(pos_mouse):
            return "RESUME"
        return None

    def dibujar_icono(self, superficie):
        superficie.blit(self.icono_pausa, self.rect_icono.topleft)
        if self.hover_icono:
            brillo = pygame.Surface(self.rect_icono.size, pygame.SRCALPHA)
            centro = (self.rect_icono.width // 2, self.rect_icono.height // 2)
            pygame.draw.circle(brillo, (255, 255, 255, 55), centro, self.rect_icono.width // 2)
            superficie.blit(brillo, self.rect_icono.topleft)

    def dibujar_overlay(self, superficie, fuente):
        superficie.blit(self.fondo_transparente, (0, 0))
        self.dibujar_icono(superficie)
        superficie.blit(self.panel_pausa, self.rect_panel.topleft)

        for rect_btn, activo in ((self.rect_restart, self.hover_restart), (self.rect_exit, self.hover_exit)):
            if activo:
                brillo = pygame.Surface(rect_btn.size, pygame.SRCALPHA)
                pygame.draw.rect(brillo, (255, 255, 255, 45), brillo.get_rect(), border_radius=12)
                pygame.draw.rect(brillo, (255, 245, 160, 220), brillo.get_rect(), 3, border_radius=12)
                superficie.blit(brillo, rect_btn.topleft)

        aviso = fuente.render("JUEGO PAUSADO - Presiona [ESC] o el icono para continuar", True, (255, 255, 255))
        superficie.blit(aviso, aviso.get_rect(center=(ANCHO_VENTANA // 2, self.rect_panel.bottom + 20)))


# =====================================================================
# 4. INTERFAZ VISUAL FIJA (HUD ESPADA + VIDA CONNIE + BARRA JEFE MALDOV)
# =====================================================================
class HudJuego:
    """
    Gestiona en posicion fija de pantalla (HUD):
    1) Barra de energia de espada de Connie (hud_espada_01..04.png).
    2) Barra de vida de Connie con 5 corazones (hud_health.png).
    3) Barra de vida de Maldov generada a partir de hud_health_enemy.png.
    """
    def __init__(self, x, y):
        archivos_hud_espada = [
            "hud_espada_01.png",  # 0/3
            "hud_espada_02.png",  # 1/3
            "hud_espada_03.png",  # 2/3
            "hud_espada_04.png",  # 3/3
        ]
        self.estados_hud_espada = cargar_lista_sprites(archivos_hud_espada, ESCALA_HUD_ESPADA)
        self.pos_espada = (x, y)
        self.temporizador_brillo = 0.0

        tira_corazones = cargar_imagen("hud_health.png", escala=1.0, tiene_transparencia=True)
        ancho_segmento = tira_corazones.get_width() // 4
        alto_segmento = tira_corazones.get_height()
        corazon_base = tira_corazones.subsurface((0, 0, ancho_segmento, alto_segmento)).copy()

        bounds = corazon_base.get_bounding_rect()
        if bounds.width > 0 and bounds.height > 0:
            corazon_base = corazon_base.subsurface(bounds).copy()

        nuevo_ancho = max(1, int(corazon_base.get_width() * ESCALA_HUD_VIDA))
        nuevo_alto = max(1, int(corazon_base.get_height() * ESCALA_HUD_VIDA))
        self.corazon_lleno = pygame.transform.smoothscale(corazon_base, (nuevo_ancho, nuevo_alto))

        self.corazon_vacio = self.corazon_lleno.copy()
        self.corazon_vacio.fill((80, 80, 95, 95), special_flags=pygame.BLEND_RGBA_MULT)

        ancho_barra_espada = self.estados_hud_espada[0].get_width()
        self.pos_vida = (x + ancho_barra_espada + 14, y + 3)
        self.espacio_entre_corazones = 4

        self.estados_barra_maldov = self._generar_estados_barra_jefe_desde_sprite(
            alto_objetivo=self.corazon_lleno.get_height()
        )

    def _generar_estados_barra_jefe_desde_sprite(self, alto_objetivo):
        base = cargar_imagen("hud_health_enemy.png", escala=1.0, tiene_transparencia=True, recortar_bordes=True)
        w, h = base.get_size()

        color_rojo = base.get_at((int(w * 0.25), int(h * 0.50)))
        color_blanco = base.get_at((int(w * 0.78), int(h * 0.50)))

        barra_mitad = base.copy()
        barra_llena = base.copy()
        barra_vacia = base.copy()

        for px in range(w):
            for py in range(h):
                c = base.get_at((px, py))
                if c.a > 128:
                    if c.r > 200 and c.g > 200 and c.b > 200:
                        barra_llena.set_at((px, py), color_rojo)
                    elif c.r > 110 and c.r > c.g + 45 and c.r > c.b + 45:
                        barra_vacia.set_at((px, py), color_blanco)

        escala = alto_objetivo / float(h)
        tam_final = (max(1, int(w * escala)), max(1, int(h * escala)))

        return [
            pygame.transform.smoothscale(barra_vacia, tam_final),  # 0/2
            pygame.transform.smoothscale(barra_mitad, tam_final),  # 1/2
            pygame.transform.smoothscale(barra_llena, tam_final),  # 2/2
        ]

    def actualizar(self, dt, energia_actual):
        if energia_actual >= ENERGIA_MAXIMA:
            self.temporizador_brillo += dt
        else:
            self.temporizador_brillo = 0.0

    def dibujar(self, superficie, personaje, zoomies_vivos, maldov, fuente):
        indice = max(0, min(personaje.energia_espada, ENERGIA_MAXIMA))
        imagen_barra = self.estados_hud_espada[indice]

        offset_y = 0
        if indice == ENERGIA_MAXIMA and personaje.vida > 0:
            offset_y = -2 if int(self.temporizador_brillo * 6) % 2 == 0 else 0

        superficie.blit(imagen_barra, (self.pos_espada[0], self.pos_espada[1] + offset_y))

        cursor_x = self.pos_vida[0]
        cursor_y = self.pos_vida[1]
        ancho_corazon = self.corazon_lleno.get_width()

        for i in range(VIDA_MAX_PROTAGONISTA):
            if i < personaje.vida:
                superficie.blit(self.corazon_lleno, (cursor_x, cursor_y))
            else:
                superficie.blit(self.corazon_vacio, (cursor_x, cursor_y))
            cursor_x += ancho_corazon + self.espacio_entre_corazones

        if maldov.combate_iniciado:
            pos_barra_jefe_x = cursor_x + 14
            pos_barra_jefe_y = cursor_y
            estado_jefe = max(0, min(maldov.vida, VIDA_MAX_MALDOV))
            barra_jefe = self.estados_barra_maldov[estado_jefe]
            superficie.blit(barra_jefe, (pos_barra_jefe_x, pos_barra_jefe_y))

            if maldov.esta_vivo:
                etiqueta_jefe = fuente.render(f"MALDOV ({maldov.vida}/{VIDA_MAX_MALDOV})", True, COLOR_TEXTO)
            else:
                etiqueta_jefe = fuente.render("MALDOV DERROTADO", True, (40, 145, 85))

            superficie.blit(
                etiqueta_jefe,
                (pos_barra_jefe_x, pos_barra_jefe_y + barra_jefe.get_height() + 3)
            )
        else:
            texto_zoomies = fuente.render(f"Zoomies: {zoomies_vivos}/3", True, COLOR_TEXTO)
            superficie.blit(texto_zoomies, (cursor_x + 12, cursor_y + 3))

        if indice == ENERGIA_MAXIMA and personaje.vida > 0:
            aviso = fuente.render("¡ESPADA CARGADA! Presiona [E]", True, (195, 65, 95))
            superficie.blit(aviso, (self.pos_espada[0], self.pos_espada[1] + imagen_barra.get_height() + 4))


# =====================================================================
# 5. CLASES DEL ESCENARIO (PARALLAX, SUELO Y PLATAFORMAS MODULARES)
# =====================================================================
class Escenario:
    def __init__(self):
        img_fondo_orig = cargar_imagen("fondo connie.jpg", escala=1.0, tiene_transparencia=False)
        escala_fondo = ALTO_VENTANA / img_fondo_orig.get_height()
        ancho_fondo = int(img_fondo_orig.get_width() * escala_fondo)
        self.fondo = pygame.transform.smoothscale(img_fondo_orig, (ancho_fondo, ALTO_VENTANA))
        self.ancho_mundo = self.fondo.get_width()

        self.nubes_moradas = cargar_imagen("background_04.png", ESCALA_NUBES)
        self.nubes_azules = cargar_imagen("background_03.png", ESCALA_NUBES)
        self.nubes_cercanas = cargar_imagen("background_02.png", ESCALA_NUBES)

        self.tile_suelo = cargar_imagen("floor_01.png", ESCALA_SUELO)
        self.y_dibujo_suelo = ALTO_VENTANA - self.tile_suelo.get_height() + 10
        self.y_suelo = self.y_dibujo_suelo + int(self.tile_suelo.get_height() * 0.25)

        self.modulos_plat = {
            "izq": cargar_imagen("platform_01.png", ESCALA_PLATAFORMAS, recortar_bordes=True),
            "cen1": cargar_imagen("platform_02.png", ESCALA_PLATAFORMAS, recortar_bordes=True),
            "cen2": cargar_imagen("platform_03.png", ESCALA_PLATAFORMAS, recortar_bordes=True),
            "der": cargar_imagen("platform_04.png", ESCALA_PLATAFORMAS, recortar_bordes=True),
        }

        self.plataformas = []
        diseno_plataformas = [
            (280,  300, 1),
            (650,  220, 2),
            (1080, 285, 3),   # Plataforma 2: Primer Bonbon
            (1540, 200, 1),
            (1880, 270, 2),   # Plataforma 4: Segundo Bonbon
            (2260, 215, 2),
        ]
        for x, y, num_centrales in diseno_plataformas:
            self.plataformas.append(PlataformaModular(x, y, num_centrales, self.modulos_plat))

    def dibujar_capa_repetida(self, superficie, imagen, camara_x, factor_parallax, y_pos, espacio_extra=0):
        ancho_img = imagen.get_width() + espacio_extra
        if ancho_img <= 0:
            return
        desplazamiento = int(camara_x * factor_parallax) % ancho_img
        x_inicio = -desplazamiento
        while x_inicio < ANCHO_VENTANA:
            superficie.blit(imagen, (x_inicio, y_pos))
            x_inicio += ancho_img

    def dibujar_fondo_y_nubes(self, superficie, camara_x):
        superficie.blit(self.fondo, (-int(camara_x), 0))

        y_nube_azul = ALTO_VENTANA - self.nubes_azules.get_height() - 10
        self.dibujar_capa_repetida(superficie, self.nubes_azules, camara_x, 0.30, y_nube_azul, espacio_extra=-20)

        y_nube_morada = ALTO_VENTANA - self.nubes_moradas.get_height() - 32
        self.dibujar_capa_repetida(superficie, self.nubes_moradas, camara_x, 0.48, y_nube_morada, espacio_extra=-15)

        self.dibujar_capa_repetida(superficie, self.nubes_cercanas, camara_x, 0.65, 22, espacio_extra=160)

    def dibujar_plataformas_y_suelo(self, superficie, camara_x):
        for plat in self.plataformas:
            if plat.rect.right >= camara_x and plat.rect.left <= camara_x + ANCHO_VENTANA:
                plat.dibujar(superficie, camara_x)

        pygame.draw.rect(
            superficie,
            COLOR_BASE_SUELO,
            (0, self.y_suelo + 8, ANCHO_VENTANA, ALTO_VENTANA - (self.y_suelo + 8))
        )
        self.dibujar_capa_repetida(superficie, self.tile_suelo, camara_x, 1.0, self.y_dibujo_suelo, espacio_extra=-4)


class PlataformaModular:
    def __init__(self, x, y, num_centrales, modulos):
        piezas = [modulos["izq"]]
        for _ in range(num_centrales):
            piezas.append(modulos["cen1"])
        piezas.append(modulos["der"])

        solape = 8
        ancho_total = sum(p.get_width() for p in piezas) - solape * (len(piezas) - 1)
        alto_max = max(p.get_height() for p in piezas)

        self.imagen = pygame.Surface((ancho_total, alto_max), pygame.SRCALPHA)
        cursor_x = 0
        for idx, p in enumerate(piezas):
            offset_y = 6 if idx == 0 else 0
            self.imagen.blit(p, (cursor_x, offset_y))
            cursor_x += p.get_width() - solape

        self.rect = pygame.Rect(x + 10, y + 6, ancho_total - 20, int(alto_max * 0.65))
        self.pos_dibujo = (x, y)

    def dibujar(self, superficie, camara_x):
        superficie.blit(self.imagen, (self.pos_dibujo[0] - int(camara_x), self.pos_dibujo[1]))


# =====================================================================
# 6. CLASE ALIADO BONBON (REGALA 1 CORAZON AUTOMATICO AL TOCARLO)
# =====================================================================
class Bonbon:
    def __init__(self, x, y_superficie_plataforma, sprite_corazon_hud, frames_der=None, frames_izq=None):
        if frames_der is None or frames_izq is None:
            archivos_bonbon = [
                "bonbon_idle_01.png",
                "bonbon_idle_02.png",
                "bonbon_idle_03.png",
            ]
            self.frames_der = cargar_lista_sprites(archivos_bonbon, ESCALA_BONBON)
            self.frames_izq = [pygame.transform.flip(img, True, False) for img in self.frames_der]
        else:
            self.frames_der = frames_der
            self.frames_izq = frames_izq

        ancho_c = max(1, int(sprite_corazon_hud.get_width() * 0.85))
        alto_c = max(1, int(sprite_corazon_hud.get_height() * 0.85))
        self.icono_corazon = pygame.transform.smoothscale(sprite_corazon_hud, (ancho_c, alto_c))

        self.indice_frame = 0
        self.temporizador_anim = 0.0
        self.tiempo_flotacion = 0.0
        self.mirando_derecha = False

        self.corazon_entregado = False
        self.timer_efecto_entrega = 0.0
        self.timer_aviso_vida_llena = 0.0

        self.imagen_actual = self.frames_izq[0]
        self.rect = self.imagen_actual.get_rect(midbottom=(int(x), int(y_superficie_plataforma)))

    def actualizar(self, dt, protagonista):
        self.temporizador_anim += dt
        self.tiempo_flotacion += dt
        if self.temporizador_anim >= 0.28:
            self.temporizador_anim = 0.0
            self.indice_frame = (self.indice_frame + 1) % len(self.frames_der)

        self.mirando_derecha = protagonista.rect.centerx >= self.rect.centerx
        lista = self.frames_der if self.mirando_derecha else self.frames_izq
        midbottom_actual = self.rect.midbottom
        self.imagen_actual = lista[self.indice_frame]
        self.rect = self.imagen_actual.get_rect(midbottom=midbottom_actual)

        if self.timer_efecto_entrega > 0.0:
            self.timer_efecto_entrega = max(0.0, self.timer_efecto_entrega - dt)
        if self.timer_aviso_vida_llena > 0.0:
            self.timer_aviso_vida_llena = max(0.0, self.timer_aviso_vida_llena - dt)

        if not self.corazon_entregado and protagonista.esta_vivo:
            if self.rect.colliderect(protagonista.rect):
                if protagonista.recuperar_vida(1):
                    self.corazon_entregado = True
                    self.timer_efecto_entrega = 1.35
                else:
                    self.timer_aviso_vida_llena = 0.35

    def dibujar(self, superficie, camara_x, fuente):
        pos_dibujo_x = self.rect.x - int(camara_x)
        superficie.blit(self.imagen_actual, (pos_dibujo_x, self.rect.y))

        centro_x = self.rect.centerx - int(camara_x)

        if not self.corazon_entregado:
            oscilacion_y = int(math.sin(self.tiempo_flotacion * 4.0) * 4)
            corazon_x = centro_x - (self.icono_corazon.get_width() // 2)
            corazon_y = self.rect.top - self.icono_corazon.get_height() - 8 + oscilacion_y
            superficie.blit(self.icono_corazon, (corazon_x, corazon_y))

            if self.timer_aviso_vida_llena > 0.0:
                aviso = fuente.render("¡Vida al máximo!", True, COLOR_TEXTO)
                superficie.blit(aviso, aviso.get_rect(center=(centro_x, corazon_y - 12)))

        elif self.timer_efecto_entrega > 0.0:
            progreso = 1.0 - (self.timer_efecto_entrega / 1.35)
            subida_y = int(progreso * 34)
            corazon_x = centro_x - (self.icono_corazon.get_width() // 2)
            corazon_y = self.rect.top - 12 - subida_y
            superficie.blit(self.icono_corazon, (corazon_x, corazon_y))

            texto_cura = fuente.render("+1 VIDA", True, (215, 55, 85))
            superficie.blit(texto_cura, texto_cura.get_rect(center=(centro_x, corazon_y - 12)))


# =====================================================================
# 7. CLASE DEL PERSONAJE 2D (MOVIMIENTO + COMBATE + ANIMACION MUERTE)
# =====================================================================
class Personaje:
    def __init__(self, x, y_suelo):
        archivos_idle = ["player_idle_01.png", "player_idle_02.png", "player_idle_03.png"]
        archivos_movimiento = [
            "player_run_01.png",
            "player_run_02.png",
            "player_run_03.png",
            "player_run_04.png",
            "player_run_03.png"
        ]
        archivos_ataque = ["player_attack_01.png", "player_attack_02.png"]
        archivos_muerte = [
            "player_die_01.png",
            "player_die-02.png",
            "player_die_03.png",
        ]

        self.frames_idle_der = cargar_lista_sprites(archivos_idle, ESCALA_PERSONAJE)
        self.frames_mov_der = cargar_lista_sprites(archivos_movimiento, ESCALA_PERSONAJE)
        self.frames_ataque_der = cargar_lista_sprites(archivos_ataque, ESCALA_PERSONAJE)
        self.frames_muerte_der = cargar_lista_sprites(archivos_muerte, ESCALA_PERSONAJE)

        self.frames_idle_izq = [pygame.transform.flip(img, True, False) for img in self.frames_idle_der]
        self.frames_mov_izq = [pygame.transform.flip(img, True, False) for img in self.frames_mov_der]
        self.frames_ataque_izq = [pygame.transform.flip(img, True, False) for img in self.frames_ataque_der]
        self.frames_muerte_izq = [pygame.transform.flip(img, True, False) for img in self.frames_muerte_der]

        self.estado = "IDLE"
        self.mirando_derecha = True
        self.indice_frame = 0
        self.temporizador_anim = 0.0

        self.imagen_actual = self.frames_idle_der[0]
        self.rect = self.imagen_actual.get_rect()
        self.rect.midbottom = (x, y_suelo)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

        self.vel_y = 0.0
        self.en_suelo = True
        self.saltos_restantes = MAX_SALTOS

        self.atacando = False
        self.es_ataque_especial = False
        self.id_ataque_actual = 0
        self.cooldown_restante = 0.0
        self.energia_espada = 0
        self.hitbox_espada = None

        self.vida = VIDA_MAX_PROTAGONISTA
        self.invulnerable_timer = 0.0
        self.gracia_contraataque_timer = 0.0

        self.muriendo = False
        self.animacion_muerte_terminada = False
        self.temporizador_muerte = 0.0

    @property
    def esta_vivo(self):
        return self.vida > 0 and not self.muriendo

    def saltar(self):
        if not self.esta_vivo:
            return
        if self.saltos_restantes > 0:
            self.vel_y = FUERZA_SALTO
            self.en_suelo = False
            self.saltos_restantes -= 1

    def iniciar_ataque(self):
        if not self.esta_vivo:
            return
        if not self.atacando and self.cooldown_restante <= 0.0:
            self.atacando = True
            self.es_ataque_especial = False
            self.id_ataque_actual += 1
            self.estado = "ATTACK"
            self.indice_frame = 0
            self.temporizador_anim = 0.0

    def iniciar_ataque_especial(self):
        if not self.esta_vivo:
            return
        if not self.atacando and self.energia_espada >= ENERGIA_MAXIMA:
            self.atacando = True
            self.es_ataque_especial = True
            self.id_ataque_actual += 1
            self.estado = "SPECIAL"
            self.indice_frame = 0
            self.temporizador_anim = 0.0
            self.energia_espada = 0

    def registrar_impacto_exitoso(self, recargar_energia=True):
        if not self.esta_vivo:
            return
        self.gracia_contraataque_timer = max(self.gracia_contraataque_timer, 0.22)
        if recargar_energia and self.energia_espada < ENERGIA_MAXIMA:
            self.energia_espada += 1

    def recuperar_vida(self, cantidad=1):
        if self.esta_vivo and self.vida < VIDA_MAX_PROTAGONISTA:
            self.vida = min(VIDA_MAX_PROTAGONISTA, self.vida + cantidad)
            return True
        return False

    def recibir_dano(self, cantidad=1):
        if self.invulnerable_timer <= 0.0 and self.gracia_contraataque_timer <= 0.0 and self.esta_vivo:
            self.vida = max(0, self.vida - cantidad)
            if self.vida > 0:
                self.invulnerable_timer = TIEMPO_INVULNERABILIDAD
            else:
                self.invulnerable_timer = 0.0
                self.gracia_contraataque_timer = 0.0
                self.atacando = False
                self.es_ataque_especial = False
                self.hitbox_espada = None
                self.muriendo = True
                self.animacion_muerte_terminada = False
                self.temporizador_muerte = 0.0
                self.indice_frame = 0
                self.estado = "DEFEATED"
                if self.vel_y < 0:
                    self.vel_y = 0.0
            return True
        return False

    def actualizar_hitbox_espada(self):
        if self.esta_vivo and self.atacando and self.indice_frame == 1:
            alcance = 85 if self.es_ataque_especial else 46
            alto_golpe = int(self.rect.height * (1.15 if self.es_ataque_especial else 0.80))
            top_golpe = self.rect.centery - (alto_golpe // 2)

            if self.mirando_derecha:
                self.hitbox_espada = pygame.Rect(self.rect.right - 10, top_golpe, alcance, alto_golpe)
            else:
                self.hitbox_espada = pygame.Rect(self.rect.left - alcance + 10, top_golpe, alcance, alto_golpe)
        else:
            self.hitbox_espada = None

    def _actualizar_animacion_muerte(self, dt, escenario):
        self.hitbox_espada = None
        lista_muerte = self.frames_muerte_der if self.mirando_derecha else self.frames_muerte_izq

        if not self.en_suelo:
            pies_anteriores = self.rect.bottom
            self.vel_y += GRAVEDAD * dt
            self.pos_y += self.vel_y * dt
            self.rect.y = int(self.pos_y)

            for plat in escenario.plataformas:
                if self.rect.colliderect(plat.rect) and pies_anteriores <= plat.rect.top + 18:
                    self.rect.bottom = plat.rect.top
                    self.pos_y = float(self.rect.y)
                    self.vel_y = 0.0
                    self.en_suelo = True
                    break

            if self.rect.bottom >= escenario.y_suelo:
                self.rect.bottom = escenario.y_suelo
                self.pos_y = float(self.rect.y)
                self.vel_y = 0.0
                self.en_suelo = True

        self.temporizador_muerte += dt
        total_frames = len(lista_muerte)
        duracion_frames = total_frames * TIEMPO_FRAME_DIE

        frame_actual = min(total_frames - 1, int(self.temporizador_muerte / TIEMPO_FRAME_DIE))
        self.indice_frame = frame_actual

        midbottom_actual = self.rect.midbottom
        self.imagen_actual = lista_muerte[self.indice_frame]
        self.rect = self.imagen_actual.get_rect(midbottom=midbottom_actual)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

        if self.en_suelo and self.temporizador_muerte >= (duracion_frames + PAUSA_POST_MUERTE):
            self.animacion_muerte_terminada = True

    def actualizar(self, dt, teclas, escenario):
        if not self.esta_vivo:
            self._actualizar_animacion_muerte(dt, escenario)
            return

        if self.cooldown_restante > 0.0:
            self.cooldown_restante = max(0.0, self.cooldown_restante - dt)
        if self.invulnerable_timer > 0.0:
            self.invulnerable_timer = max(0.0, self.invulnerable_timer - dt)
        if self.gracia_contraataque_timer > 0.0:
            self.gracia_contraataque_timer = max(0.0, self.gracia_contraataque_timer - dt)

        estado_anterior = self.estado
        moviendo = False
        direccion = 0

        if teclas[pygame.K_RIGHT]:
            direccion = 1
            if not self.atacando:
                self.mirando_derecha = True
            moviendo = True
        elif teclas[pygame.K_LEFT]:
            direccion = -1
            if not self.atacando:
                self.mirando_derecha = False
            moviendo = True

        corriendo = teclas[pygame.K_LSHIFT] or teclas[pygame.K_RSHIFT]

        if moviendo:
            velocidad = VELOCIDAD_CORRER if corriendo else VELOCIDAD_CAMINAR
            self.pos_x += direccion * velocidad * dt
            if self.pos_x < 0:
                self.pos_x = 0.0
            elif self.pos_x > escenario.ancho_mundo - self.rect.width:
                self.pos_x = float(escenario.ancho_mundo - self.rect.width)
            self.rect.x = int(self.pos_x)

        pies_anteriores = self.rect.bottom
        self.vel_y += GRAVEDAD * dt
        self.pos_y += self.vel_y * dt
        self.rect.y = int(self.pos_y)
        self.en_suelo = False

        if self.vel_y >= 0:
            for plat in escenario.plataformas:
                if self.rect.colliderect(plat.rect):
                    if pies_anteriores <= plat.rect.top + 18:
                        self.rect.bottom = plat.rect.top
                        self.pos_y = float(self.rect.y)
                        self.vel_y = 0.0
                        self.en_suelo = True
                        self.saltos_restantes = MAX_SALTOS
                        break

        if self.rect.bottom >= escenario.y_suelo:
            self.rect.bottom = escenario.y_suelo
            self.pos_y = float(self.rect.y)
            self.vel_y = 0.0
            self.en_suelo = True
            self.saltos_restantes = MAX_SALTOS

        if self.atacando:
            self.estado = "SPECIAL" if self.es_ataque_especial else "ATTACK"
            tiempo_por_frame = TIEMPO_FRAME_SPECIAL if self.es_ataque_especial else TIEMPO_FRAME_ATTACK
            lista_actual = self.frames_ataque_der if self.mirando_derecha else self.frames_ataque_izq

            self.temporizador_anim += dt
            if self.temporizador_anim >= tiempo_por_frame:
                self.temporizador_anim = 0.0
                self.indice_frame += 1
                if self.indice_frame >= len(lista_actual):
                    self.atacando = False
                    self.es_ataque_especial = False
                    self.cooldown_restante = COOLDOWN_ATAQUE
                    self.indice_frame = 0
                    self.estado = "RUN" if (moviendo and corriendo) else ("WALK" if moviendo else "IDLE")
        else:
            if moviendo:
                if corriendo:
                    self.estado = "RUN"
                    tiempo_por_frame = TIEMPO_FRAME_RUN
                else:
                    self.estado = "WALK"
                    tiempo_por_frame = TIEMPO_FRAME_WALK
            else:
                self.estado = "IDLE"
                tiempo_por_frame = TIEMPO_FRAME_IDLE

            if self.estado != estado_anterior:
                if not ({estado_anterior, self.estado} == {"WALK", "RUN"}):
                    self.indice_frame = 0
                    self.temporizador_anim = 0.0

            if self.estado == "IDLE":
                lista_actual = self.frames_idle_der if self.mirando_derecha else self.frames_idle_izq
            else:
                lista_actual = self.frames_mov_der if self.mirando_derecha else self.frames_mov_izq

            self.temporizador_anim += dt
            if self.temporizador_anim >= tiempo_por_frame:
                self.temporizador_anim = 0.0
                self.indice_frame += 1
                if self.estado in ("WALK", "RUN") and self.indice_frame >= len(lista_actual):
                    self.indice_frame = 1
                elif self.indice_frame >= len(lista_actual):
                    self.indice_frame = 0

        if self.atacando:
            lista_final = self.frames_ataque_der if self.mirando_derecha else self.frames_ataque_izq
        elif self.estado == "IDLE":
            lista_final = self.frames_idle_der if self.mirando_derecha else self.frames_idle_izq
        else:
            lista_final = self.frames_mov_der if self.mirando_derecha else self.frames_mov_izq

        midbottom_actual = self.rect.midbottom
        self.imagen_actual = lista_final[self.indice_frame]
        self.rect = self.imagen_actual.get_rect()
        self.rect.midbottom = midbottom_actual
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

        self.actualizar_hitbox_espada()

    def dibujar(self, superficie, camara_x):
        if self.esta_vivo and self.invulnerable_timer > 0.0 and int(self.invulnerable_timer * 16) % 2 == 0:
            return

        pos_dibujo_x = self.rect.x - int(camara_x)
        superficie.blit(self.imagen_actual, (pos_dibujo_x, self.rect.y))

        if self.esta_vivo and self.atacando and self.es_ataque_especial and self.hitbox_espada is not None:
            onda_rect = self.hitbox_espada.move(-int(camara_x), 0)
            superficie_onda = pygame.Surface((onda_rect.width, onda_rect.height), pygame.SRCALPHA)
            pygame.draw.ellipse(superficie_onda, (140, 230, 255, 145), superficie_onda.get_rect())
            pygame.draw.ellipse(superficie_onda, (255, 225, 110, 210), superficie_onda.get_rect(), 3)
            superficie.blit(superficie_onda, onda_rect.topleft)


# =====================================================================
# 8. CLASE VILLANO ZOOMIE Y CONTROLADOR DE TURNOS ALTERNADOS
# =====================================================================
class Zoomie:
    def __init__(self, x_reposo, y_reposo, y_suelo, sprites_zoomie):
        self.sprites = sprites_zoomie
        self.x_reposo = float(x_reposo)
        self.y_reposo = float(y_reposo)
        self.y_suelo = float(y_suelo)

        self.pos_x = float(x_reposo)
        self.pos_y = float(y_reposo)

        self.estado = "IDLE"
        self.mirando_derecha = False
        self.indice_frame = 0
        self.temporizador_anim = 0.0
        self.temporizador_estado = 0.0

        self.vida = VIDA_MAX_ZOOMIE
        self.ultimo_ataque_jugador_recibido = -1
        self.ya_hirio_en_este_turno = False
        self.flash_dano_timer = 0.0

        self.objetivo_x = self.x_reposo
        self.hitbox_boca = None

        self.imagen_actual = self.sprites["idle_izq"][0]
        self.rect = self.imagen_actual.get_rect(midbottom=(int(self.pos_x), int(self.pos_y)))

    @property
    def esta_vivo(self):
        return self.estado != "DEFEATED"

    @property
    def esta_ocupado(self):
        return self.estado in ("DESCEND", "ATTACK", "RECOVERY")

    def iniciar_turno_ataque(self, protagonista):
        if not self.esta_vivo or self.esta_ocupado or not protagonista.esta_vivo:
            return
        self.estado = "DESCEND"
        self.indice_frame = 0
        self.temporizador_anim = 0.0
        self.temporizador_estado = 0.0
        self.ya_hirio_en_este_turno = False

        self.mirando_derecha = protagonista.rect.centerx > self.rect.centerx
        direccion = 1 if self.mirando_derecha else -1
        distancia = min(ALCANCE_ATAQUE_ZOOMIE, abs(protagonista.rect.centerx - self.x_reposo))
        self.objetivo_x = self.x_reposo + direccion * max(55, distancia * 0.75)

    def recibir_dano_espada(self, cantidad, id_ataque_jugador):
        if not self.esta_vivo:
            return False
        if self.ultimo_ataque_jugador_recibido == id_ataque_jugador:
            return False

        self.ultimo_ataque_jugador_recibido = id_ataque_jugador
        self.vida = max(0, self.vida - cantidad)
        self.flash_dano_timer = 0.18
        self.hitbox_boca = None
        self.ya_hirio_en_este_turno = True

        if self.vida <= 0:
            self.estado = "DEFEATED"
            self.indice_frame = 0
            self.temporizador_anim = 0.0
        elif self.estado in ("DESCEND", "ATTACK"):
            self.estado = "RECOVERY"
            self.temporizador_estado = 0.0

        return True

    def actualizar(self, dt, protagonista):
        if self.flash_dano_timer > 0.0:
            self.flash_dano_timer = max(0.0, self.flash_dano_timer - dt)

        self.hitbox_boca = None

        if not protagonista.esta_vivo and self.esta_vivo and self.estado != "IDLE":
            self.estado = "IDLE"
            self.pos_x = self.x_reposo
            self.pos_y = self.y_reposo
            self.indice_frame = 0
            self.temporizador_anim = 0.0

        if self.estado == "IDLE":
            self.mirando_derecha = protagonista.rect.centerx > self.rect.centerx
            self.temporizador_anim += dt
            if self.temporizador_anim >= 0.24:
                self.temporizador_anim = 0.0
                self.indice_frame = (self.indice_frame + 1) % 3
            lista = self.sprites["idle_der"] if self.mirando_derecha else self.sprites["idle_izq"]
            self.imagen_actual = lista[self.indice_frame]

        elif self.estado == "DESCEND":
            lista = self.sprites["attack_der"] if self.mirando_derecha else self.sprites["attack_izq"]
            self.imagen_actual = lista[0]

            y_objetivo = self.y_suelo - 4
            if self.pos_y < y_objetivo:
                self.pos_y = min(y_objetivo, self.pos_y + VELOCIDAD_DESCENSO_ZOOMIE * dt)
            else:
                self.estado = "ATTACK"
                self.temporizador_estado = 0.0

        elif self.estado == "ATTACK":
            self.temporizador_estado += dt
            lista = self.sprites["attack_der"] if self.mirando_derecha else self.sprites["attack_izq"]

            if abs(self.pos_x - self.objetivo_x) > 4:
                paso = VELOCIDAD_EMBESTIDA_ZOOMIE * dt
                if self.pos_x < self.objetivo_x:
                    self.pos_x = min(self.objetivo_x, self.pos_x + paso)
                else:
                    self.pos_x = max(self.objetivo_x, self.pos_x - paso)

            if self.temporizador_estado < 0.16:
                self.imagen_actual = lista[1]
            elif self.temporizador_estado < 0.44:
                self.imagen_actual = lista[2]
                if not self.ya_hirio_en_este_turno:
                    self.hitbox_boca = self.rect.inflate(-14, -10)
            elif self.temporizador_estado < 0.58:
                self.imagen_actual = lista[1]
            else:
                self.estado = "RECOVERY"
                self.temporizador_estado = 0.0

        elif self.estado == "RECOVERY":
            lista = self.sprites["attack_der"] if self.mirando_derecha else self.sprites["attack_izq"]
            self.imagen_actual = lista[0]

            dx = self.x_reposo - self.pos_x
            dy = self.y_reposo - self.pos_y
            vel_retorno = 220 * dt

            if abs(dx) <= vel_retorno:
                self.pos_x = self.x_reposo
            else:
                self.pos_x += vel_retorno if dx > 0 else -vel_retorno

            if abs(dy) <= vel_retorno:
                self.pos_y = self.y_reposo
            else:
                self.pos_y += vel_retorno if dy > 0 else -vel_retorno

            if self.pos_x == self.x_reposo and self.pos_y == self.y_reposo:
                self.estado = "IDLE"
                self.indice_frame = 0
                self.temporizador_anim = 0.0

        elif self.estado == "DEFEATED":
            if self.pos_y < self.y_suelo:
                self.pos_y = min(self.y_suelo, self.pos_y + 260 * dt)
                self.indice_frame = 0
            else:
                self.indice_frame = 1

            lista = self.sprites["dead_der"] if self.mirando_derecha else self.sprites["dead_izq"]
            self.imagen_actual = lista[self.indice_frame]

        self.rect = self.imagen_actual.get_rect(midbottom=(int(self.pos_x), int(self.pos_y)))

    def dibujar(self, superficie, camara_x):
        pos_dibujo_x = self.rect.x - int(camara_x)

        if self.flash_dano_timer > 0.0 and int(self.flash_dano_timer * 25) % 2 == 0:
            return

        superficie.blit(self.imagen_actual, (pos_dibujo_x, self.rect.y))

        if self.esta_vivo:
            ancho_barra = 48
            alto_barra = 5
            bx = self.rect.centerx - int(camara_x) - (ancho_barra // 2)
            by = self.rect.top - 10
            pygame.draw.rect(superficie, (90, 90, 110), (bx, by, ancho_barra, alto_barra))
            ancho_vida = int(ancho_barra * (self.vida / VIDA_MAX_ZOOMIE))
            pygame.draw.rect(superficie, (235, 85, 110), (bx, by, ancho_vida, alto_barra))


class ControladorTurnosZoomies:
    def __init__(self, lista_zoomies):
        self.zoomies = lista_zoomies
        self.zoomie_activo = None
        self.temporizador_espera = 1.2
        self.ultimo_indice_atacante = -1

    def actualizar(self, dt, protagonista):
        if not protagonista.esta_vivo:
            self.zoomie_activo = None
            return

        if self.zoomie_activo is not None:
            if self.zoomie_activo.esta_vivo and self.zoomie_activo.esta_ocupado:
                return
            else:
                self.zoomie_activo = None
                self.temporizador_espera = INTERVALO_ENTRE_TURNOS

        if self.temporizador_espera > 0.0:
            self.temporizador_espera -= dt
            return

        candidatos = []
        for idx, z in enumerate(self.zoomies):
            if z.esta_vivo:
                distancia_jugador = abs(z.x_reposo - protagonista.rect.centerx)
                if distancia_jugador <= 480:
                    candidatos.append((idx, z))

        if not candidatos:
            return

        alternativos = [c for c in candidatos if c[0] != self.ultimo_indice_atacante]
        elegido_idx, elegido_zoomie = random.choice(alternativos if alternativos else candidatos)

        self.ultimo_indice_atacante = elegido_idx
        self.zoomie_activo = elegido_zoomie
        elegido_zoomie.iniciar_turno_ataque(protagonista)


def cargar_sprites_zoomie():
    idle_izq = cargar_lista_sprites(
        ["zoomies_idle_01.png", "zoomies_idle_02.png", "zoomies_idle_03.png"],
        ESCALA_ZOOMIE
    )
    attack_izq = cargar_lista_sprites(
        ["zoomies_attack_01.png", "zoomies_attack_02.png", "zoomies_attack_03.png"],
        ESCALA_ZOOMIE
    )
    dead_izq = cargar_lista_sprites(
        ["zoomie_muerto_01.png", "zoomies_muerto_02.png"],
        ESCALA_ZOOMIE
    )

    return {
        "idle_izq": idle_izq,
        "idle_der": [pygame.transform.flip(img, True, False) for img in idle_izq],
        "attack_izq": attack_izq,
        "attack_der": [pygame.transform.flip(img, True, False) for img in attack_izq],
        "dead_izq": dead_izq,
        "dead_der": [pygame.transform.flip(img, True, False) for img in dead_izq],
    }


# =====================================================================
# 9. PROYECTIL DIENTE GIRATORIO Y JEFE FINAL MALDOV
# =====================================================================
class DienteGiratorio:
    def __init__(self, x, y, vx, vy, frames_rotacion):
        self.frames = frames_rotacion
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)

        self.indice_frame = 0
        self.temporizador_anim = 0.0
        self.activo = True
        self.ya_impacto = False

        self.imagen_actual = self.frames[0]
        self.rect = self.imagen_actual.get_rect(center=(int(self.pos_x), int(self.pos_y)))

    def actualizar(self, dt, ancho_mundo):
        if not self.activo:
            return

        self.pos_x += self.vx * dt
        self.pos_y += self.vy * dt

        self.temporizador_anim += dt
        if self.temporizador_anim >= 0.07:
            self.temporizador_anim = 0.0
            self.indice_frame = (self.indice_frame + 1) % len(self.frames)

        self.imagen_actual = self.frames[self.indice_frame]
        self.rect = self.imagen_actual.get_rect(center=(int(self.pos_x), int(self.pos_y)))

        if (
            self.rect.right < 0
            or self.rect.left > ancho_mundo
            or self.rect.bottom < -50
            or self.rect.top > ALTO_VENTANA + 50
        ):
            self.activo = False

    def dibujar(self, superficie, camara_x):
        if self.activo:
            superficie.blit(self.imagen_actual, (self.rect.x - int(camara_x), self.rect.y))


class MaldovBoss:
    """
    Jefe Final ubicado al extremo derecho del escenario.
    Alterna entre ataque de lengua y ataque de 3 dientes giratorios.
    """
    def __init__(self, x_ancla_derecha, y_centro_flotacion, y_suelo):
        idle_izq = cargar_lista_sprites(
            ["maldov_idle_01.png", "maldov_idle_02.png", "maldov_idle_03.png", "maldov_idle_04.png"],
            ESCALA_MALDOV
        )
        attack_izq = cargar_lista_sprites(
            ["maldov_attack_01.png", "maldov_attack_02.png", "maldov_attack_03.png", "maldov_attack_04.png"],
            ESCALA_MALDOV
        )
        die_izq = cargar_lista_sprites(
            ["maldov_die_01.png", "maldov_die_02.png", "maldov_die_03.png", "maldov_die_04.png"],
            ESCALA_MALDOV
        )
        self.frames_diente = cargar_lista_sprites(
            ["molares_attack_01.png", "molares_attack_02.png", "molares_attack_03.png", "molares_attack_04.png"],
            ESCALA_DIENTE
        )

        self.sprites = {
            "idle_izq": idle_izq,
            "idle_der": [pygame.transform.flip(img, True, False) for img in idle_izq],
            "attack_izq": attack_izq,
            "attack_der": [pygame.transform.flip(img, True, False) for img in attack_izq],
            "die_izq": die_izq,
            "die_der": [pygame.transform.flip(img, True, False) for img in die_izq],
        }

        self.x_ancla = float(x_ancla_derecha)
        self.y_base = float(y_centro_flotacion)
        self.y_suelo = float(y_suelo)
        self.pos_y = float(y_centro_flotacion)

        self.estado = "IDLE"
        self.mirando_derecha = False
        self.combate_iniciado = False
        self.tiempo_flotacion = 0.0
        self.temporizador_estado = 0.0
        self.temporizador_espera = 0.85
        self.indice_frame = 0

        self.usar_ataque_dientes_siguiente = True
        self.dientes_lanzados_en_secuencia = 0
        self.temporizador_disparo_diente = 0.0
        self.proyectiles_dientes = []

        self.vida = VIDA_MAX_MALDOV
        self.ultimo_ataque_jugador_recibido = -1
        self.ya_hirio_en_este_ataque = False
        self.flash_dano_timer = 0.0

        self.imagen_actual = self.sprites["idle_izq"][0]
        self.rect = self.imagen_actual.get_rect(midright=(int(self.x_ancla), int(self.pos_y)))
        self.hitbox_cuerpo = self.rect.copy()
        self.hitbox_lengua = None

    @property
    def esta_vivo(self):
        return self.estado != "DEFEATED"

    def _actualizar_rects(self):
        if not self.mirando_derecha:
            self.rect = self.imagen_actual.get_rect(midright=(int(self.x_ancla), int(self.pos_y)))
        else:
            x_ancla_izq = self.x_ancla - self.sprites["idle_izq"][0].get_width()
            self.rect = self.imagen_actual.get_rect(midleft=(int(x_ancla_izq), int(self.pos_y)))

        ancho_cabeza = self.sprites["idle_izq"][0].get_width()
        if not self.mirando_derecha:
            self.hitbox_cuerpo = pygame.Rect(
                self.rect.right - ancho_cabeza + 6,
                self.rect.top + 8,
                ancho_cabeza - 12,
                self.rect.height - 16
            )
        else:
            self.hitbox_cuerpo = pygame.Rect(
                self.rect.left + 6,
                self.rect.top + 8,
                ancho_cabeza - 12,
                self.rect.height - 16
            )

    def _lanzar_un_diente(self, protagonista):
        if len(self.proyectiles_dientes) >= TOTAL_DIENTES_ATAQUE or not protagonista.esta_vivo:
            return

        if not self.mirando_derecha:
            origen_x = self.hitbox_cuerpo.left + 12
        else:
            origen_x = self.hitbox_cuerpo.right - 12
        origen_y = self.hitbox_cuerpo.centery + 4

        dx = protagonista.rect.centerx - origen_x
        dy = (protagonista.rect.centery - 6) - origen_y
        distancia = max(1.0, math.hypot(dx, dy))

        dir_x = dx / distancia
        dir_y = max(-0.28, min(0.28, dy / distancia))
        norma = max(0.001, math.hypot(dir_x, dir_y))

        vx = (dir_x / norma) * VELOCIDAD_DIENTE
        vy = (dir_y / norma) * VELOCIDAD_DIENTE

        self.proyectiles_dientes.append(
            DienteGiratorio(origen_x, origen_y, vx, vy, self.frames_diente)
        )

    def recibir_dano_espada(self, cantidad, id_ataque_jugador):
        if not self.esta_vivo:
            return False
        if self.ultimo_ataque_jugador_recibido == id_ataque_jugador:
            return False

        self.combate_iniciado = True
        self.ultimo_ataque_jugador_recibido = id_ataque_jugador
        self.vida = max(0, self.vida - cantidad)
        self.flash_dano_timer = 0.20
        self.hitbox_lengua = None
        self.ya_hirio_en_este_ataque = True

        if self.vida <= 0:
            self.estado = "DEFEATED"
            self.temporizador_estado = 0.0
            self.indice_frame = 0
            self.proyectiles_dientes.clear()
        elif self.estado in ("PREPARE", "ATTACK", "TEETH_ATTACK"):
            self.estado = "RECOVERY"
            self.temporizador_estado = 0.0

        return True

    def actualizar(self, dt, protagonista, ancho_mundo):
        if self.flash_dano_timer > 0.0:
            self.flash_dano_timer = max(0.0, self.flash_dano_timer - dt)

        self.hitbox_lengua = None

        if not protagonista.esta_vivo:
            self.proyectiles_dientes.clear()
            if self.esta_vivo:
                self.estado = "IDLE"
                self.temporizador_estado = 0.0
        else:
            for diente in self.proyectiles_dientes:
                diente.actualizar(dt, ancho_mundo)
            self.proyectiles_dientes = [d for d in self.proyectiles_dientes if d.activo]

        if self.esta_vivo:
            self.tiempo_flotacion += dt
            self.pos_y = self.y_base + math.sin(self.tiempo_flotacion * 3.0) * 10.0

        if self.estado == "IDLE":
            self.mirando_derecha = protagonista.rect.centerx > self.hitbox_cuerpo.centerx
            lista = self.sprites["idle_der"] if self.mirando_derecha else self.sprites["idle_izq"]
            self.imagen_actual = lista[0]
            self._actualizar_rects()

            distancia = abs(protagonista.rect.centerx - self.hitbox_cuerpo.centerx)
            if protagonista.esta_vivo and distancia <= DISTANCIA_ACTIVACION_MALDOV:
                self.combate_iniciado = True
                self.temporizador_espera -= dt
                if self.temporizador_espera <= 0.0:
                    if self.usar_ataque_dientes_siguiente:
                        self.estado = "TEETH_ATTACK"
                        self.dientes_lanzados_en_secuencia = 0
                        self.temporizador_disparo_diente = 0.12
                    else:
                        self.estado = "PREPARE"
                        self.temporizador_estado = 0.0
                        self.ya_hirio_en_este_ataque = False

                    self.usar_ataque_dientes_siguiente = not self.usar_ataque_dientes_siguiente

        elif self.estado == "TEETH_ATTACK":
            self.mirando_derecha = protagonista.rect.centerx > self.hitbox_cuerpo.centerx
            lista = self.sprites["attack_der"] if self.mirando_derecha else self.sprites["attack_izq"]
            self.imagen_actual = lista[1]
            self._actualizar_rects()

            self.temporizador_disparo_diente -= dt
            if self.dientes_lanzados_en_secuencia < TOTAL_DIENTES_ATAQUE and self.temporizador_disparo_diente <= 0.0:
                self._lanzar_un_diente(protagonista)
                self.dientes_lanzados_en_secuencia += 1
                self.temporizador_disparo_diente = INTERVALO_DISPARO_DIENTE

            if self.dientes_lanzados_en_secuencia >= TOTAL_DIENTES_ATAQUE and self.temporizador_disparo_diente <= 0.12:
                self.estado = "RECOVERY"
                self.temporizador_estado = 0.0

        elif self.estado == "PREPARE":
            self.temporizador_estado += dt
            lista = self.sprites["attack_der"] if self.mirando_derecha else self.sprites["attack_izq"]
            self.imagen_actual = lista[1]
            self._actualizar_rects()

            if self.temporizador_estado >= 0.42:
                self.estado = "ATTACK"
                self.temporizador_estado = 0.0

        elif self.estado == "ATTACK":
            self.temporizador_estado += dt
            lista = self.sprites["attack_der"] if self.mirando_derecha else self.sprites["attack_izq"]
            self.imagen_actual = lista[2]
            self._actualizar_rects()

            if not self.ya_hirio_en_este_ataque and 0.05 <= self.temporizador_estado <= 0.45:
                ancho_lengua = max(18, self.rect.width - self.hitbox_cuerpo.width + 10)
                alto_lengua = int(self.rect.height * 0.28)
                top_lengua = self.rect.centery + int(self.rect.height * 0.06)

                if not self.mirando_derecha:
                    self.hitbox_lengua = pygame.Rect(self.rect.left + 4, top_lengua, ancho_lengua, alto_lengua)
                else:
                    self.hitbox_lengua = pygame.Rect(self.rect.right - ancho_lengua - 4, top_lengua, ancho_lengua, alto_lengua)

            if self.temporizador_estado >= 0.50:
                self.estado = "RECOVERY"
                self.temporizador_estado = 0.0

        elif self.estado == "RECOVERY":
            self.temporizador_estado += dt
            lista = self.sprites["attack_der"] if self.mirando_derecha else self.sprites["attack_izq"]
            self.imagen_actual = lista[1] if self.temporizador_estado < 0.20 else lista[3]
            self._actualizar_rects()

            if self.temporizador_estado >= 0.38:
                self.estado = "IDLE"
                self.temporizador_espera = INTERVALO_ATAQUE_MALDOV

        elif self.estado == "DEFEATED":
            self.temporizador_estado += dt
            lista = self.sprites["die_der"] if self.mirando_derecha else self.sprites["die_izq"]
            self.indice_frame = min(len(lista) - 1, int(self.temporizador_estado / 0.18))
            self.imagen_actual = lista[self.indice_frame]

            if self.rect.bottom < self.y_suelo:
                self.pos_y = min(self.y_suelo - (self.rect.height * 0.5), self.pos_y + 220 * dt)
            self._actualizar_rects()

    def dibujar(self, superficie, camara_x):
        pos_dibujo_x = self.rect.x - int(camara_x)

        if not (self.flash_dano_timer > 0.0 and int(self.flash_dano_timer * 25) % 2 == 0):
            superficie.blit(self.imagen_actual, (pos_dibujo_x, self.rect.y))

        for diente in self.proyectiles_dientes:
            if diente.rect.right >= camara_x - 60 and diente.rect.left <= camara_x + ANCHO_VENTANA + 60:
                diente.dibujar(superficie, camara_x)


# =====================================================================
# 10. PANTALLAS DE GAME OVER (ohnocringe.jpg) Y VICTORIA (felicidades.jpg)
# =====================================================================
class PantallaGameOver:
    """
    Carga 'ohnocringe.jpg' de forma segura y mantiene activos todos los metodos
    de interaccion para el boton Restart.
    """
    def __init__(self):
        self.imagen = cargar_pantalla_jpg_segura("ohnocringe.jpg", color_relleno=(42, 42, 42))

        self.rect_boton_restart = pygame.Rect(
            int(ANCHO_VENTANA * 0.548),
            int(ALTO_VENTANA * 0.610),
            int(ANCHO_VENTANA * 0.236),
            int(ALTO_VENTANA * 0.145),
        )
        self.boton_hover = False

    def actualizar_hover(self, pos_mouse):
        self.boton_hover = self.rect_boton_restart.collidepoint(pos_mouse)

    def fue_clic_en_restart(self, pos_mouse):
        return self.rect_boton_restart.collidepoint(pos_mouse)

    def dibujar(self, superficie):
        superficie.blit(self.imagen, (0, 0))

        if self.boton_hover:
            brillo = pygame.Surface(self.rect_boton_restart.size, pygame.SRCALPHA)
            pygame.draw.rect(brillo, (255, 255, 255, 45), brillo.get_rect(), border_radius=12)
            pygame.draw.rect(brillo, (255, 245, 160, 210), brillo.get_rect(), 3, border_radius=12)
            superficie.blit(brillo, self.rect_boton_restart.topleft)


class PantallaVictoria:
    """
    Carga 'felicidades.jpg' con perfil de color sRGB normalizado y muestra
    un indicador sutil para regresar a la pantalla de inicio con ENTER.
    """
    def __init__(self):
        self.imagen = cargar_pantalla_jpg_segura("felicidades.jpg", color_relleno=(255, 255, 255))

    def dibujar(self, superficie, fuente):
        superficie.blit(self.imagen, (0, 0))
        aviso = fuente.render("Presiona [ENTER] para volver al inicio", True, COLOR_TEXTO)
        superficie.blit(aviso, aviso.get_rect(center=(ANCHO_VENTANA // 2, ALTO_VENTANA - 18)))


# =====================================================================
# 11. FUNCION PRINCIPAL DEL PROGRAMA
# =====================================================================
def main(mostrar_inicio=True):
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO_VENTANA, ALTO_VENTANA))
    pygame.display.set_caption("Berry Bright Knight - Proyecto Graficos Interactivos")
    reloj = pygame.time.Clock()
    fuente = pygame.font.SysFont("Arial", 14, bold=True)

    pantalla_inicio = PantallaInicio()
    menu_pausa = MenuPausa()
    escenario = Escenario()
    personaje = Personaje(150, escenario.y_suelo)
    hud_juego = HudJuego(15, 12)
    pantalla_gameover = PantallaGameOver()
    pantalla_victoria = PantallaVictoria()

    gestor_musica = GestorMusica(CARPETA_AUDIO)
    gestor_musica.reproducir("cielo", bucle=-1)

    # Dos aliados Bonbon independientes en distintas plataformas de nubes
    plataforma_bonbon_1 = escenario.plataformas[2]
    bonbon_1 = Bonbon(
        plataforma_bonbon_1.rect.centerx,
        plataforma_bonbon_1.rect.top,
        hud_juego.corazon_lleno
    )

    plataforma_bonbon_2 = escenario.plataformas[4]
    bonbon_2 = Bonbon(
        plataforma_bonbon_2.rect.centerx,
        plataforma_bonbon_2.rect.top,
        hud_juego.corazon_lleno,
        frames_der=bonbon_1.frames_der,
        frames_izq=bonbon_1.frames_izq
    )
    bonbons = [bonbon_1, bonbon_2]

    # Tres Zoomies distribuidos en las secciones anteriores del nivel
    sprites_zoomie = cargar_sprites_zoomie()
    y_flotacion_zoomie = escenario.y_suelo - 125

    zoomies = [
        Zoomie(560,  y_flotacion_zoomie, escenario.y_suelo, sprites_zoomie),
        Zoomie(1360, y_flotacion_zoomie, escenario.y_suelo, sprites_zoomie),
        Zoomie(2100, y_flotacion_zoomie, escenario.y_suelo, sprites_zoomie),
    ]
    controlador_turnos = ControladorTurnosZoomies(zoomies)

    # Jefe Final (Maldov) flotando al final del escenario
    maldov = MaldovBoss(
        x_ancla_derecha=escenario.ancho_mundo - 95,
        y_centro_flotacion=escenario.y_suelo - 72,
        y_suelo=escenario.y_suelo
    )

    estado_aplicacion = "START_MENU" if mostrar_inicio else "PLAYING"
    juego_pausado = False
    temporizador_victoria = 0.0
    mostrar_pantalla_victoria = False
    camara_x = 0.0
    ejecutando = True

    while ejecutando:
        dt = reloj.tick(FPS) / 1000.0
        dt = min(dt, 0.05)

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                ejecutando = False

            elif estado_aplicacion == "START_MENU":
                if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    if pantalla_inicio.fue_clic_en_start(evento.pos):
                        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                        estado_aplicacion = "PLAYING"
                elif evento.type == pygame.KEYDOWN:
                    if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                        estado_aplicacion = "PLAYING"

            elif estado_aplicacion == "PLAYING":
                # --- CONTROLES CUANDO EL MENU DE PAUSA ESTA ABIERTO ---
                if juego_pausado:
                    if evento.type == pygame.KEYDOWN:
                        if evento.key in (pygame.K_ESCAPE, pygame.K_p):
                            juego_pausado = False
                            gestor_musica.reanudar()
                    elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                        accion = menu_pausa.obtener_accion_clic(evento.pos)
                        if accion == "RESTART":
                            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                            main(mostrar_inicio=False)
                            return
                        elif accion == "EXIT":
                            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                            main(mostrar_inicio=True)
                            return
                        elif accion == "RESUME":
                            juego_pausado = False
                            gestor_musica.reanudar()
                    continue

                # --- CONTROLES NORMALES DE JUEGO / VICTORIA / GAME OVER ---
                if evento.type == pygame.KEYDOWN:
                    if mostrar_pantalla_victoria:
                        if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                            main(mostrar_inicio=True)
                            return
                    elif personaje.esta_vivo:
                        if evento.key in (pygame.K_ESCAPE, pygame.K_p):
                            juego_pausado = True
                            gestor_musica.pausar()
                        elif evento.key in (pygame.K_UP, pygame.K_w):
                            personaje.saltar()
                        elif evento.key == pygame.K_SPACE:
                            personaje.iniciar_ataque()
                        elif evento.key == pygame.K_e:
                            personaje.iniciar_ataque_especial()
                    elif personaje.animacion_muerte_terminada:
                        if evento.key in (pygame.K_r, pygame.K_RETURN, pygame.K_KP_ENTER):
                            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                            main(mostrar_inicio=False)
                            return

                elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    if not mostrar_pantalla_victoria and personaje.esta_vivo:
                        if menu_pausa.fue_clic_en_icono(evento.pos):
                            juego_pausado = True
                            gestor_musica.pausar()
                    elif not mostrar_pantalla_victoria and personaje.animacion_muerte_terminada:
                        if pantalla_gameover.fue_clic_en_restart(evento.pos):
                            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                            main(mostrar_inicio=False)
                            return

        # --- PANTALLA DE INICIO (berryknight.jpg) ---
        if estado_aplicacion == "START_MENU":
            gestor_musica.reproducir("cielo", bucle=-1)
            pantalla_inicio.actualizar_hover(pygame.mouse.get_pos())
            pygame.mouse.set_cursor(
                pygame.SYSTEM_CURSOR_HAND if pantalla_inicio.boton_hover else pygame.SYSTEM_CURSOR_ARROW
            )
            pantalla_inicio.dibujar(pantalla)
            pygame.display.flip()
            continue

        # --- PANTALLA DE VICTORIA (felicidades.jpg) ---
        if mostrar_pantalla_victoria:
            gestor_musica.reproducir("victoria", bucle=0)
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
            pantalla_victoria.dibujar(pantalla, fuente)
            pygame.display.flip()
            continue

        # --- SI ESTA EN PAUSA: CONGELAR LOGICA Y DIBUJAR ESCENA + PANEL DE PAUSA ---
        if juego_pausado:
            menu_pausa.actualizar_hover(pygame.mouse.get_pos(), esta_pausado=True)
            pygame.mouse.set_cursor(
                pygame.SYSTEM_CURSOR_HAND if menu_pausa.hay_hover_activo(True) else pygame.SYSTEM_CURSOR_ARROW
            )

            escenario.dibujar_fondo_y_nubes(pantalla, camara_x)
            escenario.dibujar_plataformas_y_suelo(pantalla, camara_x)

            for b in bonbons:
                if b.rect.right >= camara_x - 100 and b.rect.left <= camara_x + ANCHO_VENTANA + 100:
                    b.dibujar(pantalla, camara_x, fuente)

            for z in zoomies:
                if z.rect.right >= camara_x - 100 and z.rect.left <= camara_x + ANCHO_VENTANA + 100:
                    z.dibujar(pantalla, camara_x)

            if maldov.rect.right >= camara_x - 120 and maldov.rect.left <= camara_x + ANCHO_VENTANA + 120:
                maldov.dibujar(pantalla, camara_x)

            personaje.dibujar(pantalla, camara_x)
            zoomies_vivos = sum(1 for z in zoomies if z.esta_vivo)
            hud_juego.dibujar(pantalla, personaje, zoomies_vivos, maldov, fuente)

            menu_pausa.dibujar_overlay(pantalla, fuente)
            pygame.display.flip()
            continue

        # --- LOGICA PRINCIPAL DEL JUEGO ---
        teclas = pygame.key.get_pressed()

        personaje.actualizar(dt, teclas, escenario)

        if personaje.esta_vivo:
            controlador_turnos.actualizar(dt, personaje)

        for b in bonbons:
            b.actualizar(dt, personaje)

        for z in zoomies:
            z.actualizar(dt, personaje)

            if personaje.esta_vivo and personaje.hitbox_espada is not None and z.esta_vivo:
                if personaje.hitbox_espada.colliderect(z.rect):
                    dano_espada = VIDA_MAX_ZOOMIE if personaje.es_ataque_especial else 1
                    impacto_valido = z.recibir_dano_espada(dano_espada, personaje.id_ataque_actual)
                    if impacto_valido:
                        personaje.registrar_impacto_exitoso(
                            recargar_energia=not personaje.es_ataque_especial
                        )

            if personaje.esta_vivo and z.hitbox_boca is not None and not z.ya_hirio_en_este_turno:
                if z.hitbox_boca.colliderect(personaje.rect):
                    if personaje.recibir_dano(1):
                        z.ya_hirio_en_este_turno = True

        maldov.actualizar(dt, personaje, escenario.ancho_mundo)

        if personaje.esta_vivo and personaje.hitbox_espada is not None and maldov.esta_vivo:
            if personaje.hitbox_espada.colliderect(maldov.hitbox_cuerpo):
                dano_espada = VIDA_MAX_MALDOV if personaje.es_ataque_especial else 1
                impacto_valido = maldov.recibir_dano_espada(dano_espada, personaje.id_ataque_actual)
                if impacto_valido:
                    personaje.registrar_impacto_exitoso(
                        recargar_energia=not personaje.es_ataque_especial
                    )

        if personaje.esta_vivo and maldov.hitbox_lengua is not None and not maldov.ya_hirio_en_este_ataque:
            if maldov.hitbox_lengua.colliderect(personaje.rect):
                if personaje.recibir_dano(1):
                    maldov.ya_hirio_en_este_ataque = True

        if personaje.esta_vivo:
            for diente in maldov.proyectiles_dientes:
                if diente.activo and not diente.ya_impacto:
                    hitbox_diente = diente.rect.inflate(-6, -6)
                    if hitbox_diente.colliderect(personaje.rect):
                        diente.ya_impacto = True
                        diente.activo = False
                        personaje.recibir_dano(1)

        hud_juego.actualizar(dt, personaje.energia_espada)

        zoomies_vivos = sum(1 for z in zoomies if z.esta_vivo)

        # Activar pantalla de victoria tras derrotar al Jefe Final Maldov
        if personaje.esta_vivo and not maldov.esta_vivo:
            temporizador_victoria += dt
            if temporizador_victoria >= 1.1:
                mostrar_pantalla_victoria = True

        camara_objetivo = personaje.rect.centerx - (ANCHO_VENTANA // 2)
        camara_x = max(0.0, min(camara_objetivo, float(escenario.ancho_mundo - ANCHO_VENTANA)))

        # --- CONTROL DINAMICO DE MUSICA EN PARTIDA ---
        maldov_en_pantalla = (
            maldov.esta_vivo
            and maldov.rect.right >= camara_x
            and maldov.rect.left <= camara_x + ANCHO_VENTANA
        )

        if personaje.animacion_muerte_terminada:
            gestor_musica.reproducir("game_over", bucle=0)
        elif not personaje.esta_vivo:
            gestor_musica.detener()
        elif maldov_en_pantalla:
            gestor_musica.reproducir("maldov", bucle=-1)
        elif not maldov.esta_vivo:
            if gestor_musica.pista_actual == "maldov":
                gestor_musica.detener()
        else:
            gestor_musica.reproducir("cielo", bucle=-1)

        # --- DIBUJADO ORDENADO POR CAPAS ---
        if personaje.animacion_muerte_terminada:
            pantalla_gameover.actualizar_hover(pygame.mouse.get_pos())
            pygame.mouse.set_cursor(
                pygame.SYSTEM_CURSOR_HAND if pantalla_gameover.boton_hover else pygame.SYSTEM_CURSOR_ARROW
            )
            pantalla_gameover.dibujar(pantalla)
        else:
            escenario.dibujar_fondo_y_nubes(pantalla, camara_x)
            escenario.dibujar_plataformas_y_suelo(pantalla, camara_x)

            for b in bonbons:
                if b.rect.right >= camara_x - 100 and b.rect.left <= camara_x + ANCHO_VENTANA + 100:
                    b.dibujar(pantalla, camara_x, fuente)

            for z in zoomies:
                if z.rect.right >= camara_x - 100 and z.rect.left <= camara_x + ANCHO_VENTANA + 100:
                    z.dibujar(pantalla, camara_x)

            if maldov.rect.right >= camara_x - 120 and maldov.rect.left <= camara_x + ANCHO_VENTANA + 120:
                maldov.dibujar(pantalla, camara_x)

            personaje.dibujar(pantalla, camara_x)

            hud_juego.dibujar(pantalla, personaje, zoomies_vivos, maldov, fuente)

            if personaje.esta_vivo:
                menu_pausa.actualizar_hover(pygame.mouse.get_pos(), esta_pausado=False)
                pygame.mouse.set_cursor(
                    pygame.SYSTEM_CURSOR_HAND if menu_pausa.hay_hover_activo(False) else pygame.SYSTEM_CURSOR_ARROW
                )
                menu_pausa.dibujar_icono(pantalla)

                texto_controles = fuente.render(
                    "Izq/Der: Mover | SHIFT: Correr | Arriba/W: Saltar | ESPACIO: Atacar | E: Especial (3/3)",
                    True, COLOR_TEXTO
                )
                pantalla.blit(texto_controles, (15, 52))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main(mostrar_inicio=True)