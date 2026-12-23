import argparse
import io
import json
import os
import re
import time
import urllib.request
import zipfile
from PIL import Image

POKEAPI_POKEMON_BASE = "https://pokeapi.co/api/v2/pokemon"

# Baseline Mega Evolutions: (national_dex, pokeapi_slug, showdown_slug)
# Covers all 48 XY/ORAS Mega Evolutions + Legends: Z-A & Mega Dimension Mega Evolutions.
KNOWN_MEGA_EVOLUTIONS = [
    # --- Classic Mega Evolutions (XY / ORAS - 48 forms) ---
    (3, "venusaur-mega", "venusaur-mega"),
    (6, "charizard-mega-x", "charizard-megax"),
    (6, "charizard-mega-y", "charizard-megay"),
    (9, "blastoise-mega", "blastoise-mega"),
    (15, "beedrill-mega", "beedrill-mega"),
    (18, "pidgeot-mega", "pidgeot-mega"),
    (65, "alakazam-mega", "alakazam-mega"),
    (80, "slowbro-mega", "slowbro-mega"),
    (94, "gengar-mega", "gengar-mega"),
    (115, "kangaskhan-mega", "kangaskhan-mega"),
    (127, "pinsir-mega", "pinsir-mega"),
    (130, "gyarados-mega", "gyarados-mega"),
    (142, "aerodactyl-mega", "aerodactyl-mega"),
    (150, "mewtwo-mega-x", "mewtwo-megax"),
    (150, "mewtwo-mega-y", "mewtwo-megay"),
    (181, "ampharos-mega", "ampharos-mega"),
    (208, "steelix-mega", "steelix-mega"),
    (212, "scizor-mega", "scizor-mega"),
    (214, "heracross-mega", "heracross-mega"),
    (229, "houndoom-mega", "houndoom-mega"),
    (248, "tyranitar-mega", "tyranitar-mega"),
    (254, "sceptile-mega", "sceptile-mega"),
    (257, "blaziken-mega", "blaziken-mega"),
    (260, "swampert-mega", "swampert-mega"),
    (282, "gardevoir-mega", "gardevoir-mega"),
    (302, "sableye-mega", "sableye-mega"),
    (303, "mawile-mega", "mawile-mega"),
    (306, "aggron-mega", "aggron-mega"),
    (308, "medicham-mega", "medicham-mega"),
    (310, "manectric-mega", "manectric-mega"),
    (319, "sharpedo-mega", "sharpedo-mega"),
    (323, "camerupt-mega", "camerupt-mega"),
    (334, "altaria-mega", "altaria-mega"),
    (354, "banette-mega", "banette-mega"),
    (359, "absol-mega", "absol-mega"),
    (362, "glalie-mega", "glalie-mega"),
    (373, "salamence-mega", "salamence-mega"),
    (376, "metagross-mega", "metagross-mega"),
    (380, "latias-mega", "latias-mega"),
    (381, "latios-mega", "latios-mega"),
    (384, "rayquaza-mega", "rayquaza-mega"),
    (428, "lopunny-mega", "lopunny-mega"),
    (445, "garchomp-mega", "garchomp-mega"),
    (448, "lucario-mega", "lucario-mega"),
    (460, "abomasnow-mega", "abomasnow-mega"),
    (475, "gallade-mega", "gallade-mega"),
    (531, "audino-mega", "audino-mega"),
    (719, "diancie-mega", "diancie-mega"),

    # --- Pokémon Legends: Z-A & Mega Dimension Mega Evolutions ---
    (26, "raichu-mega-x", "raichu-megax"),
    (26, "raichu-mega-y", "raichu-megay"),
    (36, "clefable-mega", "clefable-mega"),
    (71, "victreebel-mega", "victreebel-mega"),
    (121, "starmie-mega", "starmie-mega"),
    (149, "dragonite-mega", "dragonite-mega"),
    (154, "meganium-mega", "meganium-mega"),
    (160, "feraligatr-mega", "feraligatr-mega"),
    (227, "skarmory-mega", "skarmory-mega"),
    (358, "chimecho-mega", "chimecho-mega"),
    (359, "absol-mega-z", "absol-megaz"),
    (398, "staraptor-mega", "staraptor-mega"),
    (445, "garchomp-mega-z", "garchomp-megaz"),
    (448, "lucario-mega-z", "lucario-megaz"),
    (478, "froslass-mega", "froslass-mega"),
    (485, "heatran-mega", "heatran-mega"),
    (491, "darkrai-mega", "darkrai-mega"),
    (500, "emboar-mega", "emboar-mega"),
    (530, "excadrill-mega", "excadrill-mega"),
    (545, "scolipede-mega", "scolipede-mega"),
    (560, "scrafty-mega", "scrafty-mega"),
    (604, "eelektross-mega", "eelektross-mega"),
    (609, "chandelure-mega", "chandelure-mega"),
    (623, "golurk-mega", "golurk-mega"),
    (652, "chesnaught-mega", "chesnaught-mega"),
    (655, "delphox-mega", "delphox-mega"),
    (658, "greninja-mega", "greninja-mega"),
    (668, "pyroar-mega", "pyroar-mega"),
    (670, "floette-mega", "floette-mega"),
    (678, "meowstic-mega", "meowstic-mega"),
    (687, "malamar-mega", "malamar-mega"),
    (689, "barbaracle-mega", "barbaracle-mega"),
    (691, "dragalge-mega", "dragalge-mega"),
    (701, "hawlucha-mega", "hawlucha-mega"),
    (718, "zygarde-mega", "zygarde-mega"),
    (740, "crabominable-mega", "crabominable-mega"),
    (768, "golisopod-mega", "golisopod-mega"),
    (780, "drampa-mega", "drampa-mega"),
    (801, "magearna-mega", "magearna-mega"),
    (807, "zeraora-mega", "zeraora-mega"),
    (870, "falinks-mega", "falinks-mega"),
    (952, "scovillain-mega", "scovillain-mega"),
    (970, "glimmora-mega", "glimmora-mega"),
    (978, "tatsugiri-mega", "tatsugiri-mega"),
    (998, "baxcalibur-mega", "baxcalibur-mega"),
]


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status == 200:
                return resp.read()
    except Exception:
        return None
    return None


def slug_to_showdown(pokeapi_slug):
    # Convert e.g. 'charizard-mega-x' -> 'charizard-megax', 'abomasnow-mega' -> 'abomasnow-mega'
    return re.sub(r"-mega-([xyz])$", r"-mega\1", pokeapi_slug)


def discover_all_megas():
    """Merge hardcoded Mega Evolutions with any '-mega' entries discovered in PokéAPI."""
    by_slug = {
        slug: (dex, slug, sd_slug)
        for dex, slug, sd_slug in KNOWN_MEGA_EVOLUTIONS
    }
    try:
        index_data = fetch_json(f"{POKEAPI_POKEMON_BASE}?limit=2000")
        for entry in index_data.get("results", []):
            name = entry.get("name", "")
            if "-mega" in name and name not in by_slug:
                # Resolve national dex number via species URL
                detail = fetch_json(entry["url"])
                species_url = detail.get("species", {}).get("url", "")
                m = re.search(r"/pokemon-species/(\d+)/?", species_url)
                dex_num = int(m.group(1)) if m else 0
                by_slug[name] = (dex_num, name, slug_to_showdown(name))
    except Exception as e:
        print(f"[!] Live PokéAPI discovery warning (using built-in list): {e}")

    return sorted(by_slug.values(), key=lambda x: (x[0], x[1]))


def collect_image_urls(sprite_obj, prefix=""):
    """Recursively extract all image URLs from a PokéAPI sprites dictionary."""
    urls = []
    if isinstance(sprite_obj, dict):
        for key, val in sprite_obj.items():
            next_prefix = f"{prefix}_{key}" if prefix else str(key)
            urls.extend(collect_image_urls(val, next_prefix))
    elif isinstance(sprite_obj, str) and sprite_obj.startswith("http"):
        if sprite_obj.lower().endswith((".png", ".gif", ".webp", ".jpg", ".jpeg")):
            urls.append((prefix, sprite_obj))
    return urls


def get_showdown_urls(showdown_slug):
    """Comprehensive sprite views from Pokémon Showdown's sprite directories."""
    sd = "https://play.pokemonshowdown.com/sprites"
    return [
        ("sd_home", f"{sd}/home/{showdown_slug}.png"),
        ("sd_home_shiny", f"{sd}/home-shiny/{showdown_slug}.png"),
        ("sd_gen5_front", f"{sd}/gen5/{showdown_slug}.png"),
        ("sd_gen5_shiny", f"{sd}/gen5-shiny/{showdown_slug}.png"),
        ("sd_gen5_back", f"{sd}/gen5-back/{showdown_slug}.png"),
        ("sd_gen5_back_shiny", f"{sd}/gen5-back-shiny/{showdown_slug}.png"),
        ("sd_dex", f"{sd}/dex/{showdown_slug}.png"),
        ("sd_dex_shiny", f"{sd}/dex-shiny/{showdown_slug}.png"),
        ("sd_ani_front", f"{sd}/ani/{showdown_slug}.gif"),
        ("sd_ani_shiny", f"{sd}/ani-shiny/{showdown_slug}.gif"),
        ("sd_ani_back", f"{sd}/ani-back/{showdown_slug}.gif"),
        ("sd_ani_back_shiny", f"{sd}/ani-back-shiny/{showdown_slug}.gif"),
    ]


def rescale_to_128(im, resample_alg, keep_aspect=False):
    rgba = im.convert("RGBA")
    target = 128

    if not keep_aspect:
        return rgba.resize((target, target), resample=resample_alg)

    width, height = rgba.size
    if width == 0 or height == 0:
        return rgba.resize((target, target), resample=resample_alg)

    scale = min(target / width, target / height)
    new_w = max(1, round(width * scale))
    new_h = max(1, round(height * scale))
    scaled = rgba.resize((new_w, new_h), resample=resample_alg)

    canvas = Image.new("RGBA", (target, target), (0, 0, 0, 0))
    offset_x = (target - new_w) // 2
    offset_y = (target - new_h) // 2
    canvas.paste(scaled, (offset_x, offset_y), scaled)
    return canvas


def process_mega(dex_num, pokeapi_slug, showdown_slug, out_root, resample_alg, keep_aspect):
    candidates = []
    try:
        data = fetch_json(f"{POKEAPI_POKEMON_BASE}/{pokeapi_slug}")
        candidates.extend(collect_image_urls(data.get("sprites", {})))
    except Exception:
        pass

    candidates.extend(get_showdown_urls(showdown_slug))

    folder_name = f"{dex_num:04d}_{pokeapi_slug}"
    entry_dir = os.path.join(out_root, folder_name)
    os.makedirs(entry_dir, exist_ok=True)

    saved_count = 0
    seen_urls = set()

    for label, url in candidates:
        if url in seen_urls:
            continue
        seen_urls.add(url)

        raw = fetch_bytes(url)
        if not raw:
            continue

        try:
            with Image.open(io.BytesIO(raw)) as im:
                if getattr(im, "is_animated", False):
                    im.seek(0)
                out_img = rescale_to_128(im, resample_alg=resample_alg, keep_aspect=keep_aspect)
                safe_label = "".join(c if c.isalnum() or c in "-_" else "_" for c in label) or "sprite"
                filename = f"{saved_count + 1:02d}_{safe_label}_128x128.png"
                out_img.save(os.path.join(entry_dir, filename), format="PNG")
                saved_count += 1
        except Exception:
            continue

        time.sleep(0.03)

    return folder_name, saved_count


def main():
    parser = argparse.ArgumentParser(description="Download and rescale all Mega Evolution sprites to 128x128 PNGs.")
    parser.add_argument(
        "--keep-aspect",
        action="store_true",
        help="Preserve aspect ratio centered on a 128x128 transparent canvas instead of stretching.",
    )
    parser.add_argument(
        "--resample",
        choices=["lanczos", "nearest", "bicubic"],
        default="lanczos",
        help="Resampling filter (default: lanczos).",
    )
    args = parser.parse_args()

    resample_map = {
        "lanczos": Image.Resampling.LANCZOS,
        "nearest": Image.Resampling.NEAREST,
        "bicubic": Image.Resampling.BICUBIC,
    }
    resample_alg = resample_map[args.resample]

    out_root = "pokemon_mega_evolutions_128x128"
    zip_path = "pokemon_mega_evolutions_128x128.zip"
    os.makedirs(out_root, exist_ok=True)

    megas = discover_all_megas()
    print(f"Found {len(megas)} Mega Evolution forms to process.\n")

    total_saved = 0
    for dex_num, pokeapi_slug, showdown_slug in megas:
        folder_name, count = process_mega(
            dex_num,
            pokeapi_slug,
            showdown_slug,
            out_root,
            resample_alg=resample_alg,
            keep_aspect=args.keep_aspect,
        )
        total_saved += count
        print(f"{folder_name}: {count} x 128x128 PNG(s) saved")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(out_root):
            for fname in sorted(files):
                if fname.lower().endswith(".png"):
                    full_path = os.path.join(root, fname)
                    arcname = os.path.relpath(full_path, out_root)
                    zf.write(full_path, arcname=arcname)

    print(f"\nFinished. Total 128x128 PNGs saved: {total_saved}")
    print(f"Archive created at: {os.path.abspath(zip_path)}")


if __name__ == "__main__":
    main()