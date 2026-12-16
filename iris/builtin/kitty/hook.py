import subprocess

subprocess.run(["pkill", "-USR1", "-x", "kitty"])
