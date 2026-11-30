# GNN module map with Gen3 geometry IDs (`odd_module_map_v03.tar`)

[← overview](../README.md)

## Why

With Gen3 as the default ODD geometry, the GNN tests (`test_gnn_module_map`,
`test_gnn_shrink_nodes_same_output`, `test_gnn4itk_example`; CI job `gnn_gpu`)
find no tracks: graph building and classification get no input, the track
container is empty. The module map in the CI model storage
(`https://acts.web.cern.ch/ci/gnn/odd_module_map_v02.tar`) stores the modules
by their packed **Gen1** geometry identifier (`GeometryIdentifier.value()`),
and `TrackFindingAlgorithmGnn` looks up every space point by the packed
identifier of its surface, which is now a Gen3 one. No Gen3 module is found in
the map.

The GNN model itself uses only positions as node features (r, φ, z, η of the
space point and its clusters), and the sensitive surfaces are at the same
places in Gen1 and Gen3. So only the identifiers in the module map have to
change; the model is kept (confirmed by Benjamin Huth).

## What v03 is

Same five files as v02, same file names:

| File | v03 |
|---|---|
| `module_map_odd_2k_events.1e-03.float.v1_3_PATCH.doublets.root` | `Module1`, `Module2`: Gen1 → Gen3 packed ID; everything else unchanged |
| `module_map_odd_2k_events.1e-03.float.v1_3_PATCH.triplets.root` | `Module1`–`Module3`: Gen1 → Gen3 packed ID; everything else unchanged |
| `gnn_odd_module_map.pt`, `gnn_odd_module_map.onnx`, `gnn_odd_module_map_hparams.yaml` | byte-identical to v02 |

SHA256 of the archive: see [`odd_module_map_v03.tar.sha256`](odd_module_map_v03.tar.sha256)
(`4e9cc010e9cd1abff59d11a6e6bc5131d7668c5626897de890c3a067f9840013`).
The archive itself (80 MB) is not stored in this repository.

## How it was made

1. **Gen1 → Gen3 mapping** ([`inputs/geoid_map_gen1_gen3.csv`](inputs/geoid_map_gen1_gen3.csv)),
   made with `Examples/Scripts/Python/generate_geoid_map.py` from ACTS
   (`gen3-default` @ `00c67c41f`): both ODD geometries are built and every
   sensitive Gen1 surface is matched to the Gen3 surface whose centre lies within
   0.1 mm. 18 824 pairs, every Gen3 ID used once. All 16 895 module IDs of the
   v02 map have a partner.
2. **Remapping** ([`scripts/remap_module_map.py`](scripts/remap_module_map.py), PyROOT):
   the input tree is cloned, so tree name, title, branch names, ROOT leaf types
   (`ULong_t` for the module IDs, `Float_t`/`UInt_t` for the rest) and the
   compression stay the same; only the module columns are replaced. The rows are
   sorted by the new module IDs, as v02 is sorted lexicographically by its IDs.
   (A first attempt with uproot wrote the IDs as `ULong64_t`; discarded, since
   the module map library reads the branches with a fixed type.)
3. **Check** ([`scripts/verify_remap.py`](scripts/verify_remap.py), PyROOT):
   same trees, branch names and leaf types; same number of rows (171 766
   doublets, 539 151 triplets); mapping the new IDs back to Gen1 gives every
   original row bit-identically; all new IDs are Gen3 IDs from the mapping.
4. **Archive**: the two new ROOT files plus the unchanged model files of v02,
   packed flat like v02 (`tar --sort=name --owner=0 --group=0 --numeric-owner`).
   Unpacked again and compared: model files identical to v02, map files
   identical to the checked ones.

Not checked locally: the GNN run itself (`ModuleMapCuda` needs an NVIDIA GPU).
That is the first run of the `gnn_gpu` job with v03; it should find tracks
again with an efficiency similar to Gen1. The output files contain geometry
IDs, so the reference hashes of these tests in `root_file_hashes.txt` change
in any case.

## How to reproduce

```bash
source ~/setup_acts.sh            # ACTS Python bindings + PyROOT
W=<work dir>; mkdir -p $W/v02 $W/v03
curl -L https://acts.web.cern.ch/ci/gnn/odd_module_map_v02.tar -o $W/odd_module_map_v02.tar
echo "1954d20ec0d947476dda06a6982774a193a8ad15dca4dec621b53761f329d493  $W/odd_module_map_v02.tar" | sha256sum -c
tar --no-same-owner -xf $W/odd_module_map_v02.tar -C $W/v02

python3 <acts>/Examples/Scripts/Python/generate_geoid_map.py -o $W/geoid_map_gen1_gen3.csv
M=module_map_odd_2k_events.1e-03.float.v1_3_PATCH
python3 scripts/remap_module_map.py $W/geoid_map_gen1_gen3.csv $W/v02/$M $W/v03/$M
python3 scripts/verify_remap.py     $W/geoid_map_gen1_gen3.csv $W/v02/$M $W/v03/$M

cp $W/v02/gnn_odd_module_map.{pt,onnx} $W/v02/gnn_odd_module_map_hparams.yaml $W/v03/
chmod 644 $W/v03/*
tar -C $W/v03 --sort=name --owner=0 --group=0 --numeric-owner --mtime='2026-11-30 00:00Z' \
  -cf $W/odd_module_map_v03.tar \
  gnn_odd_module_map.onnx gnn_odd_module_map.pt gnn_odd_module_map_hparams.yaml \
  $M.doublets.root $M.triplets.root
sha256sum $W/odd_module_map_v03.tar
```

## In ACTS

After `odd_module_map_v03.tar` is on `acts.web.cern.ch/ci/gnn/`, only
`CI/dependencies/download_models.sh` changes: URL `…/odd_module_map_v03.tar`
and the SHA256 above. Tests and scripts keep the same file names.
