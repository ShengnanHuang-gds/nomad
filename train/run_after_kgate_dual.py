"""Wait for kgate job to free GPU, then start dual_ambig E-FT."""
import os, subprocess, sys, time
import cv2  # noqa: F401

try:
    import psutil
except ImportError:
    psutil = None

_NOMAD_PY = r"C:\\Users\\61078\\anaconda3\\envs\\nomad_train\\python.exe"
PY = _NOMAD_PY if os.path.isfile(_NOMAD_PY) else sys.executable
CWD = os.path.dirname(os.path.abspath(__file__))
MARKERS = ("run_e_ft_blend_path_kgate.py", "nomad_e_ft_blend_path18_kgate")


def kgate_running():
    if psutil is None:
        # fallback: tasklist / WMIC via powershell is heavy; try pgrep-like via psutil missing
        import subprocess as sp
        out = sp.check_output(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Select-Object -ExpandProperty CommandLine"],
            text=True, errors="ignore",
        )
        return any(m in out for m in MARKERS)
    for p in psutil.process_iter(["name", "cmdline"]):
        try:
            cmd = " ".join(p.info.get("cmdline") or [])
        except Exception:
            continue
        if any(m in cmd for m in MARKERS):
            return True
    return False


def main():
    print("waiting for kgate to finish...", flush=True)
    while kgate_running():
        time.sleep(30)
        print("still waiting...", flush=True)
    print("kgate clear; starting dual_ambig", flush=True)
    env = os.environ.copy()
    root = os.path.join(os.path.dirname(CWD), "diffusion_policy")
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = root if not prev else root + os.pathsep + prev
    subprocess.run([PY, "-u", "run_e_ft_blend_path_dual.py"], cwd=CWD, check=True, env=env)


if __name__ == "__main__":
    main()
