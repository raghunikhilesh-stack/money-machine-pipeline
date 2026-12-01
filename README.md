# The Money Machine: video pipeline

Local $0 video pipeline for the faceless YouTube channel.

Layout
- render8.py, bgbuild8.py, audio8.py, gen_tts8.py: latest pipeline (copy to renderN.py etc. for each new video)
- assets/: user-supplied photos (Buffett, credit cards) and compressed stock clips; channel/avatar.png
- bg_*.jpg, p*.jpg: backdrops used by the renderer

Setup in a fresh environment (see setup.sh): installs kokoro-onnx, downloads the TTS model, symlinks assets so that
paths /mnt/user-data/uploads/<id>-* and /home/claude/channel/avatar.png resolve.
