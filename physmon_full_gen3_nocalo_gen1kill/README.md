# Full physmon on Gen3 without calorimeter material and with the Gen1 kill volume

[← overview](../README.md)

Local run of the complete physmon (`CI/physmon/phys_perf_mon.sh all`) on
`gen3-default` @ `00c67c41f` (2026-11-27) with two local changes
([`../inputs/variant_full_physmon.patch`](../inputs/variant_full_physmon.patch)):

1. **Material map without the calorimeter collector**: the provisional Gen3 map
   (release `gen3-material-map-provisional-v1`) with the bins of the three
   `CaloMaterialCollector*` surfaces set to vacuum; otherwise byte-identical
   (made with [`../inputs/vacuum_collector.jq`](../inputs/vacuum_collector.jq), see
   [SIMULATION.md](../SIMULATION.md), step 1). Used by Fatras and by the reconstruction.
2. **Geant4 kill volume with the Gen1 extent** (r ≤ 1202 mm, |z| ≤ 4002 mm)
   instead of the Gen3 `highestTrackingVolume` (r ≤ 1245 mm, |z| ≤ 4020 mm),
   in `physmon_simulation.py` and `physmon_simulation_gsf.py`.

**"Before"** is the CI physmon of the same commit without these changes
([herald view](https://acts-herald.app.cern.ch/view/acts-project/acts/15027631714/summary.html),
CI run 45614950683). Both runs are compared by histcmp against the same Gen1
CI references, so a histogram that failed before and passes now has moved
back to Gen1.

## Result

Simulation:

| Report | failed before | failed now | fixed | newly failed |
|---|---|---|---|---|
| Particles fatras | 19/20 | 12/20 | 7 | 0 |
| Particles geant4 | 20/20 | 0/20 | 20 | 0 |
| Particles ttbar | 0/17 | 0/17 | 0 | 0 |
| Vertices ttbar | 0/6 | 0/6 | 0 | 0 |

- **Geant4**: all 20 histograms pass, i.e. the particles agree with the Gen1
  reference again. The kill volume was the only cause.
- **Fatras** (particle gun): 7 of the 19 failures are gone. The 12 that remain
  come from the re-mapped tracker material (about 4 % more secondaries), not
  from the calorimeter (see [SIMULATION.md](../SIMULATION.md)).
- ttbar particles and vertices passed already before and still pass.

Reconstruction: no systematic change. The truth-tracking and single-muon
reports fail the same histograms as before, apart from one histogram each in
two CKF fitting reports and one fixed in the GSF refit (the collector is outside
the tracker). In the 4 muon and ttbar reports some histograms switch in both
directions (statistical; the simulated events differ). The GSF fit aborted in
CI on two unmasked FPEs; here it ran with the FPE monitoring switched off
(`ACTS_SEQUENCER_DISABLE_FPEMON=1`). Per-report numbers:
[`comparison.txt`](comparison.txt), names of the histograms:
[`comparison.json`](comparison.json).

| Report | failed before | failed now | fixed | newly failed |
|---|---|---|---|---|
| Truth tracking (KF) | 6/234 | 6/234 | 0 | 0 |
| Truth tracking (GSF) | – (workflow aborted in CI on two FPEs) | 88/234 | – | – |
| Truth tracking (GX2F) | 5/234 | 5/234 | 0 | 0 |
| Truth tracking (KF refit) | 5/234 | 5/234 | 0 | 0 |
| Truth tracking (GSF refit) | 64/234 | 63/234 | 1 | 0 |
| CKF finding performance \| trackfinding \| single muon \| truth smeared seeding | 2/47 | 2/47 | 0 | 0 |
| CKF fitting performance \| trackfinding \| single muon \| truth smeared seeding | 44/234 | 45/234 | 0 | 1 |
| CKF track summary \| trackfinding \| single muon \| truth smeared seeding | 18/55 | 18/55 | 0 | 0 |
| Seeding trackfinding \| single muon \| truth estimated seeding | 0/47 | 0/47 | 0 | 0 |
| CKF finding performance \| trackfinding \| single muon \| truth estimated seeding | 2/47 | 2/47 | 0 | 0 |
| CKF fitting performance \| trackfinding \| single muon \| truth estimated seeding | 36/234 | 37/234 | 0 | 1 |
| CKF track summary \| trackfinding \| single muon \| truth estimated seeding | 18/55 | 18/55 | 0 | 0 |
| Seeding trackfinding \| single muon \| default seeding | 1/47 | 1/47 | 0 | 0 |
| CKF finding performance \| trackfinding \| single muon \| default seeding | 2/47 | 2/47 | 0 | 0 |
| CKF fitting performance \| trackfinding \| single muon \| default seeding | 46/234 | 46/234 | 0 | 0 |
| CKF track summary \| trackfinding \| single muon \| default seeding | 19/55 | 19/55 | 0 | 0 |
| Seeding trackfinding \| single muon \| orthogonal seeding | 1/47 | 1/47 | 0 | 0 |
| CKF finding performance \| trackfinding \| single muon \| orthogonal seeding | 2/47 | 2/47 | 0 | 0 |
| CKF fitting performance \| trackfinding \| single muon \| orthogonal seeding | 42/234 | 42/234 | 0 | 0 |
| CKF track summary \| trackfinding \| single muon \| orthogonal seeding | 19/55 | 19/55 | 0 | 0 |
| Seeding trackfinding \| single muon \| GBTS seeding | 0/47 | 0/47 | 0 | 0 |
| CKF finding performance \| trackfinding \| single muon \| GBTS seeding | 2/47 | 2/47 | 0 | 0 |
| CKF fitting performance \| trackfinding \| single muon \| GBTS seeding | 35/234 | 35/234 | 0 | 0 |
| CKF track summary \| trackfinding \| single muon \| GBTS seeding | 20/55 | 20/55 | 0 | 0 |
| Seeding trackfinding \| 4 muon x 50 vertices \| default seeding | 0/47 | 1/47 | 0 | 1 |
| CKF finding performance \| trackfinding \| 4 muon x 50 vertices \| default seeding | 7/47 | 5/47 | 4 | 2 |
| CKF fitting performance \| trackfinding \| 4 muon x 50 vertices \| default seeding | 57/234 | 42/234 | 28 | 13 |
| CKF track summary \| trackfinding \| 4 muon x 50 vertices \| default seeding | 23/55 | 23/55 | 0 | 0 |
| Ambisolver finding performance \| trackfinding \| 4 muon x 50 vertices \| default seeding | 6/47 | 9/47 | 2 | 5 |
| IVF notime \| trackfinding \| 4 muon x 50 vertices \| default seeding | 38/71 | 39/71 | 1 | 2 |
| AMVF gauss notime \| trackfinding \| 4 muon x 50 vertices \| default seeding | 24/71 | 23/71 | 3 | 2 |
| AMVF grid time \| trackfinding \| 4 muon x 50 vertices \| default seeding | 23/71 | 21/71 | 3 | 1 |
| Seeding trackfinding \| ttbar with 200 pileup \| default seeding | 3/47 | 4/47 | 1 | 2 |
| CKF finding performance \| trackfinding \| ttbar with 200 pileup \| default seeding | 6/47 | 8/47 | 0 | 2 |
| CKF fitting performance \| trackfinding \| ttbar with 200 pileup \| default seeding | 118/234 | 124/234 | 8 | 14 |
| CKF track summary \| trackfinding \| ttbar with 200 pileup \| default seeding | 46/55 | 48/55 | 0 | 2 |
| Ambisolver finding performance \| trackfinding \| ttbar with 200 pileup \| default seeding | 8/47 | 8/47 | 0 | 0 |
| ML Ambisolver \| trackfinding \| ttbar with 200 pileup \| default seeding | 8/47 | 9/47 | 0 | 1 |
| AMVF gauss notime \| trackfinding \| ttbar with 200 pileup \| default seeding | 35/71 | 37/71 | 0 | 2 |
| AMVF grid time \| trackfinding \| ttbar with 200 pileup \| default seeding | 40/71 | 39/71 | 2 | 1 |
| Comparison - Truth tracking (GX2F vs KF) | 0/234 | 0/234 | 0 | 0 |

## Histograms that failed before and pass now

Each plot is the histcmp plot of that histogram (monitored vs. Gen1
reference, ratio below). Left: CI run without the changes, right: this run.

### Particles fatras

7 of 19 failed histograms pass now.

| histogram | before (old) | now (new) |
|---|---|---|
| `outcome` | <img src="plots/particles_fatras/old/outcome.svg" width="420"> | <img src="plots/particles_fatras/new/outcome.svg" width="420"> |
| `px` | <img src="plots/particles_fatras/old/px.svg" width="420"> | <img src="plots/particles_fatras/new/px.svg" width="420"> |
| `py` | <img src="plots/particles_fatras/old/py.svg" width="420"> | <img src="plots/particles_fatras/new/py.svg" width="420"> |
| `pz` | <img src="plots/particles_fatras/old/pz.svg" width="420"> | <img src="plots/particles_fatras/new/pz.svg" width="420"> |
| `q` | <img src="plots/particles_fatras/old/q.svg" width="420"> | <img src="plots/particles_fatras/new/q.svg" width="420"> |
| `vx` | <img src="plots/particles_fatras/old/vx.svg" width="420"> | <img src="plots/particles_fatras/new/vx.svg" width="420"> |
| `vy` | <img src="plots/particles_fatras/old/vy.svg" width="420"> | <img src="plots/particles_fatras/new/vy.svg" width="420"> |

### Particles geant4

20 of 20 failed histograms pass now.

| histogram | before (old) | now (new) |
|---|---|---|
| `e_loss` | <img src="plots/particles_geant4/old/e_loss.svg" width="420"> | <img src="plots/particles_geant4/new/e_loss.svg" width="420"> |
| `eta` | <img src="plots/particles_geant4/old/eta.svg" width="420"> | <img src="plots/particles_geant4/new/eta.svg" width="420"> |
| `m` | <img src="plots/particles_geant4/old/m.svg" width="420"> | <img src="plots/particles_geant4/new/m.svg" width="420"> |
| `number_of_hits` | <img src="plots/particles_geant4/old/number_of_hits.svg" width="420"> | <img src="plots/particles_geant4/new/number_of_hits.svg" width="420"> |
| `outcome` | <img src="plots/particles_geant4/old/outcome.svg" width="420"> | <img src="plots/particles_geant4/new/outcome.svg" width="420"> |
| `p` | <img src="plots/particles_geant4/old/p.svg" width="420"> | <img src="plots/particles_geant4/new/p.svg" width="420"> |
| `phi` | <img src="plots/particles_geant4/old/phi.svg" width="420"> | <img src="plots/particles_geant4/new/phi.svg" width="420"> |
| `pt` | <img src="plots/particles_geant4/old/pt.svg" width="420"> | <img src="plots/particles_geant4/new/pt.svg" width="420"> |
| `px` | <img src="plots/particles_geant4/old/px.svg" width="420"> | <img src="plots/particles_geant4/new/px.svg" width="420"> |
| `py` | <img src="plots/particles_geant4/old/py.svg" width="420"> | <img src="plots/particles_geant4/new/py.svg" width="420"> |
| `pz` | <img src="plots/particles_geant4/old/pz.svg" width="420"> | <img src="plots/particles_geant4/new/pz.svg" width="420"> |
| `q` | <img src="plots/particles_geant4/old/q.svg" width="420"> | <img src="plots/particles_geant4/new/q.svg" width="420"> |
| `q_over_p` | <img src="plots/particles_geant4/old/q_over_p.svg" width="420"> | <img src="plots/particles_geant4/new/q_over_p.svg" width="420"> |
| `theta` | <img src="plots/particles_geant4/old/theta.svg" width="420"> | <img src="plots/particles_geant4/new/theta.svg" width="420"> |
| `total_l0` | <img src="plots/particles_geant4/old/total_l0.svg" width="420"> | <img src="plots/particles_geant4/new/total_l0.svg" width="420"> |
| `total_x0` | <img src="plots/particles_geant4/old/total_x0.svg" width="420"> | <img src="plots/particles_geant4/new/total_x0.svg" width="420"> |
| `vt` | <img src="plots/particles_geant4/old/vt.svg" width="420"> | <img src="plots/particles_geant4/new/vt.svg" width="420"> |
| `vx` | <img src="plots/particles_geant4/old/vx.svg" width="420"> | <img src="plots/particles_geant4/new/vx.svg" width="420"> |
| `vy` | <img src="plots/particles_geant4/old/vy.svg" width="420"> | <img src="plots/particles_geant4/new/vy.svg" width="420"> |
| `vz` | <img src="plots/particles_geant4/old/vz.svg" width="420"> | <img src="plots/particles_geant4/new/vz.svg" width="420"> |


## Contents

| Path | Content |
|---|---|
| `plots/` | the histcmp plots above (before: from the CI herald view, now: this run) |
| `comparison.txt`, `comparison.json` | per report: failed histograms before/now, fixed and newly failed ones |
| `run/summary.md`, `run/histcmp_results.csv` | physmon summary of this run (links point to the full HTML reports, which are not stored here except `html/simulation/`) |
| `run/html/simulation/` | the histcmp reports of the simulation (open via a local web server, see below) |
| `run/data/` | all physmon histograms of this run (without `simulation_gsf`, which is only an input to the GSF fits, as in CI) |
| `run/logs/`, `run/memory/` | log, wall time and memory per workflow |
| `run/reference.sha256` | the Gen1 references used |

## How to reproduce

Environment: standalone ACTS build **with Pythia8** (ttbar), Geant4 and DD4hep,
Python tools as in CI (`Python/Examples/tests/requirements.txt` plus
`histcmp==0.12.0`, `typer`, `pydantic`, `uv`; here in a separate venv).

```bash
cd <acts>                                    # gen3-default @ 00c67c41f, clean CI/physmon
uv run --no-project CI/physmon/reference.py pull \
  --manifest CI/physmon/reference.sha256 --reference-dir CI/physmon/reference
git apply <this repo>/inputs/variant_full_physmon.patch   # adapt the file:// path of the map
export ACTS_PHYSMON_NO_FETCH=1 ACTS_SEQUENCER_DISABLE_FPEMON=1 TMPDIR=<outdir>/tmp
mkdir -p $TMPDIR
CI/physmon/phys_perf_mon.sh all <outdir> <number of histcmp jobs>   # several hours (ttbar runs single-threaded)
git checkout CI/physmon
```

Comparison with the CI run and the plots above (from the root of this repository):

```bash
python3 -I scripts/compare_physmon_runs.py \
  https://acts-herald.app.cern.ch/view/acts-project/acts/15027631714/ <outdir> \
  physmon_full_gen3_nocalo_gen1kill --gallery "Particles fatras" "Particles geant4"
```

A single HTML report can be regenerated from `run/data/` and the references, e.g.

```bash
histcmp run/data/trackfitting_kf/performance_trackfitting.root \
  <acts>/CI/physmon/reference/trackfitting_kf/performance_trackfitting.root \
  --config <acts>/CI/physmon/config/default.toml -o report.html
```

HTML reports with their plots open best via a local web server
(`python3 -m http.server 8000 --bind 127.0.0.1 -d <dir>`, then
`http://127.0.0.1:8000/...`); a browser installed as a snap cannot follow the
links of a local file.
