import os
import signal
import subprocess
from pathlib import Path

pids = subprocess.run(["pgrep", "-x", "cava"], capture_output=True, text=True).stdout.split()
for pid in pids:
    try:
        args = Path(f"/proc/{pid}/cmdline").read_bytes().rstrip(b"\0").split(b"\0")
        if len(args) == 1:
            os.kill(int(pid), signal.SIGUSR1)
    except OSError:
        pass
