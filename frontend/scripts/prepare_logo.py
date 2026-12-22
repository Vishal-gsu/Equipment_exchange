"""Crop the RePair lockup and lift it off the flat background."""

from pathlib import Path

from PIL import Image

SOURCE = Path(r"C:\Users\sauds\.cursor\projects\d-Vishal-work-equip-excahnge\assets\logo_10-86101f92-ed69-4ae5-975a-cb5dddb85f3d.jpg")
PUBLIC = Path(__file__).resolve().parents[1] / "public"


def near(pixel, background, tolerance=22):
    return all(abs(pixel[i] - background[i]) <= tolerance for i in range(3))


def lift(image):
    rgba = image.convert("RGBA")
    pixels = rgba.load()
    background = image.convert("RGB").getpixel((0, 0))
    width, height = rgba.size
    for y in range(height):
        for x in range(width):
            red, green, blue, alpha = pixels[x, y]
            if near((red, green, blue), background):
                pixels[x, y] = (red, green, blue, 0)
            elif near((red, green, blue), background, 36):
                distance = max(abs(red - background[0]), abs(green - background[1]), abs(blue - background[2]))
                pixels[x, y] = (red, green, blue, min(255, int((distance - 22) * 18)))
    return rgba


def content_box(image):
    alpha = image.getchannel("A")
    return alpha.getbbox()


def row_density(image):
    alpha = image.getchannel("A")
    width, height = image.size
    pixels = alpha.load()
    rows = []
    for y in range(height):
        count = sum(1 for x in range(width) if pixels[x, y] > 20)
        rows.append(count)
    return rows


def main():
    source = Image.open(SOURCE).convert("RGB")
    lifted = lift(source)
    box = content_box(lifted)
    lockup = lifted.crop(box)
    rows = row_density(lockup)
    # The mark sits above the wordmark. Split at the first quiet band after the mark.
    mark_end = 0
    seen = False
    quiet = 0
    for index, count in enumerate(rows):
        if count > 8:
            seen = True
            quiet = 0
            mark_end = index
        elif seen:
            quiet += 1
            if quiet > 18:
                break
    mark = lockup.crop((0, 0, lockup.width, mark_end + 8))
    mark_box = content_box(mark)
    mark = mark.crop(mark_box)
    pad = 12
    canvas = Image.new("RGBA", (mark.width + pad * 2, mark.height + pad * 2), (0, 0, 0, 0))
    canvas.paste(mark, (pad, pad), mark)
    PUBLIC.mkdir(exist_ok=True)
    lockup.save(PUBLIC / "repair-logo.png")
    canvas.save(PUBLIC / "repair-mark.png")
    print("lockup", lockup.size)
    print("mark", canvas.size)
    print("mark_end", mark_end, "quiet", quiet)


if __name__ == "__main__":
    main()
