#!/usr/bin/env python3
# Commandes de la manette dans l'onglet Médias : trois modèles Steam Input pour la DualSense, choisis tout seuls par PS5 Nav au
# premier lancement d'un service. « tv » = tout au D-pad (YouTube télé), « web » = flèches d'un élément à l'autre + souris au stick droit (sites), « android » = applis Android TV. À relancer si une
# mise à jour de Steam les efface. Revert : supprimer les fichiers controller_ps5_medias_*.vdf.
import os

OUT = os.path.expanduser("~/.local/share/Steam/controller_base/templates")
K = "key_press "
ARROWS = {"dpad_north": K + "UP_ARROW", "dpad_south": K + "DOWN_ARROW", "dpad_east": K + "RIGHT_ARROW", "dpad_west": K + "LEFT_ARROW"}
REP = {"hold_repeats": "1", "repeat_rate": "180"}


def node(d, n=1):
    t = "\t" * n
    return "".join(f'{t}"{k}"\n{t}{{\n{node(v, n + 1)}{t}}}\n' if isinstance(v, dict) else f'{t}"{k}"\t\t"{v}"\n' for k, v in d)


def group(i, mode, inputs, settings=None, act=None):
    ins = []
    for name, b in inputs.items():
        b = b if isinstance(b, list) else [b]
        full = [("bindings", [("binding", x) for x in b])]
        if act:
            full.append(("settings", list(act.items())))
        ins.append((name, [("activators", [("Full_Press", full)])]))
    g = [("id", str(i)), ("mode", mode), ("inputs", ins)]
    if settings:
        g.append(("settings", list(settings.items())))
    return ("group", g)


def fix(d):   # listes de couples -> sections
    return [(k, D(fix(v)) if isinstance(v, list) else v) for k, v in d]


class D(dict):
    def __init__(self, pairs):
        super().__init__()
        self.p = pairs

    def __iter__(self):
        return iter(self.p)


def layout(title, desc, diamond, left, right, trig, switches):
    g = [group(0, "four_buttons", diamond), group(1, "dpad", ARROWS, {"requires_click": "0"}, REP), left(3), right(8),
         group(4, "trigger", {"edge": trig[0]}), group(5, "trigger", {"edge": trig[1]}), group(6, "switches", switches),
         group(9, "absolute_mouse", {"click": "mouse_button LEFT"}, {"sensitivity": "145"})]
    src = {6: "switch", 0: "button_diamond", 3: "joystick", 4: "left_trigger", 5: "right_trigger", 8: "right_joystick", 1: "dpad", 9: "center_trackpad"}
    doc = [("version", "3"), ("title", title), ("description", desc), ("controller_type", "controller_ps5")] + g + [
        ("preset", [("id", "0"), ("name", "Default"), ("group_source_bindings", [(str(i), s + " active") for i, s in src.items()])]),
        ("settings", [("left_trackpad_mode", "0"), ("right_trackpad_mode", "0")])]
    return '"controller_mappings"\n{\n' + node(fix(doc)) + "}\n"


arrows = lambda i: group(i, "dpad", ARROWS, {"requires_click": "0", "edge_binding_radius": "24995"}, REP)
mouse = lambda i: group(i, "joystick_mouse", {"click": "mouse_button LEFT"}, {"sensitivity": "110"})
wheel = lambda i: group(i, "dpad", {"dpad_north": "mouse_wheel SCROLL_UP", "dpad_south": "mouse_wheel SCROLL_DOWN"}, {"requires_click": "0"}, {"hold_repeats": "1", "repeat_rate": "90"})
L = {
    "tv": layout("Médias - télé", "Interface télé : D-pad ou stick gauche, croix valide, rond revient", {"button_a": K + "RETURN", "button_b": K + "ESCAPE", "button_x": K + "SPACE", "button_y": K + "TAB"},
                 arrows, mouse, (K + "LEFT_ARROW", K + "RIGHT_ARROW"), {"button_escape": K + "RETURN", "button_menu": K + "ESCAPE", "left_bumper": K + "LEFT_ARROW", "right_bumper": K + "RIGHT_ARROW"}),
    "android": layout("Médias - appli Android", "Interface télé : D-pad ou stick gauche, croix valide, rond revient (F8, voir retour.py)", {"button_a": K + "RETURN", "button_b": K + "F8", "button_x": K + "SPACE", "button_y": K + "TAB"},
                 arrows, mouse, (K + "LEFT_ARROW", K + "RIGHT_ARROW"), {"button_escape": K + "RETURN", "button_menu": K + "F8", "left_bumper": K + "LEFT_ARROW", "right_bumper": K + "RIGHT_ARROW"}),
    "web": layout("Médias - site", "Site web : croix directionnelle ou stick gauche pour aller d'un élément à l'autre, croix valide, rond revient, stick droit = souris, R2 clique, L1 R1 défilent",
                  {"button_a": K + "RETURN", "button_b": [K + "LEFT_ALT", K + "LEFT_ARROW"], "button_x": K + "SPACE", "button_y": K + "F"},
                  arrows, mouse, (K + "ESCAPE", "mouse_button LEFT"), {"button_escape": K + "RETURN", "button_menu": K + "ESCAPE", "left_bumper": "mouse_wheel SCROLL_UP", "right_bumper": "mouse_wheel SCROLL_DOWN"}),
}
for n, t in L.items():
    p = os.path.join(OUT, f"controller_ps5_medias_{n}.vdf")
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)
    print("écrit :", p, len(t))
