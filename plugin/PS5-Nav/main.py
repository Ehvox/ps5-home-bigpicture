# PS5 Nav : partie Python (tourne en root, plugin.json "flags": ["root"]).
# Une seule méthode utile, volontairement étroite : set_ui_boost(bool).
#   True  -> interface réactive : CPU en "performance", GPU plancher 1000 MHz (plafond = celui enregistré).
#   False -> réglages normaux : CPU "schedutil", GPU = réglage enregistré (bc250-gpu-freq-restore, 350-2230).
# L'interface (dist/index.js) passe à True quand on touche la manette sur l'accueil, et à False
# après 150 s sans action ou dès qu'un jeu tourne. Au déchargement du plugin : False.
# Sans /var/lib/bc250-control (autre machine que la BC-250 avec son outillage) : ne fait rien.
import asyncio
import glob
import os

import decky

PERF = "/var/lib/bc250-control/bin/cyan-skillfish-performance-mode"
RESTORE = "/var/lib/bc250-control/bin/bc250-gpu-freq-restore"
STATE = "/var/lib/bc250-control/governor/freq-state"
BOOST_GPU_MIN = 1000
CPU_FAST = "performance"
CPU_NORMAL = "schedutil"


def _saved_gpu_max():
    # plafond GPU enregistré par l'utilisateur (freq-state B=), 2230 sinon
    try:
        with open(STATE) as f:
            kv = dict(l.strip().split("=", 1) for l in f if "=" in l)
        if kv.get("MODE") == "range":
            b = int(kv.get("B", "2230"))
            if BOOST_GPU_MIN <= b <= 2230:
                return b
    except Exception:
        pass
    return 2230


def _set_cpu(gov):
    n = 0
    for p in glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_governor"):
        try:
            with open(p) as f:
                if f.read().strip() == gov:
                    continue
            with open(p, "w") as f:
                f.write(gov)
            n += 1
        except OSError as e:
            decky.logger.warning(f"cpu {p}: {e}")
    return n


async def _run(*cmd):
    if not os.access(cmd[0], os.X_OK):
        return "absent"
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
    try:
        _, err = await asyncio.wait_for(proc.communicate(), 40)
    except asyncio.TimeoutError:
        proc.kill()
        return "timeout"
    return "ok" if proc.returncode == 0 else f"{proc.returncode} {err.decode(errors='replace')[-200:]}"


class Plugin:
    boost = None
    lock = None

    async def set_ui_boost(self, on):
        on = bool(on)
        if self.lock is None:
            self.lock = asyncio.Lock()
        if not os.access(PERF, os.X_OK):
            # pas une BC-250 avec l'outillage bc250-control : on ne touche à rien
            return None
        async with self.lock:
            if on == self.boost:
                return on
            self.boost = on
            if on:
                cpu = _set_cpu(CPU_FAST)
                gpu = await _run(PERF, "--range", str(BOOST_GPU_MIN), str(_saved_gpu_max()))
            else:
                cpu = _set_cpu(CPU_NORMAL)
                gpu = await _run(RESTORE)
            decky.logger.info(f"boost={on} cpu={cpu} coeurs changés gpu={gpu}")
            return on

    async def get_ui_boost(self):
        return self.boost

    async def _main(self):
        decky.logger.info("PS5 Nav backend prêt")

    async def _unload(self):
        self.boost = None
        await self.set_ui_boost(False)
