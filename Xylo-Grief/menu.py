#!/usr/bin/env python3
"""Xylo-Grief interactive menu — full 11-section stateful CLI UI. Made with love by RepRap"""
import os, sys, json, time, shutil, subprocess, re

if os.name == "nt":
    os.system("")
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.SetConsoleOutputCP(65001)
        k.SetConsoleCP(65001)
        h = k.GetStdHandle(-11)
        mode = ctypes.c_uint()
        k.GetConsoleMode(h, ctypes.byref(mode))
        k.SetConsoleMode(h, mode.value | 0x0004)
    except Exception:
        pass

ROOT = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(ROOT, "xylo_grief.py")
STATE_FILE = os.path.join(ROOT, "menu_state.json")

# ── palette ─────────────────────────────────────────────────────────────────
def rgb(r, g, b): return f"\x1b[38;2;{r};{g};{b}m"
RESET = "\x1b[0m"; BOLD = "\x1b[1m"; DIM = "\x1b[2m"
WHITE = rgb(220, 223, 228); GRAY = rgb(110, 118, 129); MUTED = rgb(72, 79, 88)
ORANGE = rgb(245, 182, 109); TEAL = rgb(112, 192, 186); RED = rgb(247, 118, 142)
GREEN = rgb(158, 206, 106); CYAN = rgb(122, 162, 247); PURPLE = rgb(187, 154, 247)

LOGO = [
    "██╗  ██╗██╗   ██╗██╗      ██████╗ ",
    "╚██╗██╔╝╚██╗ ██╔╝██║     ██╔═══██╗",
    " ╚███╔╝  ╚████╔╝ ██║     ██║   ██║",
    " ██╔██╗   ╚██╔╝  ██║     ██║   ██║",
    "██╔╝ ██╗   ██║   ███████╗╚██████╔╝",
    "╚═╝  ╚═╝   ╚═╝   ╚══════╝ ╚═════╝ ",
]
LOGO_COLORS = [
    rgb(112, 192, 186), rgb(132, 196, 200), rgb(170, 200, 214),
    rgb(220, 200, 180), rgb(245, 182, 109), rgb(245, 182, 109),
]

W = 78

VECTORS = [
    ("botflood",       "modules/attacks/botflood.py",       "mass bot join / name flood"),
    ("packetflood",    "modules/attacks/packetflood.py",    "per-packet-type flood"),
    ("lagmachine",     "modules/attacks/lagmachine.py",     "chunk-load lag machine"),
    ("crash",          "modules/attacks/crash.py",          "version-gated crash exploits"),
    ("statusslam",     "modules/attacks/statusslam.py",     "MOTD / status ping flood"),
    ("bookban",        "modules/attacks/bookban.py",        "oversized book NBT bomb"),
    ("chats",          "modules/attacks/chats.py",          "chat / command spam"),
    ("entityflood",    "modules/attacks/entityflood.py",    "entity spawn flood"),
    ("worldgrief",     "modules/attacks/worldgrief.py",     "authenticated block grief"),
    ("handshakeabuse", "modules/attacks/handshakeabuse.py", "malformed handshake abuse"),
    ("reconnectstorm", "modules/attacks/reconnectstorm.py", "login/logout cycling"),
    ("signspam",       "modules/attacks/signspam.py",       "sign / command block NBT spam"),
    ("pluginabuse",    "modules/attacks/pluginabuse.py",    "plugin exploit dispatch"),
    ("resourcehog",    "modules/attacks/resourcehog.py",    "server resource exhaustion"),
    ("worldeditgrief", "modules/attacks/worldeditgrief.py", "WE/FAWE command abuse"),
    ("nethergrief",    "modules/attacks/nethergrief.py",    "portal / nether chunk gen"),
]
DOS_TYPES = ["syn", "udp", "icmp", "http", "query", "rcon", "slowloris", "pps", "amplif"]

def dos_available():
    return os.path.exists(os.path.join(ROOT, "modules", "attacks", "dos.py"))

def vector_available(name):
    if name.startswith("dos:"):
        return dos_available()
    for v, path, _ in VECTORS:
        if v == name:
            return os.path.exists(os.path.join(ROOT, path))
    return False

def available_vectors():
    out = [v for v, p, _ in VECTORS if os.path.exists(os.path.join(ROOT, p))]
    if dos_available():
        out += [f"dos:{t}" for t in DOS_TYPES]
    return out

# ── state ────────────────────────────────────────────────────────────────────
DEFAULT_STATE = {
    "target": {"host": "", "port": 25565, "version": "auto", "threads": 10, "delay": 0},
    "vectors": ["botflood"],
    "bots": {"count": 100, "name_mode": "random", "join_rate": 10, "reconnect": True},
    "proxies": {"file": "proxies.txt", "mode": "round-robin", "rotate": False},
    "dos": {"enabled": False, "type": "syn", "rate": 10000, "pps": 0,
            "duration": 60, "spoof": False, "port": 25565},
    "orchestrator": {"ramp_up": 0, "stagger": 0, "auto_switch": False,
                     "failover": False, "duration": 120},
    "scan": {"host": "", "ports": "25565"},
}

def load_state():
    out = json.loads(json.dumps(DEFAULT_STATE))
    try:
        with open(STATE_FILE) as f:
            s = json.load(f)
        for k, v in s.items():
            if isinstance(v, dict) and k in out:
                out[k].update(v)
            else:
                out[k] = v
    except Exception:
        pass
    return out

def save_state(s):
    try:
        with open(STATE_FILE, "w") as f:
            json.dump(s, f, indent=2)
    except Exception:
        pass

# ── drawing ──────────────────────────────────────────────────────────────────
def clear():
    os.system("cls" if os.name == "nt" else "clear")

def vlen(s):
    return len(re.sub(r"\x1b\[[0-9;]*m", "", s))

def side(content=""):
    pad = max(W - vlen(content), 0)
    return GRAY + "│" + RESET + " " + content + " " * pad + GRAY + "│" + RESET

def centered(text):
    pad = max((W - vlen(text)) // 2, 0)
    return " " * pad + text

def divider():
    return GRAY + "├" + "─" * (W + 2) + "┤" + RESET

def top_border(title):
    fill = max(W - vlen(title) - 1, 1)
    return (GRAY + "╭─" + RESET + f" {BOLD}{WHITE}{title}{RESET} "
            + GRAY + "─" * fill + "╮" + RESET)

def bottom_border():
    return GRAY + "╰" + "─" * (W + 2) + "╯" + RESET

# ── prompts ──────────────────────────────────────────────────────────────────
def ask(prompt, default=None):
    if default is not None:
        v = input(f"  {TEAL}{prompt}{RESET} {MUTED}[{default}]{RESET}: ").strip()
        return v if v else str(default)
    return input(f"  {TEAL}{prompt}{RESET}: ").strip()

def ask_int(prompt, default=0):
    while True:
        v = ask(prompt, default)
        try:
            return int(v)
        except ValueError:
            print(f"  {RED}not a number{RESET}")

def ask_bool(prompt, default=False):
    v = ask(f"{prompt} (y/n)", "y" if default else "n").lower()
    return v in ("y", "yes", "1", "true")

def pause():
    input(f"\n  {MUTED}press Enter to return...{RESET}")

def section(title):
    clear()
    print(top_border(title))
    print()

def run_cmd(args):
    cmd = [sys.executable, CLI] + args
    print(f"\n  {MUTED}› {GRAY}{' '.join(cmd)}{RESET}\n")
    try:
        subprocess.run(cmd, cwd=ROOT)
    except KeyboardInterrupt:
        print(f"\n  {RED}! interrupted{RESET}")
    except Exception as e:
        print(f"  {RED}! failed: {e}{RESET}")
    pause()

# ── main screen ──────────────────────────────────────────────────────────────
def draw_screen(s):
    clear()
    t = s["target"]; b = s["bots"]; d = s["dos"]; o = s["orchestrator"]

    # top bar
    tab = f" {BOLD}{WHITE}XyloGrief{RESET} {GRAY}· v1.0 {RESET}"
    right = f" {GRAY}xylo_grief.py {RESET}"
    fill = max(W - vlen(tab) - vlen(right) - 1, 1)
    print(GRAY + "╭─" + RESET + tab + GRAY + "─" * fill + RESET + right + GRAY + "╮" + RESET)

    # logo
    print(side(""))
    for i, line in enumerate(LOGO):
        print(side(centered(LOGO_COLORS[i] + BOLD + line + RESET)))
    print(side(""))
    print(side(centered(f"{ORANGE}Made with love by RepRap♡{RESET}  {GRAY}· Minecraft Server Disruption Suite ·{RESET}")))
    print(side(centered(f"{MUTED}protocol 1.8–1.21 · multi-vector · broadcast · discord c2{RESET}")))
    print(side(""))
    print(divider())

    # live config summary
    tgt = f"{t['host']}:{t['port']}" if t["host"] else "not set"
    tcol = WHITE if t["host"] else MUTED
    vs = f"{len(s['vectors'])} selected" if s["vectors"] else "none"
    status = (f"{GRAY}target{RESET} {tcol}{tgt}{RESET}  {GRAY}·{RESET}  "
              f"{GRAY}vectors{RESET} {WHITE}{vs}{RESET}  {GRAY}·{RESET}  "
              f"{GRAY}bots{RESET} {WHITE}{b['count']}{RESET}  {GRAY}·{RESET}  "
              f"{GRAY}dos{RESET} {WHITE}{d['type'] if d['enabled'] else 'off'}{RESET}")
    print(side(status))
    print(side(""))
    print(divider())

    # menu items: (key, name, dynamic description, color)
    vshort = ",".join(s["vectors"][:2]) + ("…" if len(s["vectors"]) > 2 else "") if s["vectors"] else "—"
    prox = s["proxies"]
    items = [
        ("1",  "Target",        f"{tgt} · v{t['version']} · {t['threads']}T" if t["host"] else "host, port, protocol, threads, delay", TEAL),
        ("2",  "Vectors",       f"{vs}: {vshort}" if s["vectors"] else "multi-select attack vectors", ORANGE),
        ("3",  "Bots",          f"{b['count']} bots · {b['name_mode']} · {b['join_rate']}/s", TEAL),
        ("4",  "Proxies",       f"{prox['file']} · {prox['mode']} · rotate={'on' if prox['rotate'] else 'off'}", TEAL),
        ("5",  "DoS",           f"on · {d['type']} · {d['rate']} pps · {d['duration']}s" if d["enabled"] else "off — configure raw-socket DoS", RED),
        ("6",  "Orchestrator",  f"ramp {o['ramp_up']}s · stagger {o['stagger']}s · dur {o['duration']}s", TEAL),
        ("7",  "Exploits",      "version-gated exploit database", TEAL),
        ("8",  "Launch Attack", "build & run attack command" if t["host"] and s["vectors"] else "set target [1] and vectors [2] first", GREEN),
        ("9",  "Scanner",       "port / version / plugin fingerprint", CYAN),
        ("10", "View Config",   "full settings dump", GRAY),
        ("11", "Wipe",          "delete configs, logs, cache, reports", RED),
    ]
    for num, name, desc, col in items:
        num_s = f"{BOLD}{col}[{num:>2}]{RESET}"
        name_s = f"{WHITE}{name:<12}{RESET}"
        print(side(f"  {num_s}  {name_s} {GRAY}·{RESET} {MUTED}{desc}{RESET}"))
    print(side(""))
    print(side(centered(f"{BOLD}{RED}[0]{RESET}  {WHITE}Exit{RESET}    {MUTED}·    {BOLD}{TEAL}[q]{RESET} {WHITE}Quit{RESET}")))
    print(side(""))
    print(bottom_border())
    print(GRAY + "  ─[ " + RESET + TEAL + "1–11" + RESET + GRAY + " → Select ]─[ " + RESET + ORANGE + "0 / q" + RESET + GRAY + " → Exit ]─[ " + RESET + CYAN + "h" + RESET + GRAY + " → CLI help ]─" + RESET)
    print()

# ── [1] Target ───────────────────────────────────────────────────────────────
def cfg_target(s):
    t = s["target"]
    section("Target Configuration")
    host = ask("Host", t["host"] or "-")
    t["host"] = "" if host == "-" else host
    t["port"] = ask_int("Port", t["port"])
    t["version"] = ask("Protocol version (auto|1.8.9|1.12.2|1.16.5|1.19.4|1.20.4|1.21)", t["version"])
    t["threads"] = ask_int("Threads", t["threads"])
    t["delay"] = ask_int("Delay ms between joins", t["delay"])
    save_state(s)
    print(f"\n  {GREEN}saved{RESET}")
    pause()

# ── [2] Vectors ──────────────────────────────────────────────────────────────
def cfg_vectors(s):
    while True:
        section("Attack Selection — toggle vectors")
        print(f"  {MUTED}number = toggle · a = all available · c = clear · s = save & back{RESET}\n")
        idx = 1
        for name, path, desc in VECTORS:
            avail = os.path.exists(os.path.join(ROOT, path))
            on = name in s["vectors"]
            mark = f"{GREEN}[x]{RESET}" if on else f"{MUTED}[ ]{RESET}"
            av = f"{TEAL}ok     {RESET}" if avail else f"{RED}missing{RESET}"
            nm = f"{WHITE}{name:<16}{RESET}" if avail else f"{MUTED}{name:<16}{RESET}"
            print(f"  {TEAL}{idx:>2}{RESET}  {mark}  {nm} {av}  {MUTED}{desc}{RESET}")
            idx += 1
        print(f"\n  {MUTED}DoS vectors (via dos.py){RESET}")
        dav = dos_available()
        for j, t in enumerate(DOS_TYPES):
            name = f"dos:{t}"
            on = name in s["vectors"]
            mark = f"{GREEN}[x]{RESET}" if on else f"{MUTED}[ ]{RESET}"
            av = f"{TEAL}ok     {RESET}" if dav else f"{RED}missing{RESET}"
            print(f"  {TEAL}{idx:>2}{RESET}  {mark}  {WHITE}{name:<16}{RESET} {av}")
            idx += 1
        print()
        c = input(f"  {BOLD}{ORANGE}➜{RESET} toggle: ").strip().lower()
        if c in ("s", ""):
            save_state(s)
            return
        if c == "c":
            s["vectors"] = []
            continue
        if c == "a":
            for v in available_vectors():
                if v not in s["vectors"]:
                    s["vectors"].append(v)
            continue
        try:
            n = int(c)
        except ValueError:
            continue
        all_names = [v for v, _, _ in VECTORS] + [f"dos:{t}" for t in DOS_TYPES]
        if 1 <= n <= len(all_names):
            name = all_names[n - 1]
            if not vector_available(name):
                print(f"\n  {RED}module not built in this install — skipped{RESET}")
                time.sleep(1)
                continue
            if name in s["vectors"]:
                s["vectors"].remove(name)
            else:
                s["vectors"].append(name)

# ── [3] Bots ─────────────────────────────────────────────────────────────────
def cfg_bots(s):
    b = s["bots"]
    section("Bot Configuration")
    b["count"] = ask_int("Bot count", b["count"])
    b["name_mode"] = ask("Name mode (random|realistic|offline-uuid|premium)", b["name_mode"])
    b["join_rate"] = ask_int("Join rate (bots/sec)", b["join_rate"])
    b["reconnect"] = ask_bool("Reconnect on kick", b["reconnect"])
    save_state(s)
    print(f"\n  {GREEN}saved{RESET}")
    pause()

# ── [4] Proxies ──────────────────────────────────────────────────────────────
def cfg_proxies(s):
    p = s["proxies"]
    section("Proxy Configuration")
    p["file"] = ask("Proxy file", p["file"])
    p["mode"] = ask("Assignment (round-robin|random|sticky)", p["mode"])
    p["rotate"] = ask_bool("Rotate on kick", p["rotate"])
    save_state(s)
    print(f"\n  {GREEN}saved{RESET}")
    if ask_bool("Run proxies tool now", False):
        print(f"\n  {MUTED}1) proxies --help   2) raw args{RESET}")
        c = input("  > ").strip()
        if c == "1":
            run_cmd(["proxies", "--help"])
        elif c == "2":
            raw = ask("Args after 'proxies'", "--help")
            run_cmd(["proxies"] + raw.split())
        return
    pause()

# ── [5] DoS ──────────────────────────────────────────────────────────────────
def cfg_dos(s):
    d = s["dos"]
    section("DoS Configuration")
    print(f"  {MUTED}raw-socket floods — only against hosts you own/are authorized to test{RESET}\n")
    d["enabled"] = ask_bool("Enable DoS vector", d["enabled"])
    d["type"] = ask("Type (syn|udp|icmp|http|query|rcon|slowloris|pps|amplif)", d["type"])
    d["rate"] = ask_int("Rate (packets/sec)", d["rate"])
    d["pps"] = ask_int("PPS override (0 = default)", d["pps"])
    d["duration"] = ask_int("DoS duration (s)", d["duration"])
    d["spoof"] = ask_bool("Spoof source IPs", d["spoof"])
    d["port"] = ask_int("DoS port", d["port"])
    save_state(s)
    print(f"\n  {GREEN}saved{RESET}")
    pause()

# ── [6] Orchestrator ─────────────────────────────────────────────────────────
def cfg_orchestrator(s):
    o = s["orchestrator"]
    section("Orchestrator Settings")
    o["ramp_up"] = ask_int("Ramp-up seconds", o["ramp_up"])
    o["stagger"] = ask_int("Stagger start (s)", o["stagger"])
    o["auto_switch"] = ask_bool("Auto-switch on ineffective vector", o["auto_switch"])
    o["failover"] = ask_bool("Failover between vectors", o["failover"])
    o["duration"] = ask_int("Total duration (s)", o["duration"])
    save_state(s)
    print(f"\n  {GREEN}saved{RESET}")
    pause()

# ── [7] Exploits ─────────────────────────────────────────────────────────────
def view_exploits(s):
    ver = ask("Server version", s["target"]["version"] if s["target"]["version"] != "auto" else "1.20.4")
    run_cmd(["plugin-exploits", "--version", ver])

# ── [8] Launch ───────────────────────────────────────────────────────────────
def launch_attack(s):
    t = s["target"]
    section("Launch Attack")
    if not t["host"]:
        print(f"  {RED}no target host configured — set [1] first{RESET}"); pause(); return
    if not s["vectors"]:
        print(f"  {RED}no vectors selected — set [2] first{RESET}"); pause(); return

    vectors = list(s["vectors"])
    if s["dos"]["enabled"]:
        dv = f"dos:{s['dos']['type']}"
        if dv not in vectors:
            vectors.append(dv)

    args = ["attack",
            "--host", t["host"], "--port", str(t["port"]),
            "--vectors", ",".join(vectors),
            "--bots", str(s["bots"]["count"]),
            "--threads", str(t["threads"]),
            "--duration", str(s["orchestrator"]["duration"])]
    if t["version"] != "auto":
        args += ["--version", t["version"]]

    print(f"  {GRAY}command:{RESET} {WHITE}{' '.join(args)}{RESET}\n")
    extra = ask("Extra flags (optional, blank = none)", "")
    if extra:
        args += extra.split()

    if ask("Type YES to launch").upper() != "YES":
        print("  cancelled"); time.sleep(1); return
    run_cmd(args)

# ── [9] Scanner ──────────────────────────────────────────────────────────────
def menu_scan(s):
    sc = s["scan"]
    section("Server Scanner")
    host = ask("Host", sc["host"] or "-")
    sc["host"] = "" if host == "-" else host
    sc["ports"] = ask("Port or range (e.g. 25565 or 25565-25600)", sc["ports"])
    save_state(s)
    args = ["scan", "--host", sc["host"], "--port", sc["ports"]]
    extra = ask("Extra flags (optional)", "")
    if extra:
        args += extra.split()
    run_cmd(args)

# ── [10] View Config ─────────────────────────────────────────────────────────
def view_config(s):
    section("Current Configuration")
    def row(k, v):
        print(side(f"  {GRAY}{k:<14}{RESET} {WHITE}{v}{RESET}"))
    t = s["target"]; b = s["bots"]; p = s["proxies"]; d = s["dos"]; o = s["orchestrator"]; sc = s["scan"]
    print(side(f"  {BOLD}{ORANGE}target{RESET}"))
    row("host", t["host"] or "—"); row("port", t["port"]); row("version", t["version"])
    row("threads", t["threads"]); row("delay", t["delay"])
    print(side(""))
    print(side(f"  {BOLD}{ORANGE}vectors{RESET}"))
    row("selected", ", ".join(s["vectors"]) or "—")
    print(side(""))
    print(side(f"  {BOLD}{ORANGE}bots{RESET}"))
    row("count", b["count"]); row("name_mode", b["name_mode"])
    row("join_rate", b["join_rate"]); row("reconnect", b["reconnect"])
    print(side(""))
    print(side(f"  {BOLD}{ORANGE}proxies{RESET}"))
    row("file", p["file"]); row("mode", p["mode"]); row("rotate", p["rotate"])
    print(side(""))
    print(side(f"  {BOLD}{ORANGE}dos{RESET}"))
    row("enabled", d["enabled"]); row("type", d["type"]); row("rate", d["rate"])
    row("pps", d["pps"]); row("duration", d["duration"]); row("spoof", d["spoof"]); row("port", d["port"])
    print(side(""))
    print(side(f"  {BOLD}{ORANGE}orchestrator{RESET}"))
    row("ramp_up", o["ramp_up"]); row("stagger", o["stagger"])
    row("auto_switch", o["auto_switch"]); row("failover", o["failover"]); row("duration", o["duration"])
    print(side(""))
    print(side(f"  {BOLD}{ORANGE}scan{RESET}"))
    row("host", sc["host"] or "—"); row("ports", sc["ports"])
    print(side(""))
    print(bottom_border())
    pause()

# ── [11] Wipe ────────────────────────────────────────────────────────────────
def wipe(s):
    section("Wipe Configs & Logs")
    targets = ["menu_state.json", "config/config.json", "logs", "cache", "reports"]
    print(f"  {RED}will delete:{RESET} " + ", ".join(targets) + "\n")
    if ask("Type YES to confirm").upper() != "YES":
        print("  cancelled"); time.sleep(1); return
    for rel in targets:
        p = os.path.join(ROOT, rel)
        if os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True); print(f"  {GREEN}deleted dir{RESET}  {rel}")
        elif os.path.isfile(p):
            os.remove(p); print(f"  {GREEN}deleted file{RESET} {rel}")
    print(f"\n  {GREEN}wiped{RESET}")
    time.sleep(1)
    return "reload"

# ── loop ─────────────────────────────────────────────────────────────────────
def main():
    s = load_state()
    while True:
        draw_screen(s)
        try:
            c = input(f"  {BOLD}{ORANGE}➜{RESET} select: ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print(); break
        try:
            if c == "1": cfg_target(s)
            elif c == "2": cfg_vectors(s)
            elif c == "3": cfg_bots(s)
            elif c == "4": cfg_proxies(s)
            elif c == "5": cfg_dos(s)
            elif c == "6": cfg_orchestrator(s)
            elif c == "7": view_exploits(s)
            elif c == "8": launch_attack(s)
            elif c == "9": menu_scan(s)
            elif c == "10": view_config(s)
            elif c == "11":
                if wipe(s) == "reload":
                    s = load_state()
            elif c in ("h", "help"): run_cmd(["--help"])
            elif c in ("0", "q"): break
            else:
                print(f"  {RED}invalid option{RESET}"); time.sleep(0.8)
        except KeyboardInterrupt:
            print(f"\n  {GRAY}cancelled{RESET}"); time.sleep(0.8)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n  {GRAY}bye{RESET}")