# src/ascii_art.py
def image_to_ascii(np_img):
    # Characters from dark -> light (feel free to tweak)
    ascii_chars = "@%#*+=-:. "
    scale = len(ascii_chars) - 1
    lines = []
    for row in np_img:
        # row contains 0..255 ints
        line = "".join(ascii_chars[int((pixel / 255) * scale)] for pixel in row)
        lines.append(line.rstrip())   # strip trailing spaces for neatness
    return "\n".join(lines)
