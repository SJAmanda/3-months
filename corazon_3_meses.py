"""
Corazón de "I LOVE YOU" — edición 3 meses
------------------------------------------
Requisitos:  pip install pygame
Música:      pon el mp3 junto a este archivo con el nombre "cancion.mp3"
             (suena del 0:53 al 1:13, se cambia abajo en INICIO/FIN_CANCION)
Ejecutar:    python corazon_3_meses.py          (pantalla completa)
             python corazon_3_meses.py --ventana (en ventana 1280x720)

Teclas:  ESPACIO = repetir animación   |   ESC = salir

Grabar a video (opcional, necesita ffmpeg instalado):
             python corazon_3_meses.py --grabar video.mp4 --ancho 1080 --alto 1920
"""

import math
import os
import random
import subprocess
import sys
import argparse

# ----------------------------------------------------------------
#  PERSONALIZA AQUÍ
# ----------------------------------------------------------------
TEXTO_CENTRAL = "I Love you"
TEXTO_MESES = "3 meses"
PALABRAS = ["I LOVE YOU", "love you", "I LOVE YOU", "I love you", "love you"]
PALABRAS_FONDO = ["love you", "3 meses", "love you", "I love you"]
ROJOS = [(255, 40, 30), (255, 70, 50), (230, 25, 25), (255, 95, 70), (200, 20, 20)]

# Canción
ARCHIVO_CANCION = "cancion.mp3"
INICIO_CANCION = 53.0       # 0:53
FIN_CANCION = 73.0          # 1:13
FADE_CANCION = 2.0          # segundos de desvanecido al final

# Línea de tiempo (segundos)
T_CONTORNO = (1.0, 7.5)     # se dibuja el contorno
T_RELLENO = (7.0, 17.0)     # se rellena el corazón
T_TEXTO = 17.5              # aparece "I Love you"
T_MESES = 19.0              # aparece "3 meses"
T_FADE_OUT = 30.0           # empieza a oscurecer
DURACION = 32.5
# ----------------------------------------------------------------


def corazon(t):
    """Curva paramétrica clásica del corazón (unidades ~ -16..16)."""
    x = 16 * math.sin(t) ** 3
    y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
    return x, y


def latido(t):
    """Escala del corazón con un 'lub-dub' suave."""
    if t < T_RELLENO[0]:
        return 1.0
    f = (t * 1.15) % 1.0
    a = math.exp(-((f - 0.08) ** 2) / 0.0025)
    b = 0.6 * math.exp(-((f - 0.30) ** 2) / 0.0025)
    return 1.0 + 0.035 * (a + b)


def suave(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def fuente(pg, nombres, tam, negrita=True):
    ruta = None
    for n in nombres.split(","):
        ruta = pg.font.match_font(n.strip(), bold=negrita)
        if ruta:
            break
    f = pg.font.Font(ruta, tam)
    if negrita and ruta is None:
        f.set_bold(True)
    return f


def mini_corazon(pg, tam, color):
    s = pg.Surface((tam, tam), pg.SRCALPHA)
    pts = []
    for i in range(40):
        x, y = corazon(i / 40 * 2 * math.pi)
        pts.append((tam / 2 + x * tam / 36, tam / 2 - y * tam / 36 - tam * 0.05))
    pg.draw.polygon(s, color, pts)
    return s


class Particula:
    __slots__ = ("hx", "hy", "nace", "surf", "fase", "vel", "dx", "dy", "brillo")

    def __init__(self, hx, hy, nace, surf):
        self.hx, self.hy, self.nace, self.surf = hx, hy, nace, surf
        self.fase = random.uniform(0, 6.28)
        self.vel = random.uniform(2.0, 5.0)
        ang = random.uniform(0, 6.28)
        d = random.uniform(1.5, 4.0)
        self.dx, self.dy = math.cos(ang) * d, math.sin(ang) * d
        self.brillo = random.uniform(0.65, 1.0)


class Flotante:
    __slots__ = ("x", "y", "vy", "surf", "alfa", "fase")

    def __init__(self, x, y, vy, surf, alfa):
        self.x, self.y, self.vy, self.surf, self.alfa = x, y, vy, surf, alfa
        self.fase = random.uniform(0, 6.28)


class Escena:
    def __init__(self, pg, W, H):
        self.pg, self.W, self.H = pg, W, H
        self.cx, self.cy = W / 2, H / 2 + min(W, H) * 0.02
        self.s = min(W, H) / 38.0
        random.seed(3)

        # --- superficies de palabras ---
        base = self.s / 18.0
        tams = [int(v * base) for v in (11, 13, 15, 17, 20)]
        self.fuentes = [fuente(pg, "arial,helvetica,dejavusans", max(8, t)) for t in tams]
        self.surfs = []      # una lista por tamaño de letra
        for f in self.fuentes:
            self.surfs.append([f.render(w, True, c) for w in PALABRAS for c in ROJOS])

        # --- partículas del contorno (en orden alrededor de la curva) ---
        self.particulas = []
        n_cont = 230
        a0, a1 = T_CONTORNO
        for i in range(n_cont):
            u = i / n_cont
            t = -0.15 + u * 2 * math.pi            # empieza cerca de la parte de arriba
            x, y = corazon(t)
            r = random.uniform(0.93, 1.02)
            nace = a0 + u * (a1 - a0) + random.uniform(-0.15, 0.15)
            self.particulas.append(Particula(x * r, y * r, nace, self._palabra(y * r)))

        # --- partículas de relleno (de afuera hacia adentro) ---
        relleno = []
        for _ in range(700):
            t = random.uniform(0, 2 * math.pi)
            r = math.sqrt(random.uniform(0.0, 0.88))
            x, y = corazon(t)
            relleno.append((r, x * r, y * r + random.uniform(-0.4, 0.4)))
        relleno.sort(key=lambda p: -p[0])
        b0, b1 = T_RELLENO
        for i, (_, x, y) in enumerate(relleno):
            u = i / len(relleno)
            nace = b0 + u * (b1 - b0) + random.uniform(-0.3, 0.3)
            self.particulas.append(Particula(x, y, nace, self._palabra(y)))

        # --- fondo: palabras y corazoncitos flotando ---
        ff = fuente(pg, "arial,helvetica,dejavusans", max(9, int(14 * base)), True)
        self.flotantes = []
        for _ in range(70):
            if random.random() < 0.7:
                surf = ff.render(random.choice(PALABRAS_FONDO), True, (255, 90, 90))
            else:
                surf = mini_corazon(pg, int(random.uniform(7, 13) * base), (255, 60, 70))
            self.flotantes.append(Flotante(random.uniform(0, W), random.uniform(0, H),
                                           random.uniform(8, 22) * base, surf,
                                           random.uniform(40, 110)))

        # --- resplandor rojo de fondo ---
        self.ambiente = pg.Surface((W, H))
        self.ambiente.fill((0, 0, 0))
        pequeño = pg.Surface((64, 64))
        for yy in range(64):
            for xx in range(64):
                d = math.hypot((xx - 32) / 32, (yy - 34) / 30)
                v = max(0.0, 1 - d) ** 2
                pequeño.set_at((xx, yy), (int(70 * v), int(6 * v), int(8 * v)))
        self.ambiente = pg.transform.smoothscale(pequeño, (W, H))

        # --- textos centrales ---
        tam_txt = int(self.s * 3.3)
        f1 = fuente(pg, "georgia,timesnewroman,times,dejavuserif", tam_txt)
        f2 = fuente(pg, "georgia,timesnewroman,times,dejavuserif", int(tam_txt * 0.78))
        self.txt1 = self._texto_brillante(f1, TEXTO_CENTRAL)
        self.txt2 = self._texto_brillante(f2, TEXTO_MESES)

        # óvalo oscuro (multiplicativo) detrás del texto
        sw, sh = int(self.s * 26), int(self.s * 10)
        m = pg.Surface((32, 16))
        for yy in range(16):
            for xx in range(32):
                d = math.hypot((xx - 15.5) / 16, (yy - 7.5) / 8)
                m.set_at((xx, yy), (int(255 * min(1, d)),) * 3)
        self.sombra = pg.transform.smoothscale(m, (sw, sh))

        self.capa = pg.Surface((W, H))
        self.gw, self.gh = max(1, W // 6), max(1, H // 6)

    def _palabra(self, hy):
        # cerca de la punta de abajo se usan letras más chicas para que no se 'salga'
        if hy < -12:
            tam = random.choice((0, 0, 1))
        elif hy < -7:
            tam = random.choice((0, 1, 2))
        else:
            tam = random.choice((0, 1, 2, 3, 4))
        return random.choice(self.surfs[tam])

    def _texto_brillante(self, f, texto):
        pg = self.pg
        blanco = f.render(texto, True, (255, 255, 255))
        w, h = blanco.get_size()
        pad = int(h * 0.8)
        base = pg.Surface((w + pad * 2, h + pad * 2))
        base.fill((0, 0, 0))
        rojo = f.render(texto, True, (255, 30, 40))
        for dx in (-2, 0, 2):
            for dy in (-2, 0, 2):
                base.blit(rojo, (pad + dx, pad + dy))
        g = pg.transform.smoothscale(base, (max(1, base.get_width() // 8), max(1, base.get_height() // 8)))
        g = pg.transform.smoothscale(g, base.get_size())
        final = pg.Surface(base.get_size())
        final.fill((0, 0, 0))
        final.blit(g, (0, 0))
        final.blit(g, (0, 0), special_flags=pg.BLEND_ADD)
        final.blit(blanco, (pad, pad))
        return final

    def dibujar(self, pantalla, t, dt):
        pg, W, H = self.pg, self.W, self.H
        capa = self.capa
        capa.fill((0, 0, 0))

        # fondo flotante
        for f in self.flotantes:
            f.y -= f.vy * dt
            if f.y < -30:
                f.y = H + 20
                f.x = random.uniform(0, W)
            a = f.alfa * (0.6 + 0.4 * math.sin(t * 1.5 + f.fase))
            f.surf.set_alpha(int(a * suave(t / 1.5)))
            capa.blit(f.surf, (f.x + math.sin(t * 0.7 + f.fase) * 6, f.y))

        # corazón
        k = latido(t) * self.s
        cx, cy = self.cx, self.cy
        lleno = suave((t - T_RELLENO[0]) / (T_RELLENO[1] - T_RELLENO[0]))
        for p in self.particulas:
            edad = t - p.nace
            if edad <= 0:
                continue
            e = suave(edad / 0.6)
            ox = p.dx * (1 - e) * self.s
            oy = p.dy * (1 - e) * self.s
            parpadeo = 0.72 + 0.28 * math.sin(t * p.vel + p.fase)
            a = 255 * e * parpadeo * p.brillo * (1 - 0.25 * lleno * (p.hx * p.hx + p.hy * p.hy < 40))
            surf = p.surf
            surf.set_alpha(int(a))
            x = cx + p.hx * k + ox + math.sin(t * 2 + p.fase) * 0.6
            y = cy - p.hy * k + oy
            capa.blit(surf, (x - surf.get_width() / 2, y - surf.get_height() / 2))

        # composición con brillo
        pantalla.blit(self.ambiente, (0, 0))
        amb_a = suave((t - 2) / 10)
        if amb_a < 1:
            negro = pg.Surface((W, H))
            negro.set_alpha(int(255 * (1 - amb_a)))
            pantalla.blit(negro, (0, 0))
        pantalla.blit(capa, (0, 0), special_flags=pg.BLEND_ADD)
        g = pg.transform.smoothscale(capa, (self.gw, self.gh))
        g = pg.transform.smoothscale(g, (W, H))
        g.fill((150, 150, 150), special_flags=pg.BLEND_MULT)
        pantalla.blit(g, (0, 0), special_flags=pg.BLEND_ADD)

        # sombra detrás del texto para que se lea
        a = suave((t - T_TEXTO + 0.5) / 2.0)
        if a > 0:
            v = int(255 - 150 * a)
            sombra = self.sombra.copy()
            sombra.fill((v, v, v), special_flags=pg.BLEND_MAX)
            pantalla.blit(sombra, (cx - sombra.get_width() / 2, cy + 1.2 * self.s - sombra.get_height() / 2),
                          special_flags=pg.BLEND_MULT)

        # textos centrales
        for surf, t0, dy in ((self.txt1, T_TEXTO, -0.2), (self.txt2, T_MESES, 3.0)):
            a = suave((t - t0) / 1.4)
            if a > 0:
                esc = 0.9 + 0.1 * a
                ss = surf if esc == 1 else pg.transform.smoothscale(
                    surf, (int(surf.get_width() * esc), int(surf.get_height() * esc)))
                tmp = ss.copy() if ss is surf else ss
                v = int(255 * a)
                tmp.fill((v, v, v), special_flags=pg.BLEND_MULT)
                pantalla.blit(tmp, (cx - tmp.get_width() / 2, cy + dy * self.s - tmp.get_height() / 2),
                              special_flags=pg.BLEND_ADD)

        # fundidos de entrada / salida
        oscuro = max(1 - suave(t / 1.0), suave((t - T_FADE_OUT) / (DURACION - T_FADE_OUT - 0.3)))
        if oscuro > 0:
            negro = pg.Surface((W, H))
            negro.set_alpha(int(255 * oscuro))
            pantalla.blit(negro, (0, 0))


def ruta_cancion():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), ARCHIVO_CANCION)


class Musica:
    """Reproduce solo el fragmento INICIO_CANCION -> FIN_CANCION."""

    def __init__(self, pg):
        self.pg = pg
        self.ok = False
        ruta = ruta_cancion()
        if not os.path.exists(ruta):
            print(f"(Sin música: no encontré {ARCHIVO_CANCION})")
            return
        try:
            pg.mixer.init()
            pg.mixer.music.load(ruta)
            self.ok = True
        except Exception as e:
            print("(No se pudo cargar la música:", e, ")")

    def iniciar(self):
        if not self.ok:
            return
        self.pg.mixer.music.stop()
        self.pg.mixer.music.set_volume(1.0)
        self.pg.mixer.music.play(start=INICIO_CANCION)
        self.fade = False

    def actualizar(self, t):
        if not self.ok or self.fade:
            return
        if t >= (FIN_CANCION - INICIO_CANCION) - FADE_CANCION:
            self.pg.mixer.music.fadeout(int(FADE_CANCION * 1000))
            self.fade = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ventana", action="store_true")
    ap.add_argument("--grabar", metavar="SALIDA.mp4")
    ap.add_argument("--ancho", type=int, default=1080)
    ap.add_argument("--alto", type=int, default=1920)
    ap.add_argument("--fps", type=int, default=30)
    args = ap.parse_args()

    if args.grabar:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame as pg
    pg.init()

    if args.grabar:
        W, H = args.ancho, args.alto
        pantalla = pg.display.set_mode((W, H))
    elif args.ventana:
        pantalla = pg.display.set_mode((1280, 720))
    else:
        pantalla = pg.display.set_mode((0, 0), pg.FULLSCREEN)
    W, H = pantalla.get_size()
    pg.display.set_caption(f"{TEXTO_CENTRAL} - {TEXTO_MESES}")
    pg.mouse.set_visible(False)

    escena = Escena(pg, W, H)

    if args.grabar:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(args.fps), "-i", "-"]
        if os.path.exists(ruta_cancion()):
            dur = FIN_CANCION - INICIO_CANCION
            cmd += ["-ss", str(INICIO_CANCION), "-t", str(dur), "-i", ruta_cancion(),
                    "-af", f"afade=t=in:d=0.5,afade=t=out:st={dur - FADE_CANCION}:d={FADE_CANCION}",
                    "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.grabar]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        dt = 1 / args.fps
        for i in range(int(DURACION * args.fps)):
            escena.dibujar(pantalla, i * dt, dt)
            ff.stdin.write(pg.image.tobytes(pantalla, "RGB"))
        ff.stdin.close()
        ff.wait()
        print("Listo:", args.grabar)
        return

    musica = Musica(pg)
    musica.iniciar()
    reloj = pg.time.Clock()
    t = 0.0
    while True:
        dt = reloj.tick(60) / 1000
        for e in pg.event.get():
            if e.type == pg.QUIT or (e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE):
                pg.quit()
                sys.exit()
            if e.type == pg.KEYDOWN and e.key == pg.K_SPACE:
                escena = Escena(pg, W, H)
                t = 0.0
                musica.iniciar()
        musica.actualizar(t)
        t = min(t + dt, DURACION - 0.6)   # se queda en el final hasta que salgas
        escena.dibujar(pantalla, t, dt)
        pg.display.flip()


if __name__ == "__main__":
    main()
