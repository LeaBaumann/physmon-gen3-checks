"""Remap the module IDs of a GNN module map (doublets/triplets ROOT files)
from Gen1 to Gen3 ODD geometry identifiers.

Usage (needs PyROOT, e.g. after `source ~/setup_acts.sh`):
    python3 remap_module_map.py <geoid_map.csv> <input prefix> <output prefix>

<geoid_map.csv>: output of Examples/Scripts/Python/generate_geoid_map.py
                 (columns gen1_packed, gen3_packed, ...).
<input prefix>:  e.g. v02/module_map_odd_2k_events.1e-03.float.v1_3_PATCH
                 (reads <prefix>.doublets.root and <prefix>.triplets.root).
<output prefix>: same for the output files.

Only the Module1/Module2(/Module3) columns change (packed Gen1 ID -> packed
Gen3 ID); all other columns are copied unchanged. The output tree is a clone
of the input tree, so tree name, title, branch names and leaf types
(e.g. ULong_t for the module IDs) stay exactly the same. The rows are sorted
by the new module IDs again, as the input is sorted lexicographically by its
module IDs. Fails if any module ID has no Gen3 partner.
"""

import csv
import sys

import numpy as np
import ROOT

ROOT.gInterpreter.Declare(
    r"""
#include <TFile.h>
#include <TTree.h>
#include <unordered_map>
#include <vector>
#include <string>
#include <stdexcept>

void remapModuleMapTree(const std::string& in, const std::string& out,
                        const std::vector<std::string>& cols,
                        const std::vector<Long64_t>& order,
                        const std::unordered_map<ULong_t, ULong_t>& map) {
  TFile fin(in.c_str());
  TTree* tin = nullptr;
  for (auto* key : *fin.GetListOfKeys()) {
    tin = dynamic_cast<TTree*>(fin.Get(key->GetName()));
    if (tin) break;
  }
  if (!tin) throw std::runtime_error("no tree in " + in);
  std::vector<ULong_t> ids(cols.size());
  for (std::size_t i = 0; i < cols.size(); ++i) {
    if (tin->SetBranchAddress(cols[i].c_str(), &ids[i]) < 0)
      throw std::runtime_error("cannot read branch " + cols[i]);
  }
  TFile fout(out.c_str(), "RECREATE", "", fin.GetCompressionSettings());
  TTree* tout = tin->CloneTree(0);
  for (Long64_t entry : order) {
    tin->GetEntry(entry);
    for (auto& id : ids) {
      auto it = map.find(id);
      if (it == map.end()) throw std::runtime_error("module ID without Gen3 partner");
      id = it->second;
    }
    tout->Fill();
  }
  tout->Write();
  fout.Close();
}
"""
)

geoid_csv, in_prefix, out_prefix = sys.argv[1:4]

m = ROOT.std.unordered_map["ULong_t", "ULong_t"]()
gen1, gen3 = {}, {}
with open(geoid_csv) as f:
    for row in csv.DictReader(f):
        g1, g3 = int(row["gen1_packed"]), int(row["gen3_packed"])
        gen1[g1] = g3
        m[g1] = g3
assert len(set(gen1.values())) == len(gen1), "Gen3 IDs not unique"

for kind, cols in (
    ("doublets", ["Module1", "Module2"]),
    ("triplets", ["Module1", "Module2", "Module3"]),
):
    fin = f"{in_prefix}.{kind}.root"
    # new sort order: lexicographic by the remapped module IDs
    tf = ROOT.TFile.Open(fin)
    keys = tf.GetListOfKeys()
    treeName = keys.At(0).GetName()
    ids = ROOT.RDataFrame(treeName, fin).AsNumpy(cols)
    tf.Close()
    missing = {int(x) for c in cols for x in np.unique(ids[c])} - gen1.keys()
    if missing:
        raise RuntimeError(f"{len(missing)} module IDs without Gen3 partner")
    newIds = [np.array([gen1[int(x)] for x in ids[c]], dtype=np.uint64) for c in cols]
    order = np.lexsort(list(reversed(newIds)))
    vorder = ROOT.std.vector["Long64_t"](order.astype(np.int64).tolist())
    vcols = ROOT.std.vector["std::string"](cols)
    ROOT.remapModuleMapTree(fin, f"{out_prefix}.{kind}.root", vcols, vorder, m)
    print(f"{kind}: {len(order)} rows -> {out_prefix}.{kind}.root")
