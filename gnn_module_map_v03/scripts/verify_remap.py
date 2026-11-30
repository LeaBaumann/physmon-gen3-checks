"""Check a remapped module map against the original: same trees, branch names
and ROOT leaf types; inverse-mapping the module IDs gives back exactly the
original rows (all columns bit-identical); new IDs are valid Gen3 IDs.
Usage: python3 verify_remap.py <geoid_map.csv> <old prefix> <new prefix>"""
import csv, sys
import numpy as np
import ROOT
csvf, old, new = sys.argv[1:4]
g1, g3 = [], []
for r in csv.DictReader(open(csvf)):
    g1.append(int(r["gen1_packed"])); g3.append(int(r["gen3_packed"]))
inv = dict(zip(g3, g1))
for kind, cols in (("doublets", ["Module1","Module2"]), ("triplets", ["Module1","Module2","Module3"])):
    fo, fn = ROOT.TFile.Open(f"{old}.{kind}.root"), ROOT.TFile.Open(f"{new}.{kind}.root")
    ko = [k.GetName() for k in fo.GetListOfKeys()]; kn = [k.GetName() for k in fn.GetListOfKeys()]
    to, tn = fo.Get(ko[0]), fn.Get(kn[0])
    bo = [b.GetName() for b in to.GetListOfBranches()]; bn = [b.GetName() for b in tn.GetListOfBranches()]
    types_o = {b: to.GetLeaf(b).GetTypeName() for b in bo}; types_n = {b: tn.GetLeaf(b).GetTypeName() for b in bn}
    assert ko[0] == kn[0], (ko, kn)
    assert sorted(bo) == sorted(bn), "branch names differ"
    assert types_o == types_n, {b: (types_o[b], types_n[b]) for b in bo if types_o[b] != types_n[b]}
    assert to.GetEntries() == tn.GetEntries()
    do = ROOT.RDataFrame(to).AsNumpy(bo); dn = ROOT.RDataFrame(tn).AsNumpy(bn)
    for c in cols:
        assert all(int(x) in inv for x in np.unique(dn[c])), f"{c}: ID not a Gen3 ID from the map"
        dn[c] = np.array([inv[int(x)] for x in dn[c]], dtype=do[c].dtype)
    so = np.lexsort([do[c] for c in reversed(cols)]); sn = np.lexsort([dn[c] for c in reversed(cols)])
    for b in bo:
        a, n = do[b][so], dn[b][sn]
        assert a.dtype == n.dtype and np.array_equal(a.view(np.uint8), n.view(np.uint8)), f"{b} differs"
    print(f"{kind}: OK  tree {kn[0]}, {tn.GetEntries()} entries, {len(bn)} branches, leaf types identical, all rows bit-identical after inverse mapping")
