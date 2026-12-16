# QZ: Differential Diagnosis — Technical Documentation

Full technical reference for **QZ: Differential Diagnosis** v1.0: design data, complete day-by-day campaign tables, the 66-asset breakdown, build pipeline, environment variables and verification gates.

- Player overview, installation and quick start: [README](../README.md)
- Source repository: https://github.com/neck0l/QZ-Differential-Diagnosis

---

## Overview

A data-only overhaul for **Quarantine Zone: The Last Check** (v1.0).

The base game walks a fixed script every day: each day asset hard-codes one role mix and one queue size, some days have no Normal or no Virus survivor at all, some days are guaranteed all-infected, and a flashlight glance at red eyes often settles the case before you touch a tool. Orange (Mixed) clues are even easier: in the base game only QuarantineNormal and QuarantineZombie survivors can roll them, so orange-only means "quarantine, guaranteed".

Differential Diagnosis reworks the generators so each day is a real roll of the dice while the rules stay honest:

- Daily queues vary through RNG instead of a fixed day-by-day script.
- 13 existing Miami symptom assets are unlocked for Chicago (from Day 2 to Day 19) and for Endless.
- `Ill` survivors can now roll occasional `Mixed` (orange) symptoms, so orange is a clue to weigh, not a verdict.
- `Virus` clues are weighted towards tool-gated checks (temperature, pulse, reflexes, breath, eyes, organs, UV) instead of visible red eyes.

No new art, audio, animations, Blueprints or gameplay code. The mod replaces values in 66 existing data assets inside a single IoStore patch container.

---

## What changes in play

### 1. Daily queues roll instead of repeating

**Base game.** In Chicago, the day asset sets the exact role weights for that day. The infected share swings from 40% on Day 1 up to 100% on Day 8 and down to 20% on Day 18, nine of 26 days have a missing core role, and Day 8's random role table is 100% infected (so the role-only model expects at least one all-infected queue per campaign). Miami and Endless roll the exact same queue size (8) every single day.

**Mod.** Every playable day of all three campaigns gets its own role mix, count range and spotlight, and the result is dominated by queue RNG rather than by a fixed day table:

| Metric | Chicago | Miami | Endless |
|---|---|---|---|
| Share of day-to-day infection-rate variance coming from queue RNG (base → mod) | 59.6% → **98.6%** | 86.3% → **98.8%** | 100% (flat rate) → **99.2%** |
| Static daily infected share set by the day asset (base → mod) | 20–100% → **40.1–48.8%** | 37.5–62.5% → **41.1–46.8%** | 37.5% (every day) → **43.5–48.1%** |
| Days with a missing core role (base → mod) | 9 of 26 → **0** | 4 of 14 → **0** | 0 → **0** |
| Campaigns with at least one all-infected queue (role-only model) | 100% → **8.6%** | 6.7% → **2.1%** | 0.3% → **2.1%** |
| Queue size per day (Chicago) | mostly fixed values 5–16 → **ranges 5–6 up to 14–17** | fixed 8 → **8–10 / 8–11** | fixed 8 → **8–9 / 8–10** |

The day-asset (static) infected share is deliberately held in the 40–49% band so individual queues can swing from quiet (under 35% infected) to heavy (over 55%) purely on RNG, without the day number telling you what kind of shift to expect before you walk in.

### 2. The 13 Miami symptoms now appear in Chicago and Endless

Thirteen symptom assets that shipped gated to the Miami level (`Levels = [Level.Miami]`) are unlocked and scheduled into the Chicago campaign between Day 2 and Day 19. All of their presentation logic (animations, texture maps, worm and organ rules, cues) is original game content and is left untouched; only the level gate is cleared and the symptoms are added to the generator pool and the symptoms chart on their unlock day.

Miami already had all thirteen in its campaign pool, so Miami needs no pool additions; it keeps its own unlock rhythm (Days 1–12) and gets rebalanced weights, spotlights, role mixes and queue sizes instead. Endless gets all thirteen on the intro day.

### 3. Orange clues are no longer a guarantee

The generator rule for the `Ill` role (`QzGenRule_AddSymptoms_4` in `DA_Generator`) originally rolled only `Disease` (green) symptoms. It now rolls `Disease` + `Mixed` (orange). A benign Ill survivor can therefore show an orange-only or green-plus-orange chart, just like a QuarantineNormal or QuarantineZombie survivor. Quarantine is still a safe choice for orange-only cases; the difference is that you no longer know for certain.

`Mixed` is kept rare on purpose: category weight 1.0 against `Disease` 7.5, so orange stays a notable complication instead of drowning the queue. The shipped rate is **37.2%** of Chicago Ill survivors showing at least one orange symptom (an earlier draft at 83% was rejected for turning every queue orange).

### 4. Infection hides behind tools

Every `Virus` role still rolls at least one `Virus`-category sign first (100% of Virus cases across Chicago, Miami and Endless in the QA simulation), so a complete work-up always finds the infection. What changed is where that sign tends to live:

- `Appearance` (eyes and visible signs) is weighted 4.5, below every tool section (Hammer 6.5, Stethoscope 6.5, Thermopulsometer 6.5, XRay 7.0, Matioscope 6.0).
- Visible Virus items carry low weights: RedEyes 0.55, BiteMark 0.55, GreenSkin/Necrosis/NosePus/EyePus 0.6, BentPosture 0.45, InvoluntaryGroaning 0.4.
- Tool-gated Virus items carry high weights: ExtremeTemp/ExtremePulse 1.9, CrossedReflex/VirusBreath/EyeHIV/EyeBacilli/OrgansMold 2.0, OrgansNecrosis 2.2, InfectedCrawlers/RottenOrgans 1.8.
- The base category weights are Disease 7.5, Virus 3.5, Mixed 1.0.

### Baseline vs. shipped numbers

Simulated across the full campaign model (`sim/campaign_report.py`, 1,000–1,200 full-campaign trials per campaign):

| Metric | Chicago base → mod | Miami base → mod | Endless base → mod |
|---|---|---|---|
| Distinct sections per random NPC | 1.38 → **1.67** | 0.88 → **1.64** | 1.54 → **1.90** |
| Random NPCs needing 3+ sections | 10.6% → **24.3%** | 5.2% → **20.8%** | 20.5% → **32.9%** |
| Unique symptoms per random NPC | 2.54 → **2.53** | 1.65 → **2.51** | 2.75 → **2.63** |
| Ill survivors showing ≥1 orange (Mixed) sign | 0% → **37.2%** | 0% → **34.2%** | 0% → **30.6%** |
| Virus cases with ≥1 Virus sign | 96.2% → **100%** | 64.3% → **100%** | 100% → **100%** |
| Virus cases with a visible Appearance red sign | 78.8% → **32.9%** | 53.1% → **40.6%** | 79.5% → **19.9%** |
| Sections needed to clear a Virus case (mean) | 2.27 → **2.33** | 1.30 → **2.04** | 2.99 → **3.12** |
| Ambiguous NPCs per queue (orange-only or Ill+orange) | 2.24 → **2.56** | 2.07 → **2.13** | 1.73 → **2.41** |
| Queues with more than 3 ambiguous NPCs | 18.9% → **24.1%** | 16.8% → **11.6%** | 6.8% → **19.8%** |

Raw symptom count per survivor barely moves; the extra work comes from cases spanning more sections, which is the point: you use more of your toolkit per survivor instead of seeing more clutter on one screen.

---

## Symptom unlock schedule (Chicago)

Day 1 is the scripted tutorial day and is protected: the generator pool and symptoms chart are the original 7 authored symptoms, and the two fixed tutorial profiles (`DA_NPCChicago_01_1` QuarantineNormal with `Mixed.Conjunctivitis`, `DA_NPCChicago_01_2` Normal) are untouched. No new symptom can spawn on Day 1.

| Day | New symptoms | Category | Section / check | Presentation and generator notes |
|---|---|---|---|---|
| 1 | *(none – authored tutorial set)* | – | – | YellowEyes, Conjunctivitis, RedEyes, Bruises, SkinCuts, BiteMark, Freckles |
| 2 | `Disease.KnockKnees`, `Disease.Tremor` | Disease | Appearance | KnockKnees: knee-buckling idle animation, no animation flags. Tremor: hand tremor animation; requires `Hands`, blocks `Hands` and `OrgansHands`. Spotlight: Thermopulsometer 8.0. |
| 4 | `Mixed.CrampFingers`, `Virus.BentPosture` | Mixed, Virus | Appearance | CrampFingers: hand cramp animation; requires `Hands`, blocks `Hands` and `OrgansHands`. BentPosture: additive upper-body humpback posture (`Humpback_Additive`, `UpperAdditive` layer), no animation flags. Spotlight: Hammer 8.5; Day 4 count curve override. |
| 6 | `Disease.VaricoseVeins`, `Mixed.BleedingWound`, `Mixed.DeepScars` | Disease, Mixed | Appearance | Texture-map symptoms. Purple veins, open wounds and scar tissue; no animation flags. |
| 9 | `Mixed.CompulsiveScratching`, `Virus.InvoluntaryGroaning` | Mixed, Virus | Appearance | CompulsiveScratching: reaction montages; requires `Hands`, blocks `Hands` and `OrgansHands`. InvoluntaryGroaning: groan body animation and zombie breath cue; no animation flags. Spotlight: Stethoscope 8.5. |
| 16 | `Disease.ParasiteWorms`, `Mixed.ParasiteLeeches`, `Virus.InfectedCrawlers` | Disease, Mixed, Virus | XRay | Worm minigame set. All three require `OrgansHands` and block `Hands`. X-Ray tool is available from Day 13. Spotlight: Matioscope 8.5. |
| 19 | `Virus.RottenOrgans` | Virus | XRay | Organ-replacement visual. Requires `OrgansHands`, blocks `Hands`. Spotlight: UV +7.0 (accumulates with the base UV weight of 3.0). |

Day 13 has no new symptoms from this mod; it gets an X-Ray spotlight (9.0) and the pool already grows from the base game's own unlocks. UVVirus joins the role mix from Day 20, after the UV tower is available.

Chicago generator pool size by day: **7** (D1) → **13** (D2) → **18** (D4) → **26** (D6) → **33** (D9) → **41** (D13) → **50** (D16) → **57** (D19–26).

---

## Modified assets

66 packages in total. Every package is a full asset replacement in the patch container; no new packages, no redirects, no code.

| Group | Count | Assets | What is edited |
|---|---|---|---|
| Symptom data | 13 | `DA_Symptom_Disease_KnockKnees`, `DA_Symptom_Disease_Tremor`, `DA_Symptom_Mixed_CrampFingers`, `DA_Symptom_Virus_BentPosture`, `DA_Symptom_Disease_VaricoseVeins`, `DA_Symptom_Mixed_BleedingWound`, `DA_Symptom_Mixed_DeepScars`, `DA_Symptom_Mixed_CompulsiveScratching`, `DA_Symptom_Virus_InvoluntaryGroaning`, `DA_Symptom_Disease_ParasiteWorms`, `DA_Symptom_Mixed_ParasiteLeeches`, `DA_Symptom_Virus_InfectedCrawlers`, `DA_Symptom_Virus_RottenOrgans` | `Levels`: `[Level.Miami]` → `[]`. All other properties (filling rule, category, section, animation flags, cues, textures) untouched. |
| Generator | 1 | `DA_Generator` | Export `QzGenRule_AddSymptoms_4`: `Categories` `[EQzSymptomCategory::Disease]` → `[Disease, Mixed]`. All other generator rules untouched. |
| Companies | 3 | `DA_CompanyChicago`, `DA_CompanyMiami`, `DA_CompanyEndlessChicago` | `BaseConfig.SymptomsWeights` (Categories / Sections / Items) and `BaseConfig.SymptomsCountWeights` curve values. `AvailableSymptoms`, `OpenedSymptoms` and all other fields untouched. |
| Chicago days | 26 | `DAY_Chicago01` … `DAY_Chicago26` | `RandQueue.Roles` weights, `RandQueue.CountRange`, `QzDayModifier_SetSymptomWeight` maps on Days 2/4/9/13/16/19, `QzDayModifier_SetSymptomsCountWeights` on Day 4, and `AddAvailableSymptom` + `OpenSymptoms` tags on unlock days (2, 4, 6, 9, 16, 19). |
| Miami days | 14 | `DAY_Miami01` … `DAY_Miami14` | `RandQueue.Roles`, `RandQueue.CountRange`, softened `SetSymptomWeight` spotlights on Days 2–9, 11, 12, and the Day 4 count curve override. No pool edits. |
| Endless days | 9 | `DAY_EndlessChikago_intro`, `DAY_EndlessChikago_1` … `DAY_EndlessChikago_7`, `DAY_EndlessChikago_Repeat` | `RandQueue.Roles`, `RandQueue.CountRange`, and the 13 symptom additions on the intro day (`AddAvailableSymptom` + `OpenSymptoms`). |

### Left untouched on purpose

- `DAY_Chicago27` and `DAY_Miami15` (no queue in the base game).
- Fixed profile slots, `AddProfiles`, `DynamicQuests`, `GiveTools`, `OpenFeatures` and every other day modifier export.
- Day 1 pool, chart and fixed tutorial profiles.
- All symptom presentation rules, animation blueprints, additive animations, montages, cues and textures.
- Save data structures (the mod changes no `SaveGame` fields).

---

## Campaign coverage

### Chicago (26 playable days)

Role shares are normalized from `RandQueue.Roles`. `N` Normal, `I` Ill, `V` Virus, `QN` QuarantineNormal, `QZ` QuarantineZombie, `UV` UVVirus. "Pool" is the cumulative generator pool after that day's unlocks; "New" lists this mod's unlocks.

| Day | NPCs | Role mix | Pool | New symptoms | Spotlight / curve |
|---|---|---|---|---|---|
| 1 | 5–6 | N 24%, I 24%, V 31%, QN 10%, QZ 11% | 7 | — | — |
| 2 | 6–7 | N 24%, I 22%, V 32%, QN 10%, QZ 12% | 13 | KnockKnees, Tremor | Sec Thermopulsometer 8.0 (replace) |
| 3 | 7–8 | N 22%, I 24%, V 32%, QN 10%, QZ 12% | 13 | — | — |
| 4 | 6–8 | N 23%, I 23%, V 30%, QN 11%, QZ 13% | 18 | CrampFingers, BentPosture | Sec Hammer 8.5 (replace); count curve override (peak 2, tail to 8) |
| 5 | 7–9 | N 24%, I 21%, V 31%, QN 10%, QZ 14% | 18 | — | — |
| 6 | 6–8 | N 23%, I 25%, V 29%, QN 11%, QZ 12% | 26 | VaricoseVeins, BleedingWound, DeepScars | — |
| 7 | 5–8 | N 23%, I 22%, V 33%, QN 10%, QZ 12% | 26 | — | — |
| 8 | 5–7 | N 23%, I 23%, V 31%, QN 10%, QZ 13% | 26 | — | — |
| 9 | 8–10 | N 21%, I 22%, V 33%, QN 11%, QZ 13% | 33 | CompulsiveScratching, InvoluntaryGroaning | Sec Stethoscope 8.5 (replace) |
| 10 | 9–12 | N 22%, I 22%, V 31%, QN 12%, QZ 13% | 33 | — | — |
| 11 | 7–11 | N 20%, I 23%, V 32%, QN 11%, QZ 13% | 33 | — | — |
| 12 | 8–10 | N 23%, I 25%, V 30%, QN 10%, QZ 12% | 33 | — | — |
| 13 | 10–12 | N 22%, I 21%, V 31%, QN 12%, QZ 13% | 41 | — | Sec XRay 9.0 (replace) |
| 14 | 8–10 | N 21%, I 22%, V 34%, QN 12%, QZ 11% | 41 | — | — |
| 15 | 9–12 | N 23%, I 24%, V 32%, QN 10%, QZ 12% | 41 | — | — |
| 16 | 9–11 | N 23%, I 22%, V 34%, QN 11%, QZ 11% | 50 | ParasiteWorms, ParasiteLeeches, InfectedCrawlers | Sec Matioscope 8.5 (replace) |
| 17 | 6–11 | N 24%, I 24%, V 28%, QN 12%, QZ 13% | 50 | — | — |
| 18 | 5–7 | N 22%, I 25%, V 29%, QN 11%, QZ 14% | 50 | — | — |
| 19 | 9–14 | N 22%, I 22%, V 33%, QN 10%, QZ 13% | 57 | RottenOrgans | Sec UV 7.0 (accumulates) |
| 20 | 8–15 | N 21%, I 20%, V 30%, QN 10%, QZ 11%, UV 8% | 57 | — | — |
| 21 | 8–14 | N 24%, I 21%, V 28%, QN 11%, QZ 11%, UV 6% | 57 | — | — |
| 22 | 7–13 | N 24%, I 20%, V 30%, QN 11%, QZ 11%, UV 5% | 57 | — | — |
| 23 | 7–13 | N 21%, I 20%, V 29%, QN 11%, QZ 12%, UV 7% | 57 | — | — |
| 24 | 9–16 | N 23%, I 21%, V 28%, QN 11%, QZ 11%, UV 6% | 57 | — | — |
| 25 | 14–17 | N 23%, I 22%, V 27%, QN 11%, QZ 11%, UV 6% | 57 | — | — |
| 26 | 12–15 | N 21%, I 20%, V 30%, QN 10%, QZ 11%, UV 7% | 57 | — | — |

Role share ranges across the campaign: Normal 20–24%, Ill 20–25%, Virus 27–34%, QuarantineNormal 9.5–12%, QuarantineZombie 10.5–13.6%, UVVirus 5–8% (Days 20–26). The full raw weights live in `model/revised_roles_chicago.json`; counts, curves and spotlights live in `build/variants.py`.

### Miami (14 playable days)

The 13 animations are original Miami content and already enter Miami's pool through the base game's own day modifiers (`BleedingWound`, `Tremor`, `VaricoseVeins`, `DeepScars` on Day 1; `KnockKnees`, `BentPosture` on Day 2; `CrampFingers` Day 4; `InvoluntaryGroaning` Day 6; `CompulsiveScratching` Day 8; worm set Day 9; `RottenOrgans` Day 12). The cumulative Miami pool is unchanged: 5 → 7 → 10 → 12 → 15 → 16 → 18 → 20 → 23 → 23 → 26 → 27 (Days 1–12).

What the mod changes in Miami:

- **Role mixes** (all 14 days): Normal 20.8–24.9%, Ill 20.6–24.8%, Virus 27.7–32.4%, QuarantineNormal 9.7–12.9%, QuarantineZombie 12.8–15.0%; every core role present every day (base game had 4 of 14 days missing a role).
- **Queue size:** 8–10 / 8–11 per day instead of a flat 8 every day.
- **Base weights and count curve:** same category / item weights as Chicago, plus Miami's own items (BurnMark 1.2, ConcealedBiteMark 1.9, DogHostile 1.9, AggressiveNeuralReflex 1.9, VestibularAtaxia 1.4, ThoracicCollapse 1.3, SubsurfaceBruising 1.3, SurgicalScar 1.1, DogPredatoryAlert 1.2), count curve `17/14/10/6/4/2/1` for 1–6,8 symptoms, Day 4 curve override.
- **Softened spotlights** (replacing the shipped single-item spikes): Day 2 KnockKnees 1.8 / BentPosture 0.7; Day 3 Electroshock 8.5; Day 4 BurnMark 1.8 / CrampFingers 2.0; Day 5 Hammer 8.5; Day 6 InvoluntaryGroaning 0.9; Day 7 Dog 9.0; Day 8 Disease 7.5 / Mixed 1.0 / Virus 3.5 + Appearance 8.0 + Aggression 2.2 / CompulsiveScratching 2.2; Day 9 UV 9.0; Day 11 UV 9.0; Day 12 XRay 9.5 + RottenOrgans 2.4.

### Endless (9 days)

`DAY_EndlessChikago_intro` unlocks all 13 symptoms in both `AddAvailableSymptom` and `OpenSymptoms`; the pool stays at 58 for every Endless day. Base weights, count curve (`17/14/10/6/4/2/1/1` for 1–8 symptoms), queue ranges and role mixes are rebalanced:

| Day | Asset | NPCs | Role mix |
|---|---|---|---|
| 1 | `DAY_EndlessChikago_intro` | 8–9 | N 22%, I 23%, V 31%, QN 11%, QZ 12% |
| 2 | `DAY_EndlessChikago_1` | 8–9 | N 22%, I 23%, V 28%, QN 10%, QZ 12%, UV 5% |
| 3 | `DAY_EndlessChikago_2` | 8–10 | N 22%, I 21%, V 30%, QN 11%, QZ 12%, UV 4% |
| 4 | `DAY_EndlessChikago_3` | 8–10 | N 20%, I 23%, V 28%, QN 12%, QZ 13%, UV 4% |
| 5 | `DAY_EndlessChikago_4` | 8–9 | N 22%, I 21%, V 29%, QN 11%, QZ 12%, UV 5% |
| 6 | `DAY_EndlessChikago_5` | 8–10 | N 20%, I 20%, V 31%, QN 11%, QZ 13%, UV 4% |
| 7 | `DAY_EndlessChikago_6` | 8–9 | N 21%, I 21%, V 32%, QN 10%, QZ 12%, UV 4% |
| 8 | `DAY_EndlessChikago_7` | 8–10 | N 21%, I 21%, V 28%, QN 10%, QZ 15%, UV 5% |
| 9 | `DAY_EndlessChikago_Repeat` | 8–9 | N 23%, I 21%, V 29%, QN 12%, QZ 12%, UV 4% |

---

## Repository layout

```
.
├── README.md                    # project overview and quick start
├── LICENSE                      # MIT license
├── .github/
│   └── FUNDING.yml              # Ko-fi funding link
├── docs/
│   └── TECHNICAL.md             # this document
├── .gitignore
├── paths.py                     # shared path / environment configuration
├── build/
│   ├── variants.py              # design spec: schedule, weights, curves, ranges
│   ├── build_mod.py             # stage 1: edit UAPI JSON inputs (66 assets)
│   ├── build_stage2.py          # stage 2: UAssetTool fromjson -> legacy tree
│   ├── build_all.py             # full rebuild + all verification gates
│   └── package_release.py       # zip the built container for NexusMods
├── model/
│   ├── baseline_model.json      # parsed base-game model (tags, weights, days, profiles)
│   ├── symptom_flags.json       # Required/BlockingAnimationFlags per symptom
│   ├── revised_roles_chicago.json
│   ├── revised_roles_miami.json
│   └── revised_roles_endless.json
├── sim/
│   ├── sim_core.py              # symptom/queue simulator (shared by build + QA)
│   ├── metrics.py               # per-day balance metrics
│   ├── campaign_report.py       # baseline vs shipped comparison table
│   ├── decode_container.py      # decode the built container for QA
│   ├── model_from_container.py  # build compiled_model.json from decoded container
│   ├── check_tutorial_day.py    # Day 1 / early unlock regression check
│   ├── qa.py                    # Monte-Carlo campaign QA (invariants)
│   └── sample_days.py           # fully worked sample queues (Days 2, 11, 22)
├── verify/
│   ├── deepdiff.py              # small structural JSON diff
│   ├── verify_decode.py         # CUE4Parse decode of base + patched exports
│   ├── verify_diff.py           # structural diff of decoded exports
│   ├── verify_expected.py       # whitelist diff paths; export integrity
│   └── verify_semantic.py       # field-by-field check against variants.py
└── tools/
    ├── prepare_inputs.py        # extract the 66 inputs from your own game copy
    ├── UAssetTool/              # UAssetAPI wrapper (tojson / rewrite / fromjson)
    ├── CueTool/                 # CUE4Parse wrapper (dumpmanyover etc.)
    └── patches/
        └── uassetapi-name-count.patch
```

`model/baseline_model.json` is derived metadata only (tags, numbers, weights, profile references); no game assets are stored in this repository. Extracted inputs, built containers, helper binaries, mapping files and the AES key are never committed; `.gitignore` excludes all of them.

---

## Build pipeline

### How it works

1. **Stage 1 – edit JSON** (`build/build_mod.py`). For each of the 66 target assets, load the UAssetAPI JSON dump of the original asset from `work/qz/json/uapi/<asset>_uapi.json`, apply the tables in `build/variants.py`, write `work/qz/build/edited_json/<asset>.json`, and copy the original `.uasset/.uexp` pair into `work/qz/build/legacy_in/`.
2. **Stage 2 – rebuild legacy assets** (`build/build_stage2.py`). Each edited JSON is passed through `UAssetTool fromjson` (UAssetAPI, engine version `VER_UE5_6`) to produce `work/qz/build/legacy_out/QZSim/Content/.../<asset>.uasset/.uexp`.
3. **Pack** (`retoc -a <key> to-zen ... --version UE5_7`). Converts the legacy tree into the IoStore patch container `DifferentialDiagnosis_P.utoc/.ucas/.pak`.
4. **Verify** (`build/build_all.py` runs all four gates; any failure exits non-zero):
   - `retoc verify` on the built `.utoc`;
   - CUE4Parse decode (via `CueTool`) of all 66 assets from the base Paks and again from the base Paks + patched container;
   - structural diff (`deepdiff`) of base vs patched exports, then a property-path whitelist check that also asserts export counts, export names/order and property presence are identical;
   - semantic parity: the patched decoded exports are compared field by field against the design in `build/variants.py`.

`retoc`'s IoStore output is not byte-deterministic between runs (two conversions of the same legacy tree produce different `.utoc/.ucas` hashes with identical contents). Rebuilds are therefore verified by decoding the container and comparing exports, not by comparing container hashes.

### Requirements

- Windows with the .NET 10 SDK and Python 3.10+ (tested on Python 3.14).
- Your own legitimate copy of Quarantine Zone: The Last Check (base Pak files).
- [retoc](https://github.com/trumank/retoc) 0.1.5 (only `to-legacy`, `to-zen`, `verify` are used).
- A `jmap` typing/mappings file for the game's `QZSim` module, produced from your own game files with the usual jmap tooling. Place it at `work/qz/QZSim.jmap` or point `QZ_JMAP` at it.
- Your game's AES key, supplied through the `QZ_AES_KEY` environment variable (never stored in the repository).
- UAssetAPI at commit `05910ba8f6d278201120e10d87adbb06dfb3a097` with the included patch applied.
- CUE4Parse 1.2.2.202612 (the version referenced by `tools/CueTool/CueTool.csproj`).

### One-time setup

```powershell
# 0. Get the sources and run everything below from the repository root
git clone https://github.com/neck0l/QZ-Differential-Diagnosis.git
cd QZ-Differential-Diagnosis

# 1. Working directory layout (everything below work/ is gitignored)
#    work/BasePaks/        <- copy of QZSim/Content/Paks base files:
#                             global.utoc, global.ucas, QZSim-Windows.utoc/.ucas/.pak
#    work/qz/QZSim.jmap    <- your mappings file (or set QZ_JMAP)
#    work/retoc/retoc.exe  <- only if retoc is not on PATH

# 2. UAssetAPI fork + patch, then build both helper tools
git clone https://github.com/atenfyr/UAssetAPI.git tools/UAssetAPI
git -C tools/UAssetAPI checkout 05910ba8f6d278201120e10d87adbb06dfb3a097
git -C tools/UAssetAPI apply ../patches/uassetapi-name-count.patch
dotnet build tools/UAssetTool/UAssetTool.csproj -c Debug
dotnet build tools/CueTool/CueTool.csproj -c Debug
# Copy oo2core_9_win64.dll from your own game installation next to
# tools/CueTool/bin/Debug/net10.0/CueTool.dll if CUE4Parse asks for it.

# 3. Key + input extraction (from your own game copy)
$env:QZ_AES_KEY = "<your game AES key>"
python tools/prepare_inputs.py
```

`tools/prepare_inputs.py` extracts each of the 66 target assets from the base Paks with `retoc to-legacy -f <asset>` into `work/qz/legacy_probe/<asset>/QZSim/Content/...` and dumps its UAssetAPI JSON with `UAssetTool tojson ... VER_UE5_6` into `work/qz/json/uapi/<asset>_uapi.json`.

### Why the UAssetAPI patch is needed

Adding new tags to a day asset (for example `EQzNpcRole::QuarantineZombie` or a new `Symptom.*` tag) grows the asset's name map. UAssetAPI's stock writer leaves `NamesReferencedFromExportDataCount` at its original value, and `retoc to-zen` uses that count to slice the legacy name map when converting to Zen, which truncates the newly added names and corrupts the package. `tools/patches/uassetapi-name-count.patch` adds one line in `UAsset.WriteData` before the header is written:

```csharp
this.NamesReferencedFromExportDataCount = this.nameMapIndexList.Count;
```

### Environment variables

All scripts read `paths.py`, which resolves everything from the repository location and these optional overrides:

| Variable | Default | Purpose |
|---|---|---|
| `QZ_WORK` | `<repo>/work` | Root for extracted inputs, build outputs and audit outputs |
| `QZ_AES_KEY` | *(required)* | Game AES key for `retoc` and CUE4Parse |
| `QZ_JMAP` | `<work>/qz/QZSim.jmap` | Typing/mappings file |
| `QZ_BASE_PAKS` | `<work>/BasePaks` | Base-game Paks directory |
| `QZ_RETOC` | `retoc` on PATH, else `<work>/retoc/retoc.exe` | retoc executable |
| `QZ_DOTNET` | `dotnet` | dotnet executable |
| `QZ_UASSETTOOL` | `tools/UAssetTool/bin/Debug/net10.0/UAssetTool.dll` | UAssetTool build output |
| `QZ_CUETOOL` | `tools/CueTool/bin/Debug/net10.0/CueTool.dll` | CueTool build output |
| `QZ_MODEL_PATH` | `model/baseline_model.json`, or `compiled_model.json` for QA scripts | Model consumed by `sim_core.py` |

### Build and verify

```powershell
python build/build_all.py
# Optional: skip re-running stage 1 and reuse existing build/legacy_in + edited_json
python build/build_all.py --skip-stage1

# Package the built container into dist/QZ-Differential-Diagnosis-v1.0.zip
python build/package_release.py --version 1.0
```

A successful build prints:

```
retoc verify -> verified
packages: 66
decoded_base :: dumpmanyover done ok=66 fail=0
decoded_patched :: patch override files: 66 | dumpmanyover done ok=66 fail=0
assets checked: {'symptom': 13, 'gen': 1, 'day': 49, 'company': 3} total 66
unexpected diffs: 0
WHITELIST PASS: ...
errors: 0
SEMANTIC PARITY OK: ...
```

### Verified results for v1.0

| Check | Result |
|---|---|
| `retoc verify` | verified |
| CUE4Parse decode, base and patched | 66/66, 0 failures |
| Structural diff whitelist | 0 unexpected diffs; export counts/names/order and property presence identical on all 66 assets |
| Semantic parity vs `variants.py` | 0 errors |
| Patched container sizes | `.utoc` 7,228 bytes, `.ucas` 433,936 bytes, `.pak` 347 bytes |
| Rebuild reproducibility | all 66 edited JSONs and 132 legacy output files are byte-identical to the release build; decoded exports from a fresh rebuild are byte-identical to the release container (66/66) |

---

## Simulation and QA

After `build/build_all.py` (which writes `work/qz/build/pkglist.txt`):

```powershell
python sim/decode_container.py        # decode the built container -> work/qz/audit/decoded_container
python sim/model_from_container.py    # -> work/qz/audit/compiled_model.json
python sim/check_tutorial_day.py      # Day 1 + Day 2/Day 4 unlock gate check
python sim/qa.py                      # Monte-Carlo campaign invariant QA
python sim/sample_days.py             # worked example queues for Days 2, 11, 22
python sim/campaign_report.py         # baseline vs shipped metric comparison
python sim/metrics.py                 # baseline per-day metrics
```

`sim/qa.py` runs 2,500 Chicago, 1,500 Miami and 1,200 Endless campaigns twice: once with animation flag filtering enabled (as the game generator behaves) and once without. With flags enabled:

| Campaign | NPCs simulated | Issues |
|---|---|---|
| Chicago | 604,998 | `unknown_tag: 2,500` only |
| Miami | 193,451 | none |
| Endless | 94,175 | none |

Every run checks: fixed/profile slots present, tool and section unlocked before use, tag in that day's pool, tag not generated before its unlock day, new symptoms opened on unlock day, role/category rules (Normal empty, Ill no Virus, Virus has a Virus symptom, QN/QZ no Virus), symptom and section lock invariants, and RequiredAnimationFlags / BlockingAnimationFlags conflicts.

Notes on the QA results:

- **14 symptoms carry animation flags** (`Hands` / `OrgansHands`), including Tremor, CrampFingers, CompulsiveScratching and the worm/organ set. With flags modeled there are no conflicts; ignoring them produces 33,516 (Chicago), 11,028 (Miami) and 9,584 (Endless) conflicting NPCs, which is why those symptoms must stay separate from hand-only and organ-only checks when generating.
- **`unknown_tag: 2,500` in Chicago is a pre-existing base-game issue.** The fixed profile `DA_NPCChicago_22_1` on Day 22 lists `Symptom.Mixed.OrgansUnnaturalMov` in its `SymptomsList`, but no symptom asset with that tag exists in the base game. It is untouched by this mod and appears exactly once per simulated campaign.

`sim/check_tutorial_day.py` additionally confirms for the compiled container:

- Chicago Day 1 `AddAvailableSymptom` and `OpenSymptoms` tag sets equal the authored baseline 7-symptom set;
- the Day 1 pool is 7 symptoms and 4,000 simulated Day 1 queues (22,032 NPCs) produce 0 new-symptom tags;
- the two fixed Day 1 tutorial profiles keep their authored role and symptoms across 1,000 queues;
- Day 2 rolls only KnockKnees and Tremor; Day 4 rolls only those plus CrampFingers and BentPosture.

---

## Installation

1. Close the game.
2. Copy the `DifferentialDiagnosis` folder into your game's Paks directory:

   ```
   Quarantine Zone The Last Check\QZSim\Content\Paks\DifferentialDiagnosis\
       DifferentialDiagnosis_P.pak
       DifferentialDiagnosis_P.utoc
       DifferentialDiagnosis_P.ucas
   ```

   The archive already has the `DifferentialDiagnosis\` folder at its root, so extracting it into `QZSim\Content\Paks\` is enough. Keep the three files together in that folder. No mod loader or mod manager is required, and no base game file is modified.
3. Launch the game. Existing or new campaigns both use the mod.

To update to a newer version, close the game and overwrite the three files in `Paks\DifferentialDiagnosis\` with the new ones.

## Uninstallation

Close the game and delete `QZSim\Content\Paks\DifferentialDiagnosis\`. The base Paks are untouched, so the game returns to its original data. If you use a mod manager, remove the mod there instead.

## Save compatibility

- **Mid-campaign saves work.** The mod changes no `SaveGame` fields. Every day start / save load re-resolves the `DAY_*` asset for the new day and re-applies all earlier days' modifiers cumulatively, so the generator pool and chart rebuild themselves for the next day.
- Survivors already spawned on the current day keep their stored tags and role; nothing is rewritten retroactively. New queues from the next day onward use the mod's pools, weights and schedules.
- Removing the mod mid-save is equally safe: future days go back to the base pools and weights.
- Day 22's fixed profile references a symptom tag that does not exist in the base game (`OrgansUnnaturalMov`). This is original game data, is not changed by the mod, and does not affect saves.

## Mod compatibility

- Compatible with any other mod that does not override the same 66 data assets: `DA_Company*`, `DAY_*`, `DA_Generator` or the 13 `DA_Symptom_*` assets. If two mods replace the same package, only one version can win.
- No dependencies on other mods and no load-order requirements.

## Credits and third-party tools

- [retoc](https://github.com/trumank/retoc) – Unreal Engine IoStore / Zen conversion and verification.
- [UAssetAPI](https://github.com/atenfyr/UAssetAPI) – asset JSON round-trip (with the name-count patch in `tools/patches/`).
- [CUE4Parse](https://github.com/FabianFG/CUE4Parse) – independent decode / verification of base and patched exports.
- jmap tooling – game typing mappings used by UAssetAPI and CUE4Parse.

## License

MIT License. See [LICENSE](../LICENSE).
