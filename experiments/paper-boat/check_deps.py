# Cell 1: dependency check. Installs only what is missing.
# Manual install commands (Colab cell):
#   !pip install -q pillow
#   !apt-get -y -qq install ffmpeg
import importlib.util
import shutil
import subprocess
import sys

if importlib.util.find_spec("PIL") is None:
    print("Pillow missing -> installing")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pillow"], check=True)
else:
    import PIL
    print("Pillow OK", PIL.__version__)

if shutil.which("ffmpeg") is None:
    print("FFmpeg missing -> installing")
    subprocess.run("apt-get -y -qq update && apt-get -y -qq install ffmpeg",
                   shell=True, check=True)
else:
    print("FFmpeg OK:", subprocess.run(["ffmpeg", "-version"], capture_output=True,
                                       text=True).stdout.splitlines()[0])
