#!/usr/bin/env python3
"""--reel DOSSIER (utilisé par le plugin) : intègre un dossier de sons nommés par action. Sinon (ancien mode, noms de Steam) :
sons d'interface ORIGINAUX dans l'esprit de la PS5 (courts, feutrés, cristallins), synthétisés ici :
aucun son de Sony n'est copié. Écrit sounds/<nom Steam>.wav (pour écouter) et les intègre au plugin
PS5 Nav (bloc « sons » de plugin/PS5-Nav/dist/index.js), qui remplace les sons de Steam par ceux-ci.

Usage : python3 -I ps5-sounds.py [volume 0..1, défaut 0,85] [--pack DOSSIER] [--out index.js]   puis recharger le plugin.
  --pack DOSSIER : pack de sons fourni par l'utilisateur (fichiers « Navigation.mp3 », « Navigation_Enter.mp3 »…,
                   nommage des packs « PS5 » d'Audio Loader) ; remplace les sons correspondants (table PACK_MAP),
                   volumes égalisés sur ceux de Steam (ffmpeg). Les sons absents du pack restent les sons originaux.
                   Un pack n'est jamais copié dans le dépôt : il n'est intégré qu'au plugin installé localement.
"""
import argparse, base64, io, math, os, random, re, shutil, struct, subprocess, sys, tempfile, wave

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
ap = argparse.ArgumentParser()
ap.add_argument("vol", nargs="?", type=float, default=0.85)
ap.add_argument("--pack")
ap.add_argument("--out")
ap.add_argument("--reel", help="dossier de sons nommés par action (nav, enter, back, prompt, promptok, options, ccon, ccoff, kbdopen, kbdclose, kbdnav, notif, trophy, home), déjà au bon volume : intégrés tels quels")
ARGS = ap.parse_args()
VOL = ARGS.vol
ACTIONS = ["nav", "enter", "back", "prompt", "promptok", "options", "ccon", "ccoff", "kbdopen", "kbdclose", "kbdnav", "notif", "trophy", "home"]
if ARGS.reel:
    out = []
    for a in ACTIONS:
        f = next((os.path.join(ARGS.reel, a + e) for e in (".flac", ".wav", ".ogg", ".mp3") if os.path.exists(os.path.join(ARGS.reel, a + e))), None)
        if not f:
            print("absent :", a); continue
        out.append(f'  "{a}": ["audio/{os.path.splitext(f)[1][1:]}", "{base64.b64encode(open(f, "rb").read()).decode()}"],\n')
    block = "// <sons> GÉNÉRÉ par ps5-sounds.py --reel : ne pas modifier à la main\nconst PS5_SOUNDS = {\n" + "".join(out) + "};\n// </sons>"
    idx = ARGS.out or os.path.join(HERE, "plugin", "PS5-Nav", "dist", "index.js")
    js = open(idx, encoding="utf-8").read()
    js = re.sub(r"// <sons>.*?// </sons>", lambda m: block, js, flags=re.S)
    open(idx, "w", encoding="utf-8").write(js)
    print(f"{len(out)} sons intégrés à {idx} ({len(block) // 1024} Kio)"); sys.exit()
rnd = random.Random(7)


def silence(sec):
    return [0.0] * int(SR * sec)


def tone(freq, dur, amp, attack=0.002, decay=0.05, start=0.0, partials=((1, 1.0), (2.0, 0.12), (2.76, 0.05)), total=None):
    """Note de type « verre » : quelques partiels, attaque courte, décroissance exponentielle."""
    n = int(SR * (total or (start + dur)))
    out = [0.0] * n
    s0 = int(SR * start)
    for i in range(int(SR * dur)):
        t = i / SR
        env = (t / attack if t < attack else 1.0) * math.exp(-(t - min(t, attack)) / decay)
        v = sum(a * math.sin(2 * math.pi * freq * m * t) for m, a in partials)
        if s0 + i < n:
            out[s0 + i] += amp * env * v
    return out


def whoosh(dur, amp, f0, f1, start=0.0, total=None):
    """Souffle filtré dont la « couleur » glisse de f0 à f1 Hz (passe-bande simple sur bruit)."""
    n = int(SR * (total or (start + dur)))
    out = [0.0] * n
    s0 = int(SR * start)
    lp1 = lp2 = 0.0
    for i in range(int(SR * dur)):
        t = i / dur / SR
        f = f0 * (f1 / f0) ** t
        a = 1 - math.exp(-2 * math.pi * f / SR)
        x = rnd.uniform(-1, 1)
        lp1 += a * (x - lp1)
        lp2 += a * 0.5 * (lp1 - lp2)
        env = math.sin(math.pi * t) ** 2
        if s0 + i < n:
            out[s0 + i] += amp * env * (lp1 - lp2) * 3
    return out


def mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    return out


def wav_bytes(samples):
    fade = int(SR * 0.004)
    for i in range(min(fade, len(samples))):           # petite rampe de fin : pas de clic
        samples[-1 - i] *= i / fade
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s * VOL)) * 32767)) for s in samples))
    return buf.getvalue()


E6, G6, A6, B6, C7, D7, E7 = 1318.5, 1568.0, 1760.0, 1975.5, 2093.0, 2349.3, 2637.0
SOUNDS = {
    # déplacement : « tic » cristallin très court
    "deck_ui_navigation":        tone(E7, 0.09, 0.08, decay=0.018),
    "deck_ui_tile_scroll":       tone(D7, 0.09, 0.07, decay=0.016),
    "deck_ui_misc_10":           tone(E7, 0.09, 0.08, decay=0.018),   # déplacement dans la rangée de l'accueil (relevé 18/12)
    "deck_ui_misc_01":           tone(C7, 0.09, 0.08, decay=0.018),
    "deck_ui_misc_08":           tone(A6, 0.10, 0.12, decay=0.022),
    "deck_ui_typing":            tone(D7, 0.05, 0.07, decay=0.010),
    "deck_ui_volume":            tone(E7, 0.06, 0.09, decay=0.012),
    "deck_ui_slider_up":         tone(E7, 0.06, 0.09, decay=0.012),
    "deck_ui_slider_down":       tone(D7, 0.06, 0.09, decay=0.012),
    "deck_ui_tab_transition_01": mix(tone(A6, 0.12, 0.13, decay=0.03), whoosh(0.10, 0.05, 2500, 6000)),
    # validation : deux notes montantes ; interrupteurs
    "deck_ui_default_activation": mix(tone(G6, 0.25, 0.15, decay=0.06), tone(C7, 0.25, 0.15, decay=0.08, start=0.035)),
    "deck_ui_switch_toggle_on":  mix(tone(A6, 0.15, 0.12, decay=0.035), tone(E7, 0.15, 0.10, decay=0.04, start=0.03)),
    "deck_ui_switch_toggle_off": mix(tone(E7, 0.15, 0.10, decay=0.035), tone(A6, 0.15, 0.12, decay=0.04, start=0.03)),
    # entrer / sortir d'une page : souffle + note
    "deck_ui_into_game_detail":  mix(whoosh(0.22, 0.07, 900, 5000), tone(B6, 0.3, 0.11, decay=0.08, start=0.08)),
    "deck_ui_out_of_game_detail": mix(whoosh(0.20, 0.07, 5000, 900), tone(E6, 0.3, 0.11, decay=0.07, start=0.06)),
    "deck_ui_show_modal":        mix(whoosh(0.16, 0.06, 1200, 5500), tone(C7, 0.2, 0.08, decay=0.05, start=0.06)),
    "deck_ui_hide_modal":        whoosh(0.14, 0.06, 5500, 1200),
    "deck_ui_side_menu_fly_in":  whoosh(0.18, 0.07, 1000, 4500),
    "deck_ui_side_menu_fly_out": whoosh(0.16, 0.07, 4500, 1000),
    # bout de liste : petit son sourd
    "deck_ui_bumper_end_02":     tone(330.0, 0.12, 0.18, decay=0.03, partials=((1, 1.0), (2.0, 0.2))),
    "bumper_end":                tone(330.0, 0.12, 0.18, decay=0.03, partials=((1, 1.0), (2.0, 0.2))),
    # notifications : carillon doux
    "deck_ui_toast":             mix(tone(E6, 0.5, 0.12, decay=0.12), tone(A6, 0.5, 0.11, decay=0.15, start=0.09)),
    "deck_ui_message_toast":     mix(tone(A6, 0.5, 0.11, decay=0.12), tone(E7, 0.5, 0.09, decay=0.15, start=0.08)),
    "deck_ui_achievement_toast": mix(tone(E6, 0.8, 0.11, decay=0.18), tone(B6, 0.8, 0.10, decay=0.2, start=0.08),
                                     tone(E7, 0.8, 0.08, decay=0.25, start=0.16)),
    # lancement d'un jeu : nappe douce qui monte puis s'éteint
    "deck_ui_launch_game": mix(*[tone(f, 1.6, a, attack=0.09, decay=0.45, start=s, partials=((1, 1.0), (2.0, 0.06)))
                                 for f, a, s in ((523.25, .07, 0), (659.25, .06, .05), (783.99, .06, .10), (1046.5, .05, .15), (1568.0, .03, .22))],
                               whoosh(0.9, 0.035, 600, 7000)),
}

os.makedirs(os.path.join(HERE, "sounds"), exist_ok=True)
data = {}
for name, s in SOUNDS.items():
    b = wav_bytes(list(s))
    open(os.path.join(HERE, "sounds", name + ".wav"), "wb").write(b)
    data[name] = ("audio/wav", base64.b64encode(b).decode())

# pack utilisateur : fichier du pack -> sons de Steam qu'il remplace
PACK_MAP = {
    "Navigation":          ["deck_ui_navigation", "deck_ui_misc_10", "deck_ui_tile_scroll", "deck_ui_misc_01",
                            "deck_ui_tab_transition_01", "deck_ui_slider_up", "deck_ui_slider_down"],
    "Navigation_Enter":    ["deck_ui_default_activation", "deck_ui_into_game_detail", "deck_ui_switch_toggle_on"],
    "Navigation_Back":     ["deck_ui_out_of_game_detail", "deck_ui_switch_toggle_off", "deck_ui_misc_08"],
    "Prompt":              ["deck_ui_show_modal"],
    "Prompt_Back":         ["deck_ui_hide_modal"],
    "Prompt_Enter":        ["deck_ui_launch_game"],
    "Control Center_On":   ["deck_ui_side_menu_fly_in"],
    "Control Center_Off":  ["deck_ui_side_menu_fly_out"],
    "Trophy_Notification": ["deck_ui_achievement_toast", "deck_ui_toast", "deck_ui_message_toast"],
}
TARGET_MEAN_DB = -29.0   # volume moyen visé (sons de Steam : -26 à -39 dB)
src = "sons originaux"
if ARGS.pack:
    src = "pack " + os.path.basename(os.path.normpath(ARGS.pack)) + " + sons originaux pour le reste"
    for base, names in PACK_MAP.items():
        f = next((os.path.join(ARGS.pack, base + e) for e in (".mp3", ".ogg", ".wav", ".flac") if os.path.exists(os.path.join(ARGS.pack, base + e))), None)
        if not f:
            print("absent du pack :", base); continue
        det = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "volumedetect", "-f", "null", "/dev/null"],
                             capture_output=True, text=True).stderr
        mean = float(re.search(r"mean_volume: (-?[0-9.]+) dB", det).group(1))
        gain = TARGET_MEAN_DB - mean + 20 * math.log10(max(VOL, 1e-3) / 0.85)
        # WAV mono 16 bits (décodage quasi instantané, pas de délai d'encodeur MP3) ; silence de tête et de fin coupé
        af = (f"silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.003,"
              f"areverse,silenceremove=start_periods=1:start_threshold=-60dB:start_silence=0.05,areverse,"
              f"volume={gain:.1f}dB,alimiter=limit=0.9")
        with tempfile.NamedTemporaryFile(suffix=".wav") as t:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-af", af, "-ac", "1", "-ar", "44100",
                            "-c:a", "pcm_s16le", t.name], check=True)
            b = open(t.name, "rb").read()
        print(f"pack : {base:20s} moyenne {mean:6.1f} dB -> gain {gain:+5.1f} dB, {len(b) // 1024} Kio -> {', '.join(names)}")
        # le 1er nom porte les données, les autres sont des alias (évite de dupliquer le base64)
        data[names[0]] = ("audio/wav", base64.b64encode(b).decode())
        for n in names[1:]:
            data[n] = ("alias", names[0])

block = f"// <sons> GÉNÉRÉ par ps5-sounds.py ({src}) : ne pas modifier à la main\nconst PS5_SOUNDS = {{\n" + \
        "".join(f'  "{k}": ["{m}", "{v}"],\n' for k, (m, v) in data.items()) + "};\n// </sons>"
idx = ARGS.out or os.path.join(HERE, "plugin", "PS5-Nav", "dist", "index.js")
js = open(idx).read()
if "// <sons>" in js:
    js = re.sub(r"// <sons>.*?// </sons>", lambda m: block, js, flags=re.S)
else:
    js = js.replace("const definePlugin", block + "\n\nconst definePlugin", 1)
open(idx, "w").write(js)
print(f"{len(data)} sons intégrés à {idx} ({src} ; {sum(len(v) for m, v in data.values() if m != 'alias') // 1024} Kio base64)")
