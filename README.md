# Pokémon Game Boy Extractor Tool

Extract structured Pokémon Red and Blue game data, graphics, audio, and map assets directly from the [`pret/pokered`](https://github.com/pret/pokered) disassembly into portable, project-neutral artifacts:

- **Relational SQLite database (`pokemon.db`)** with foreign keys, release metadata, and full source provenance covering 151 species, all 165 moves, 72 evolutions, wild encounters, trainers, items, warps, hidden objects, and dialogue.
- **Script & event manifests (`script_event_*.json`)** with neutral script IR, candidates, diagnostics, trades, conditional dialogue, object visibility, tile overrides, and boulder targets.
- **Graphics & terrain catalogs** with deterministic PNG decodes, deduplicated 16×16 map tiles, and an automatically derived overworld cliff/shoreline autotile role catalog (`build/terrain-roles.json`).
- **Source-faithful audio rendering** producing deterministic 48 kHz stereo FLAC masters and compact 24 kHz mono Ogg Vorbis files across all 561 music tracks, sound effects, move sounds, and indexed cries, with multi-core parallelism and incremental caching.
- **Offline Phaser map viewer** for inspecting extracted maps, tiles, objects, NPCs, and warps locally.

![Pokémon overworld viewer demo](https://github.com/user-attachments/assets/e4602729-29bb-4ee4-94f6-446c90dd2a89)

## Quick start

```bash
git clone --recurse-submodules https://github.com/brynnb/pokemon-gameboy-extractor-tool.git
cd pokemon-gameboy-extractor-tool
npm run setup
npm run generate
```

**Requirements:** Python 3.10+, Pillow, RGBDS (`rgbgfx`), Node.js 20.19+, and npm 10+. Install RGBDS via Homebrew (`brew install rgbds`) or your system package manager.

### Docker / DevContainer

Open the repository in a DevContainer or build the included `Dockerfile` for a ready-to-run environment with Python, Node.js, RGBDS, `gbsplay`, FFmpeg, and SQLite preinstalled:

```bash
docker build -t pokemon-extractor .
docker run --rm -it -v "$PWD:/workspace" pokemon-extractor npm run generate
```

## Outputs

Every pipeline run stages artifacts privately and publishes them atomically once all integrity, foreign-key, hash, and coverage checks pass:

| Output | Contents |
| --- | --- |
| `pokemon.db` | Relational Red/Blue data, release/run metadata, provenance, and graphics/audio catalogs. |
| `script_event_*.json` | Neutral script IR, candidates, diagnostics, trades, conditional dialogue, visibility, tile, and boulder data. |
| `audio_manifest.json` | Versioned music, SFX, map-music, move-sound, and all 190 internal cry-slot metadata. |
| `build/terrain-roles.json` | Overworld bounding box, discovered cliff/shoreline autotile roles, and exposed map borders. |
| `build/graphics/` | Portable graphics catalog and deterministic PNG decodes. |
| `export_scripts/tile_images/` | Deduplicated 16×16 map tile PNGs. |
| `pokemon-phaser/public/viewer-{data,assets}/` | Static bundle for the offline map viewer. |

## Audio rendering

Install RGBDS, `gbsplay`, and FFmpeg to render all 561 audio assets from the original Red/Blue sound engine. Rendering runs in parallel across CPU cores (`--jobs`) and automatically reuses unchanged cached assets based on input hashes (`--force` rebuilds all):

```bash
# Full data + audio release
npm run generate:complete

# Render all audio from an existing manifest
npm run render:audio -- --build-gbs --kind all --out-dir build/audio

# Render a targeted subset
npm run render:audio -- --build-gbs --kind music --jobs 8 --out-dir build/audio
npm run render:audio -- --build-gbs --constant MUSIC_PALLET_TOWN --out-dir build/audio
npm run render:audio -- --build-gbs --move-id 1 --out-dir build/audio
```

Customize the browser distribution profile with `--distribution-sample-rate`, `--distribution-channels`, and `--vorbis-quality`.

## Offline viewer & validation

```bash
# Launch or build the offline map inspector
npm run viewer
npm run viewer:build

# Run unit tests, viewer checks, and integrity verification
npm test
npm run ci
sqlite3 pokemon.db 'PRAGMA foreign_key_check;'
```

## Installable CLI & adapters

Install the extractor as a Python package to run commands directly from any workspace containing `pokemon-game-data` (override the root with `POKEMON_EXTRACTOR_WORKSPACE`):

```bash
python3 -m pip install .
pokemon-gameboy-extract
pokemon-gameboy-catalogue-graphics
pokemon-gameboy-render-audio --build-gbs --kind all
pokemon-gameboy-adapt-capturequest pokemon.db --release red --output capturequest-red.json
```

Generic runtime hooks live in `export_scripts/runtime_profiles.py`, and opt-in consumer adapters live in `export_scripts/adapters/`.

## Documentation & licensing

- [DOCUMENTATION.md](DOCUMENTATION.md) — full architecture, schema, provenance, and validation reference.
- [MIGRATING.md](MIGRATING.md) — upgrade guide for schema-v2 consumers.
- [DATA_AND_ASSET_NOTICE.md](DATA_AND_ASSET_NOTICE.md) — licensing details for third-party Pokémon source material.

Original extractor code in this repository is licensed under the [MIT License](LICENSE).
