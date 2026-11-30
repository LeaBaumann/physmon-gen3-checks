# GSF FPEs in `physmon_trackfitting_gsf.py`: where they come from

[← CI failures](../README.md) · [← overview](../../../README.md)

On Gen3 (`gen3-default` @ `00c67c41f`) the physmon GSF workflow aborts with
two unmasked floating point exceptions in the sympy stepper, once each in
10 000 events (FLTUND at `SympyStepperStepImpl.hpp:140`, FLTOVF at `:203`, see
[`../results/gsf_fpe_stacktraces.txt`](../results/gsf_fpe_stacktraces.txt)).
Short version: **the FPEs are a symptom.** For one badly fitted electron the
GSF backward pass misses its target surface, leaves the world and has no
condition left that stops it; its steps grow by a factor 4 per step until the
step length overflows.

## Result

1. **One event.** Both FPEs come from event 1031 only (found by bisecting the
   event range with [`scripts/gsf_chunk.py`](scripts/gsf_chunk.py)). The
   particle is an electron with p = 725 GeV, η = −2.93, going into the
   negative endcap, with very strong bremsstrahlung (~90 secondary photons and
   electrons in the simulation). The GSF estimate at the last measurement
   (z = −2947 mm) is p ≈ 1.9 GeV with a direction of θ ≈ 0.008 instead of
   ≈ 0.1: the fit has already gone wrong in the forward pass.
2. **Backward pass misses the target.** The GSF components have very
   different momenta (q/p from −0.03 to −0.53 /GeV) and drift apart by metres
   along z in the long gap volume `Tracker::Gap2` (r ≈ 200–235 mm). The
   mean stays at r ≈ 200 mm, never comes close to the beam line, passes z = 0,
   continues through the positive strip endcap and leaves the world at
   z = +4020 mm: the navigator reports "No more volume to progress to,
   stopping navigation".
3. **Nothing stops the propagation.** The backward pass is configured with
   `stopAtEndOfWorld = false` ("the target surface may lie outside the
   world"), `loopProtection = false` and no path limit
   (`Core/include/Acts/TrackFitting/GaussianSumFitter.hpp`, around l. 370), so
   it ends only at the target (reference) surface. Outside the world there is
   no field, the Runge-Kutta error estimate is ~0, and the step size scaling is
   at its maximum of 4 in every step: −2.6·10⁶ mm, −1.0·10⁷ mm, −4.1·10⁷ mm, …
   ([`results/event1031_verbose_excerpt.txt`](results/event1031_verbose_excerpt.txt)).
4. **The FPEs** (gdb at both of them,
   [`results/gdb_at_fpe.txt`](results/gdb_at_fpe.txt)): after 508 steps of the
   component, `h = −1.097·10³⁰⁸` mm.
   - FLTUND: `two_over_h = 2/h` = −1.8·10⁻³⁰⁸ is subnormal, in the generated
     kernel `rk4_vacuum_jac` (`codegen/sympy_stepper_math.hpp`); it is
     inlined, so the stack trace shows the call in
     `SympyStepperStepImpl.hpp:140`.
   - FLTOVF: `nextAccuracy = std::abs(h * stepSizeScaling)` with
     `stepSizeScaling = 4` (`SympyStepperStepImpl.hpp:203`).
5. **Effect.** None on the physics output: this track fails anyway
   ("Fit failed … PropagatorError:4, Propagation stopped before it reached the
   target surface"), with or without the FPEs.

**Why only Gen3?** Not shown. The mechanism is not Gen3 specific. The Gen3
simulation produces different events than Gen1 (different material), and the
Gen1 sample probably just has no track that fails in this way. 1 track in
10 000 events.

## Possible fixes

- In this PR: mask both FPEs (with a new issue that describes this cause).
  Either in the source with `// MARK: fpeMask(FLTUND, 1, #<issue>)` /
  `// MARK: fpeMask(FLTOVF, 1, #<issue>)` at the two lines (masks them for every
  workflow), or only in the physmon GSF workflow with
  `Sequencer(fpeMasks=[("Core/src/Propagator/detail/SympyStepperStepImpl.hpp:140", "FLTUND", 1), ("Core/src/Propagator/detail/SympyStepperStepImpl.hpp:203", "FLTOVF", 1)])`.
- Proper fix (GSF, separate PR): give the backward pass a stop condition when
  it misses the target, e.g. a path limit derived from the forward path
  length, or stop at the end of the world unless the target lies outside of
  it.

## How to reproduce

ACTS standalone build (RelWithDebInfo) at `gen3-default` @ `00c67c41f`.

```bash
source ~/setup_acts.sh
export PYTHONPATH=<acts>/CI/physmon:<acts>/Examples/Scripts/Python:$PYTHONPATH
G=<w>/gsf; mkdir -p $G
cd <acts>
# simulation as in physmon (10 000 events)
TMPDIR=$G python3 CI/physmon/workflows/physmon_simulation_gsf.py $G/simulation_gsf
SIM=$G/simulation_gsf/simulation

# 1) find the event: run event ranges, check which one fails (25 s each)
#    own TMPDIR per process: they all download the provisional map to the same name
run() { d=$G/chunk_$1_$2; mkdir -p $d; (cd $d && TMPDIR=$d ACTS_SEQUENCER_FAIL_ON_UNMASKED_FPE=1 \
  python3 <this repo>/review_points/ci_00c67c41f/gsf_fpe/scripts/gsf_chunk.py . $SIM $1 $2 1 $3 > log.txt 2>&1);
  echo "$1 $2 exit=$? $(grep -c 'exceeded configured' $d/log.txt) FPEs"; }
for k in 0 1 2 3; do run $((k*2500)) 2500 & done; wait     # → 0 2500 fails, …
run 1031 1                                                 # → exit=1 2 FPEs

# 2) VERBOSE log of that event
run 1031 1 VERBOSE
grep -E "Gsf step|Volume updated|No more volume|Fit failed" $G/chunk_1031_1/log.txt

# 3) state at the FPEs with gdb (set OFF/SIZE in catch3.py first, see cmds.gdb)
cd <this repo>/review_points/ci_00c67c41f/gsf_fpe/scripts
TMPDIR=$G ACTS_SEQUENCER_FAIL_ON_UNMASKED_FPE=1 \
  gdb -q -batch -x cmds.gdb --args $(which python3) gsf_chunk.py $G $SIM 1031 1 1
```

Notes on gdb: stopping at every SIGFPE and deciding in a Python loop, or
loading the debug info of all libraries (ROOT, Geant4, DD4hep, …), made gdb
hang for more than 20 minutes. `cmds.gdb` loads only `libActsCore` and
filters by the address range of `sympyStep` in a `catch signal` condition;
then the event takes seconds.
