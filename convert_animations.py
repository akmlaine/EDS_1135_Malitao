
import os
import imageio.v2 as imageio

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ANIMATION_DIR = os.path.join(BASE_DIR, "outputs", "animations")

files = [
    "temperature_progression.gif",
    "cooling_rate_progression.gif"
]

for filename in files:
    gif_path = os.path.join(ANIMATION_DIR, filename)
    mp4_name = filename.replace(".gif", ".mp4")
    mp4_path = os.path.join(ANIMATION_DIR, mp4_name)

    frames = imageio.mimread(gif_path)

    imageio.mimsave(
        mp4_path,
        frames,
        fps=10,
        codec="libx264",
        quality=8,
        macro_block_size=16
    )

    print(f"Converted successfully: {mp4_path}")
