# Stop only at FPEs inside sympyStep<Vacuum, with Jacobian> and dump the state.
# Usage: gdb -q -batch -x cmds.gdb --args $(which python3) gsf_chunk.py <outdir> <simdir> 1031 1 1
# Before use, set OFF/SIZE in catch3.py from:
#   nm -C -S --defined-only <build>/lib/libActsCore.so | grep 'sympyStep<(Acts::detail::SympyStepMode)0, true>'
# and adjust the path below.
set pagination off
set auto-solib-add off
source catch3.py
handle SIGFPE nostop noprint pass
catch signal SIGFPE
condition 1 $in_sympy()
commands 1
  dump_sympy
  continue
end
run
