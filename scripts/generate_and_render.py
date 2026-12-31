#!/usr/bin/env python3
"""Generate a unique brief and matching real poster as one durable batch."""
import hashlib
import json
import os
import pathlib
import subprocess
import tempfile
from datetime import datetime, timezone

import sys
sys.dont_write_bytecode = True
import generate

ROOT = generate.ROOT
HISTORY = generate.HISTORY_PATH

def main():
    original = HISTORY.read_bytes()
    history = json.loads(original)
    prior = history.get("generated", [])
    key = os.environ.get("GENERATION_KEY", "")
    if key and any(str(item.get("generation_key", "")) == key for item in prior):
        print("This run already generated a poster; nothing to do.")
        return
    # All generated files are committed together only after successful validation.
    brief = None
    image = None
    try:
        generate.main()
        updated = json.loads(HISTORY.read_text(encoding="utf-8"))
        generated = updated["generated"]
        if len(generated) == len(prior):
            print("No unused quote; no image created.")
            return
        if len(generated) != len(prior) + 1:
            raise RuntimeError("Unexpected generation count")
        record = generated[-1]
        brief = ROOT / record["output"]
        image_dir = generate.OUTPUT_DIR / "images"
        image_dir.mkdir(parents=True, exist_ok=True)
        image_path = image_dir / (brief.stem + "-" + generate.slug(record["quote_id"]) + ".png")
        if image_path.exists():
            raise RuntimeError("Poster path already exists")
        with tempfile.TemporaryDirectory(prefix="poster-render-") as td:
            td = pathlib.Path(td)
            config = td / "input.json"
            config.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            rendered = td / "poster.png"
            subprocess.run(["node", str(ROOT / "scripts/render-poster.cjs"), str(config), str(rendered)], check=True, timeout=120)
            # Exclusive write; never overwrite prior artwork.
            with image_path.open("xb") as out:
                image = image_path
                out.write(rendered.read_bytes())
        record["image_path"] = image.relative_to(ROOT).as_posix()
        record["image_sha256"] = hashlib.sha256(image.read_bytes()).hexdigest()
        record["rendered_at_utc"] = datetime.now(timezone.utc).isoformat()
        record["generation_key"] = key
        HISTORY.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Created " + record["image_path"])
    except BaseException:
        HISTORY.write_bytes(original)
        if brief is not None and brief.is_file():
            brief.unlink()
        if image is not None and image.is_file():
            image.unlink()
        raise

if __name__ == "__main__":
    main()
