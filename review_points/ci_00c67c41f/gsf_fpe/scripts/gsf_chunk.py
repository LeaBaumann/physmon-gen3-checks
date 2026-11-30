"""Run the physmon GSF track fitting (CI/physmon/workflows/physmon_trackfitting_gsf.py)
on a chosen event range, e.g. to find or debug a single event.

Usage (ACTS Python environment, run from any directory):
    PYTHONPATH=<acts>/CI/physmon:<acts>/Examples/Scripts/Python:$PYTHONPATH \
    python3 gsf_chunk.py <outdir> <simdir> <skip> <events> <threads> [VERBOSE]

<simdir>: output of physmon_simulation_gsf.py (contains particles_simulation.root
          and hits.root), i.e. <physmon outdir>/simulation_gsf/simulation.
Set ACTS_SEQUENCER_FAIL_ON_UNMASKED_FPE=1 to make unmasked FPEs fail the run
(as in CI). Same fitter configuration as the physmon workflow; only the event
range, number of threads and log level differ.
"""

import sys
import tempfile
from pathlib import Path

import acts
from truth_tracking_gsf import runTruthTrackingGsf

outdir, simdir = sys.argv[1], Path(sys.argv[2])
skip, events, threads = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
level = acts.logging.VERBOSE if sys.argv[6:] == ["VERBOSE"] else acts.logging.INFO
sys.argv = [sys.argv[0], outdir]  # makeSetup parses the output directory
from physmon_common import makeSetup

setup = makeSetup()
with tempfile.TemporaryDirectory(dir=outdir) as temp:
    s = acts.examples.Sequencer(
        skip=skip, events=events, numThreads=threads, logLevel=level
    )
    runTruthTrackingGsf(
        trackingGeometry=setup.trackingGeometry,
        field=setup.field,
        digiConfigFile=setup.digiConfig,
        outputDir=Path(temp),
        inputParticlePath=simdir / "particles_simulation.root",
        inputSimHitsPath=simdir / "hits.root",
        decorators=setup.decorators,
        s=s,
    )
    s.run()
