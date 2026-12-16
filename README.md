# QZ: Differential Diagnosis

A data-only overhaul for **Quarantine Zone: The Last Check** that replaces rigid daily survivor queues with RNG-driven shifts, unlocks 13 underused Miami symptoms across Chicago and Endless, and makes orange clues and medical tools central to every diagnosis.

[![Game: Quarantine Zone: The Last Check](https://img.shields.io/badge/Game-Quarantine%20Zone%3A%20The%20Last%20Check-3b6e4f?style=flat-square)](#)
[![Unreal Engine 5.7](https://img.shields.io/badge/Unreal%20Engine-5.7-0b5394?style=flat-square)](#)
[![Version 1.0](https://img.shields.io/badge/version-1.0-4b5563?style=flat-square)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![NexusMods](https://img.shields.io/badge/NexusMods-QZ%3A%20Differential%20Diagnosis-da7e2b?style=flat-square)](https://www.nexusmods.com/games/quarantinezonethelastcheck/mods/39)

## Key Features

- **True Unpredictability:** Eliminates rigid daily wave patterns and zero-role days. About 99% of day-to-day infection-rate variation now comes from queue RNG across Chicago (98.6%), Miami (98.8%) and Endless (99.2%) — any shift can be quiet or rough, while the baseline stays fair.
- **13 Cross-Campaign Symptoms Unlocked:** Brings Miami's underused symptoms — `Tremor`, `Knock Knees`, `Bent Posture`, `Cramp Fingers`, `Bleeding Wound`, `Deep Scars`, `Varicose Veins`, `Compulsive Scratching`, `Involuntary Groaning`, `Parasite Worms`, `Parasite Leeches`, `Infected Crawlers` and `Rotten Organs` — into Chicago and Endless on a natural progression schedule. Miami keeps its own unlock rhythm with softened spotlights and rebalanced queues; Endless gets all thirteen from the intro day.
- **Fair Red Herrings & Deeper Triage:** Non-infected `Ill` survivors can now roll ambiguous orange (`Mixed`) clues, so orange-only no longer guarantees quarantine. True `Virus` clues appear far less often on naked-eye skin checks and much more often inside medical tools (temperature, pulse, reflexes, breath, eye swabs, organs, UV).
- **Tutorial & Save Safe:** Preserves Day 1 tutorial pacing, the authored 7-symptom chart, scoring, economy and mid-campaign saves. A data-only patch (66 existing assets, no new art, audio or code) that is safe to add or remove at any point in a campaign.

### At a Glance

| Metric | Base game | Differential Diagnosis |
|---|---|---|
| Day-to-day infection-rate variance from queue RNG | 59.6% Chicago / 86.3% Miami / flat rate Endless | **98.6% / 98.8% / 99.2%** |
| Days with a missing core role | 9 of 26 Chicago days, 4 of 14 Miami days | **0** |
| Visible Appearance red sign on Virus cases | 78.8% Chicago / 53.1% Miami / 79.5% Endless | **32.9% / 40.6% / 19.9%** |
| Virus cases carrying at least one Virus sign | 96.2% Chicago / 64.3% Miami / 100% Endless | **100% in all three campaigns** |
| Ill survivors showing an orange (Mixed) clue | 0% | **37.2% Chicago / 34.2% Miami / 30.6% Endless** |
| Chicago symptom pool size | 7 symptoms on Day 1, slow base unlocks | **7 → 13 → 18 → 26 → 33 → 41 → 50 → 57 (Days 1–19)** |

All figures come from the simulator running against the compiled container; the raw tables and methodology are in [docs/TECHNICAL.md](docs/TECHNICAL.md).

## Symptom Unlock Schedule

Day 1 stays the authored 7-symptom tutorial chart. These are the new unlocks in the Chicago campaign; Endless receives all thirteen on its intro day, and Miami keeps its own Days 1–12 unlock rhythm.

| Day | Symptoms | Category | Check |
|---|---|---|---|
| **Day 2** | Knock Knees, Tremor | Disease | Appearance |
| **Day 4** | Cramp Fingers, Bent Posture | Mixed, Virus | Appearance |
| **Day 6** | Varicose Veins, Bleeding Wound, Deep Scars | Disease, Mixed | Appearance |
| **Day 9** | Compulsive Scratching, Involuntary Groaning | Mixed, Virus | Appearance |
| **Day 16** | Parasite Worms, Parasite Leeches, Infected Crawlers | Disease, Mixed, Virus | X-Ray (worms) |
| **Day 19** | Rotten Organs | Virus | X-Ray |

## Installation

1. Close **Quarantine Zone: The Last Check**.
2. Extract the `DifferentialDiagnosis` folder from the release archive into your game's Paks folder:

   ```text
   Quarantine Zone The Last Check\QZSim\Content\Paks\DifferentialDiagnosis\
       DifferentialDiagnosis_P.pak
       DifferentialDiagnosis_P.utoc
       DifferentialDiagnosis_P.ucas
   ```

3. Launch the game. No mod manager or loader is required; both new and existing campaigns work.

## Uninstall

Close the game and delete the `QZSim\Content\Paks\DifferentialDiagnosis\` folder. No base game files are modified.

## Compatibility

Compatible with any other mod that does not override the same 66 data assets: `DA_Company*`, `DAY_*`, `DA_Generator`, or the 13 `DA_Symptom_*` assets. No dependencies and no load-order requirements.

## Save Compatibility

- **Mid-campaign install or removal:** every new day re-resolves its day asset and re-applies all earlier day modifiers, so the generator pool and symptom chart rebuild themselves for the next day. No `SaveGame` fields are touched.
- **Current-day survivors** keep the symptoms and role they spawned with; new queues use the new pools, weights and schedules.
- **Uninstalling mid-save** returns future days to the base game's pools and weights with no save cleanup needed.

## Building & Verification

The mod is rebuilt from source with a **Python + UAssetAPI + retoc** pipeline:

- `build/build_mod.py` applies the design tables in `build/variants.py` to the 66 base assets; `build/build_stage2.py` rebuilds their legacy `.uasset`/`.uexp` pairs through UAssetAPI.
- `build/build_all.py` converts them into the IoStore container with `retoc`, verifies it, decodes base and patched exports with CUE4Parse, then runs the whitelist diff and semantic parity checks.
- `sim/` re-runs the Monte-Carlo QA, tutorial-day regression check and campaign balance reports against the compiled container.
- `build/package_release.py` produces the ready-to-upload `QZ-Differential-Diagnosis-v1.0.zip` archive.

Full asset tables, complete day-by-day campaign tables, simulator metrics, environment variables and step-by-step build instructions live in **[docs/TECHNICAL.md](docs/TECHNICAL.md)**. Helper tool setup is documented in [tools/README.md](tools/README.md).

## Verification

The release build passes every automated gate:

| Gate | Result |
|---|---|
| `retoc verify` on the IoStore container | verified |
| CUE4Parse decode, base and patched exports | 66 / 66, 0 failures |
| Structural diff whitelist (export integrity) | 0 unexpected diffs |
| Semantic parity against `build/variants.py` | 0 errors |
| Monte-Carlo QA (Chicago / Miami / Endless) | 604,998 / 193,451 / 94,175 NPCs; 0 new issues |
| Tutorial-day check (4,000 Day 1 queues) | 0 new-symptom spawns; fixed profiles intact |

## Repository Layout

```text
build/     design spec (variants.py) + asset-edit, rebuild, verify and packaging scripts
model/     parsed base-game model, symptom animation flags and revised role tables
sim/       symptom/queue simulator, QA, tutorial-day check, sample-day and campaign reports
verify/    CUE4Parse decode, structural diff whitelist and semantic parity checks
tools/     UAssetTool / CueTool sources, UAssetAPI patch and input extraction helper
docs/      TECHNICAL.md — full technical reference and deep-dive tables
```

## Documentation

| Document | Contents |
|---|---|
| [docs/TECHNICAL.md](docs/TECHNICAL.md) | Deep dive: 66-asset breakdown, daily campaign tables, pipeline, verification gates, QA results |
| [tools/README.md](tools/README.md) | Building `UAssetTool` (UAssetAPI) and `CueTool` (CUE4Parse) |
| [LICENSE](LICENSE) | MIT License |

## Credits

- [retoc](https://github.com/trumank/retoc) — IoStore / Zen conversion and verification
- [UAssetAPI](https://github.com/atenfyr/UAssetAPI) — asset JSON round-trip (with the name-count patch in `tools/patches/`)
- [CUE4Parse](https://github.com/FabianFG/CUE4Parse) — independent decode and verification
- jmap tooling — game typing mappings used by UAssetAPI and CUE4Parse

## License

MIT License. See [LICENSE](LICENSE).

*Unofficial fan-made mod for Quarantine Zone: The Last Check. Not affiliated with the game's developer or publisher.*

---

This mod is completely free and open-source. If you enjoy it and feel like buying me a coffee, you can optionally tip on [Ko-fi](https://ko-fi.com/neck0l) — zero pressure.
