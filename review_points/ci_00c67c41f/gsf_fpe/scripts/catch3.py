# gdb helper for cmds.gdb: $in_sympy() is true if the FPE is inside sympyStep<Vacuum, true>
# (address range of the symbol in libActsCore.so, so no debug info is read until the hit);
# dump_sympy prints registers, the faulting instruction, the backtrace and the step state.
# Only debug info of libActsCore is loaded: loading all libraries made gdb too slow.
import gdb
OFF, SIZE = 0x613700, 0x19ed   # sympyStep<Vacuum,true> in libActsCore.so (nm)
_base = [None]
class InSympy(gdb.Function):
    def __init__(self): super().__init__("in_sympy")
    def invoke(self):
        if _base[0] is None:
            pid = gdb.selected_inferior().pid
            for l in open(f"/proc/{pid}/maps"):
                if "libActsCore.so" in l and " 00000000 " in l:
                    _base[0] = int(l.split("-")[0], 16); break
        if _base[0] is None: return 0
        pc = int(gdb.parse_and_eval("(unsigned long)$pc"))
        return 1 if _base[0] + OFF <= pc < _base[0] + OFF + SIZE else 0
InSympy()
class Dump(gdb.Command):
    def __init__(self): super().__init__("dump_sympy", gdb.COMMAND_USER)
    def invoke(self, arg, tty):
        pc = int(gdb.parse_and_eval("(unsigned long)$pc"))
        print(f"=== SYMPY FPE pc_off={hex(pc-_base[0])} ===", flush=True)
        for c in ["p $_siginfo.si_code", "x/3i $pc", "info registers mxcsr"] + [f"p $xmm{i}.v2_double" for i in range(8)]:
            try: print(c, "->", gdb.execute(c, to_string=True).strip(), flush=True)
            except Exception as x: print(c, x, flush=True)
        gdb.execute("sharedlibrary libActsCore")
        print(gdb.execute("bt 2", to_string=True)[:1200], flush=True)
        f = gdb.newest_frame(); k = 0
        while f is not None and k < 4 and "sympyStep" not in (f.name() or ""):
            f = f.older(); k += 1
        gdb.execute(f"frame {k}")
        for e in ["h","initialH","errorEstimate","nStepTrials","stepTolerance","qop","pabs","m","t",
                  "state.stepSize","state.options.stepSizeCutOff",
                  "state.pathAccumulated","state.nSteps","state.field","state.pars","propDir"]:
            try: print(e, "=", gdb.parse_and_eval(e), flush=True)
            except Exception as x: print(e, "-> n/a:", x, flush=True)
Dump()
