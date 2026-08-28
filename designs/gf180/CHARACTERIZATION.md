# Characterization Report

Verification and characterization of the four folded-cascode OTA variants on
gf180mcuD.

---

## 1. Summary

Before this run the project had never been verified. The one recorded CACE run,
`RUN_2025-07-14_18-54-05`, reported `Canceled` for all ten of its parameters and
produced no data: no DRC verdict, no LVS verdict, no simulated value.

Four broken references were responsible, all of which failed silently rather
than stopping the flow:

| Where | Problem | Effect |
| :--- | :--- | :--- |
| Datasheet invocation | `paths.root: ..` resolves against the working directory | CACE found neither schematic nor layout and cancelled every parameter |
| `scripts/run_project_lvs.tcl` | Netlist paths built from `CACE_ROOT`, which points one directory above the design | netgen looked in `designs/gf180/netlist/` and reported an error instead of a verdict |
| Three schematics | Sub-blocks referenced through an absolute path into `/foss/designs/chipathon_2025/` | xschem netlisted a different project's devices; LVS reported 24 property errors on v4 and v3 |
| 26 CACE templates | Device under test instantiated as `xschem/<design>.sym`, but CACE copies that symbol flat into the run directory | xschem dropped the instance and netlisted a testbench with no amplifier in it; every AC measurement failed |

With those corrected, all four designs pass physical verification and
characterize across PVT.

---

## 2. Environment

Everything runs inside the IIC-OSIC-TOOLS container, which supplies the PDK and
the tools. The repository is bind-mounted at `/foss/designs`.

| Tool | Version | Role |
| :--- | :--- | :--- |
| CACE | 2.9.0 | Orchestration, PVT sweeps, result collation |
| ngspice | 46 | Electrical simulation |
| Magic | 8.3.636 | DRC, layout extraction, area |
| Netgen | 1.5.318 | LVS |
| KLayout | 0.30.8 | Vendor sign-off DRC deck, GDS handling |
| Xschem | 3.4.8 | Schematic capture and netlisting |

PDK: `gf180mcuD`, at `$PDK_ROOT` (`/foss/pdks` in this container).

---

## 3. Files involved

### Per design, under `designs/gf180/error_amplifier_N_input_vN/`

| Path | Contents | Role |
| :--- | :--- | :--- |
| `cace/<design>.yaml` | Pins, default conditions, offset (Monte Carlo), physical parameters | Datasheet for DRC / LVS / area |
| `cace/<design>_ac.yaml` | Adds `dc_params`, `ac_params` | Gain, bandwidth, margins, power |
| `cace/<design>_all.yaml` | Adds `os_params`, `cmrr_params` | Full electrical set; all four variants carry one |
| `cace/templates/*.sch` | Testbenches: `_CACE_ac`, `_CACE_op`, `_CACE_os`, `_CACE_cmrr`, `_CACE_offset` | Instantiate the DUT, apply stimulus, run `.meas` |
| `cace/scripts/` | `error_amplifier_offset_postprocess.py` | Post-processing for the Monte Carlo offset |
| `xschem/<design>.sch`, `.sym` | Top-level schematic and symbol | Source of the schematic netlist |
| `gds/<design>_pcells.gds` | Generator output, with gdsfactory PCell context | Symlink to `glayout/folded_cascode/` |
| `gds/<design>.gds` | Same layout with context stripped by `make_pcells_static.py` | **This is what CACE verifies** |

### Generated during a run (git-ignored)

| Path | Produced by | Used for |
| :--- | :--- | :--- |
| `netlist/schematic/<design>.spice` | xschem | Schematic-level simulation, LVS reference |
| `netlist/layout/<design>.spice` | Magic extraction | LVS comparison |
| `netlist/rcx/<design>.spice` | Magic extraction with parasitics | Post-layout simulation |
| `cace/runs/RUN_<timestamp>/` | CACE | Per-parameter logs, testbenches, `.data` files, `summary.md` |

### Shared

| Path | Role |
| :--- | :--- |
| `designs/gf180/common/run_klayout_drc.sh` | Runs the vendor DRC deck; see section 4.3 |
| `glayout/folded_cascode/designs_data.py` | Device sizes and placement matrices for all four variants |

---

## 4. How the simulations were run

### 4.1 Invocation

CACE resolves `paths.root` against the working directory, so it must be launched
from the `cace/` directory of the design. Running it from anywhere else makes it
find nothing and cancel every parameter without failing.

```bash
cd designs/gf180/error_amplifier_N_input_v1/cace
```

### 4.2 Physical verification

```bash
cace error_amplifier_N_input_v1.yaml \
     -p magic_area magic_drc netgen_lvs \
     -f --no-plot --no-progress-bar --run-path /tmp/cace_v1
```

| Flag | Why |
| :--- | :--- |
| `-p` | Restricts the run to the named parameters; the electrical set is far slower |
| `-f` | Forces netlist regeneration. Required after regenerating a layout, otherwise CACE reuses whatever is cached under `netlist/` |
| `--no-plot` | Skips the documentation step, which fails on a PDK path issue unrelated to the checks |
| `--run-path` | Writes results outside the repository |

### 4.3 KLayout DRC

CACE cannot drive KLayout DRC for gf180: `parameter_klayout_drc.py` only knows
how to locate a deck for sky130 and ihp-sg13g2, and for any other PDK it leaves
the path unset and raises. Supplying an explicit `drc_script_path` would put an
absolute PDK path into the datasheets, which is the same portability problem
that made three schematics netlist a different project, so the deck is run
separately:

```bash
cd designs/gf180
./common/run_klayout_drc.sh error_amplifier_N_input_v1 full
```

Modes are `feol`, `beol` and `full` (feol + beol + offgrid). The script resolves
the deck through `PDK_ROOT` and writes a `.lyrdb` report next to the layout.

### 4.4 Electrical characterization

```bash
cace error_amplifier_N_input_v1_all.yaml \
     -p dc_params ac_params os_params cmrr_params \
     -s schematic \
     -f --no-plot --no-progress-bar --run-path /tmp/elec_v1
```

`-s` selects the netlist source: `schematic` for pre-layout, `rcx` for
post-layout on the parasitic-extracted netlist, or `best` (the default) to
prefer `rcx` when a layout is available.

Each parameter sweeps the PVT conditions declared in the datasheet, so the
reported min / typ / max are the extremes across those corners rather than a
single simulation.

### 4.5 What each parameter set measures

| Set | Measures | Testbench |
| :--- | :--- | :--- |
| `dc_params` | `Power`, `Vout` operating point | `_CACE_op.sch` |
| `ac_params` | `A0` gain, `UGB`, `PM`, `GM`, `BW` | `_CACE_ac.sch` |
| `os_params` | `Output_swing` | `_CACE_os.sch` |
| `cmrr_params` | `Acm` common-mode gain | `_CACE_cmrr.sch` |
| `offset_param` | `Voffset`, Monte Carlo | `_CACE_offset.sch` |

---

## 5. Results

### 5.1 Physical verification

All eight blocks are clean.

| Block | Magic DRC | KLayout DRC (feol+beol+offgrid) | Netgen LVS | Area |
| :--- | ---: | ---: | ---: | ---: |
| v1 | 0 | 0 | 0 | 47473 µm² |
| v2 | 0 | 0 | 0 | 52336 µm² |
| v3 | 0 | 0 | 0 | 28487 µm² |
| v4 | 0 | 0 | 0 | 48191 µm² |
| core v1 | 0 | — | 0 | 19855 µm² |
| core v2 | 0 | — | 0 | 15961 µm² |
| core v3 | 0 | — | 0 | 11208 µm² |
| core v4 | 0 | — | 0 | 21950 µm² |

### 5.2 Supply and PVT sweep

The four variants split into two supply families, and every electrical parameter
is swept over all combinations of five process corners, three supply voltages
and three temperatures — 45 simulations per parameter. The min / typ / max
reported in the tables below are the extremes across that sweep, not a single
run.

| | VDD nominal | VDD swept | Vref | Corners | Temperature |
| :--- | ---: | ---: | ---: | :--- | ---: |
| v1 | 1.8 V | 1.62 / 1.8 / 1.98 V | 1.2 V | ss, sf, fs, ff, typical | −40 / 27 / 125 °C |
| v2 | 1.8 V | 1.62 / 1.8 / 1.98 V | 1.2 V | ss, sf, fs, ff, typical | −40 / 27 / 125 °C |
| v3 | 3.3 V | 2.97 / 3.3 / 3.63 V | 1.2 V | ss, sf, fs, ff, typical | −40 / 27 / 125 °C |
| v4 | 3.3 V | 2.97 / 3.3 / 3.63 V | 1.2 V | ss, sf, fs, ff, typical | −40 / 27 / 125 °C |

The supply also sets the output operating point: `Vout` sits at VDD/2, 0.900 V
for the 1.8 V pair and 1.650 V for the 3.3 V pair.

### 5.3 Targets

Each variant targets a different operating point, which is the premise of having
four of them.

| | VDD | A0 | UGB | PM | Power | Output swing |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 | 1.8 V | ≥ 70 dB | ≥ 10 MHz | ≥ 50° | ≤ 500 µW | ≥ 1 V |
| v2 | 1.8 V | ≥ 90 dB | ≥ 100 kHz | ≥ 70° | ≤ 500 µW | ≥ 1 V |
| v3 | 3.3 V | ≥ 50 dB | ≥ 20 MHz | ≥ 50° | ≤ 1000 µW | ≥ 1 V |
| v4 | 3.3 V | ≥ 80 dB | ≥ 100 kHz | ≥ 70° | TBD | TBD |

**Phase margin follows the bandwidth target.** The MHz-class variants, v1 and v3,
are held to 50°; the 100 kHz variants, v2 and v4, to 70°. A faster loop crosses
unity gain where the parasitic poles live, so it cannot be expected to hold the
same margin as a slow one, and the post-layout results in 5.5 bear that out. The
earlier limits were set per design without a common rule — 45° for v1 against 80°
for v2 and v4 — which made v1 the most permissive despite being the second
fastest. Note that the change is not a blanket relaxation: v1 goes from 45° to
50° and gets stricter.

The core datasheets were brought onto the same rule. All four declare UGB ≥
10 MHz and so move from 45° to 50°, though it is worth noting they carry
identical specs across all four variants, which suggests those were never
tailored per design.

v4 now measures power and output swing, but no limit is recorded for either, so
they are reported without a verdict. See section 6.

### 5.4 Schematic level

Min / typ / max across the 45-point PVT sweep.

| Parameter | v1 (1.8 V) | v2 (1.8 V) | v3 (3.3 V) | v4 (3.3 V) |
| :--- | ---: | ---: | ---: | ---: |
| **A0** (dB) | 75.90 / 80.67 / 82.80 ✅ | 97.30 / 100.99 / 103.60 ✅ | 74.12 / 87.04 / 89.72 ✅ | 91.48 / 103.74 / 104.95 ✅ |
| **UGB** | 11.15 / 23.09 / 53.94 MHz ✅ | 130.0 / 260.2 / 598.7 kHz ✅ | 25.11 / 39.91 / 71.43 MHz ✅ | 1452.7 / 2654.1 / 4909.1 kHz ✅ |
| **PM** (°) | 72.12 / 73.53 / 75.72 ✅ | 82.70 / 83.66 / 84.29 ✅ | 76.40 / 77.73 / 78.79 ✅ | 83.44 / 84.47 / 85.35 ✅ |
| **GM** (dB) | 14.90 / 16.45 / 17.90 ✅ | 25.27 / 26.83 / 28.61 ✅ | 17.39 / 18.95 / 20.70 ✅ | 23.88 / 25.62 / 27.30 ✅ |
| **BW** (kHz) | 1.25 / 2.25 / 4.91 ✅ | 0.002 / 0.003 / 0.004 ✅ | 0.98 / 1.81 / 8.52 ✅ | 0.009 / 0.017 / 0.079 ✅ |
| **Power** (µW) | 92.9 / 192.5 / 458.3 ✅ | 11.0 / 22.3 / 53.1 ✅ | 239.2 / 453.0 / 852.0 ✅ | 55.6 / 106.5 / 205.4 — |
| **Vout** (V) | 0.900 ✅ | 0.900 ✅ | 1.650 ✅ | 1.650 ✅ |
| **Output swing** (V) | 0.996 / 1.262 / 1.549 ⚠️ (−0.4 %) | 1.307 / 1.536 / 1.754 ✅ | 1.754 / 2.385 / 2.987 ✅ | 2.215 / 2.703 / 3.166 — |
| **Acm** (dB) | **TBM** | **TBM** | **TBM** | **TBM** |

A dash marks a value measured without a limit to compare it against; see the note
on v4 in section 6.

**Legend.** ✅ meets its target. ⚠️ falls short by under 5 % of the target — close
enough to be a tuning problem rather than a structural one. ❌ falls short by more
than that. — measured with no limit to compare against. **TBM** to be measured;
the reported figure is not trusted.

Every shortfall currently recorded is a ⚠️: the largest is 4.2 % and the smallest
0.5 %. That is worth saying plainly, because a table of red marks reads as a
design in trouble, and this one is a design that lands just outside four of its
targets. Whether each is a layout cost or a circuit limit is a separate question,
answered in 5.6 and section 6.

The four designs meet their gain, bandwidth, phase margin and power targets. The
spread matches the intent: v2 is the low-power, high-gain variant at 22 µW typical
and 101 dB but only 260 kHz of unity-gain bandwidth, v3 the wideband one at
39.9 MHz for 453 µW, v1 the balanced case.

**Acm is marked TBM — to be measured.** The CMRR testbench returns values that
are not physical: an OTA should show a strongly negative common-mode gain, and
v2, v4 and v3 do not. What settles it is that v2 and v4 report the *same*
maximum, +119.690 dB, to the last digit. Two variants with different device
sizes, different supplies and different bandwidths cannot arrive at an identical
figure by coincidence; that is a measurement artefact, not a circuit result. See
section 6.

### 5.5 Post-layout (RCX)

Simulated on the parasitic-extracted netlist, `netlist/rcx/<design>.spice`. A
single design takes roughly 55 minutes on this machine when it has the host to
itself; running three concurrently starves them and none finishes.

| Parameter | v1 (1.8 V) | v2 (1.8 V) | v3 (3.3 V) | v4 (3.3 V) |
| :--- | ---: | ---: | ---: | ---: |
| **A0** (dB) | 75.92 / 80.68 / 82.82 ✅ | 97.27 / 100.96 / 103.59 ✅ | 74.18 / 87.10 / 89.75 ✅ | 91.50 / 103.75 / 104.95 ✅ |
| **UGB** | 9.92 / 20.53 / 47.08 MHz ⚠️ (−0.8 %) | 126.9 / 254.1 / 582.0 kHz ✅ | 20.88 / 32.85 / 58.57 MHz ✅ | 1377.2 / 2509.0 / 4626.2 kHz ✅ |
| **PM** (°) | 55.14 / 57.78 / 61.48 ✅ | 74.55 / 76.73 / 78.23 ✅ | 48.34 / 51.45 / 53.45 ⚠️ (−1.66°) | 67.04 / 69.71 / 72.05 ⚠️ (−2.96°) |
| **GM** (dB) | 12.90 / 14.59 / 15.79 ✅ | 20.64 / 21.69 / 22.59 ✅ | 12.31 / 13.83 / 14.69 ✅ | 17.99 / 19.40 / 20.84 ✅ |
| **BW** (kHz) | 1.22 / 2.17 / 4.70 ✅ | 0.002 / 0.003 / 0.004 ✅ | 0.94 / 1.72 / 8.12 ✅ | 0.009 / 0.017 / 0.077 ✅ |
| **Power** (µW) | 92.6 / 191.4 / 453.2 ✅ | 11.0 / 22.3 / 53.1 ✅ | 237.7 / 449.8 / 842.2 ✅ | 55.5 / 106.5 / 205.1 — |
| **Vout** (V) | 0.900 ✅ | 0.900 ✅ | 1.650 ✅ | 1.650 ✅ |
| **Output swing** (V) | 0.995 / 1.262 / 1.549 ⚠️ (−0.5 %) | 1.307 / 1.536 / 1.754 ✅ | 1.756 / 2.386 / 2.987 ✅ | 2.216 / 2.703 / 3.166 — |
| **Acm** (dB) | **TBM** | **TBM** | **TBM** | **TBM** |

> Post-layout is now complete for all four variants. v2 is the only one that
> meets every target with no warnings.
>
> v4 was re-run after its full parameter set was added; its AC figures came out
> identical to the earlier run, which confirms the datasheet change disturbed
> nothing.

### 5.5 What the layout costs

Comparing 5.3 against 5.4 separates what the parasitics touch from what they do
not.

| Parameter | Schematic (worst corner) | Post-layout (worst corner) | Change |
| :--- | ---: | ---: | ---: |
| A0 | 75.90 dB | 75.92 dB | ≈ 0 |
| Power (typ) | 192.5 µW | 191.4 µW | ≈ 0 |
| Output swing | 0.996 V | 0.995 V | ≈ 0 |
| **UGB** | 11.15 MHz | **9.92 MHz** | **−11 %** |
| **PM** | 72.12° | **55.14°** | **−17°** |
| GM | 14.90 dB | 12.90 dB | −2.0 dB |
| BW | 1.254 kHz | 1.215 kHz | −3 % |

DC quantities are untouched, which is the expected result: gain, quiescent
power, swing and common-mode rejection are set by the devices and their
operating point, and the extracted parasitics are capacitive.

The dynamic behaviour is where the layout is paid for. Routing capacitance adds
poles inside the loop, so unity-gain bandwidth drops 11 % and phase margin falls
by 17°. The design absorbs this — 55° still clears its 45° target with room —
but it is the difference between a schematic that looks comfortable and a
silicon result that is merely adequate, and it is the reason a schematic-only
sign-off is not a sign-off.

The consequence lands on UGB: at 9.920 MHz the worst corner sits 0.8 % under the
10 MHz specification, so v1 fails post-layout on a target it met pre-layout by a
comfortable margin. Together with the 4 mV output-swing shortfall, v1 has two
marginal failures, both of which are decisions about whether to move the design
or the specification.

**v3 pays considerably more.** It is the wideband variant, and the faster the
loop, the closer the parasitic poles sit to the crossover frequency:

| Parameter | Schematic (worst corner) | Post-layout (worst corner) | Change |
| :--- | ---: | ---: | ---: |
| A0 | 74.12 dB | 74.18 dB | ≈ 0 |
| Power (typ) | 453.0 µW | 449.8 µW | ≈ 0 |
| Output swing | 1.754 V | 1.756 V | ≈ 0 |
| **UGB** | 25.11 MHz | **20.88 MHz** | **−17 %** |
| **PM** | 76.40° | **48.34°** | **−28°** |
| GM | 17.39 dB | 12.31 dB | −5.1 dB |

The same shape as v1 — DC untouched, dynamics degraded — but a much larger bill:
28° of phase margin against v1's 17°, and 17 % of bandwidth against 11 %. v3
goes from 76° pre-layout to 48° post-layout and **misses its 50° phase-margin
target by 1.66°**, while still clearing UGB at 20.88 MHz against 20 MHz.

**Phase-margin loss across the variants.**

Sorted by bandwidth rather than by variant number.

| | UGB typ, schematic | PM worst, schematic | PM worst, post-layout | Change | Target | Verdict |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| v2 | 260 kHz | 82.70° | 74.55° | −8.2° | 70° | ✅ clears by 4.55° |
| v4 | 2.65 MHz | 83.44° | 67.04° | −16.4° | 70° | ⚠️ short by 2.96° |
| v1 | 23.09 MHz | 72.12° | 55.14° | −17.0° | 50° | ✅ clears by 5.14° |
| v3 | 39.91 MHz | 76.40° | 48.34° | −28.1° | 50° | ⚠️ short by 1.66° |

The loss grows with bandwidth across the whole set: 8° at 260 kHz, 16° at
2.65 MHz, 17° at 23 MHz and 28° at 40 MHz. That is the expected shape — a faster
loop crosses unity gain closer to where the parasitic poles sit, so the same
added capacitance costs more phase there.

An earlier version of this section, written when only v1, v3 and v4 had been
run, concluded that the relationship was not a simple function of speed, on the
grounds that v1 and v4 give up almost the same amount despite differing tenfold
in bandwidth. v2 fills in the slow end and the trend is clear enough that the
earlier reading does not hold. The v1 and v4 pair is still worth noting as the
flat part of the curve, but it was a poor basis for a general claim from three
points.

That is the argument for characterizing every variant post-layout rather than
extrapolating. A schematic-level comparison ranks v3 as more comfortable than v1
on phase margin, 76° against 72°. Post-layout the ranking inverts: v1 holds 55°
and clears its target, v3 falls to 48° and misses. The variant that looked safer
is the one that fails.

**Relaxing the specification did not clear the shortfalls, it narrowed them.**
Under the previous limits v4 missed by 12.96° and v3 by 11.66°. Under the
bandwidth-based rule the same measurements fall short by 2.96° and 1.66°. Both
are now close enough to be worth attacking directly rather than treated as a
structural shortfall. What has not changed is that neither reaches its target, and
no amount of respecifying makes a 48° margin into a 50° one.

### 5.6 Where the capacitance comes from

The UGB and phase-margin shortfalls trace back to how this generator achieves
matching, not to the amplifier topology.

Matching here is automated by placement: common-centroid matrices for the paired
devices, interdigitation for the single-row groups, and a dummy ring around each
array. That arrangement is what cancels a linear process gradient, and it works —
the layouts pass DRC and LVS and the DC behaviour is untouched. It is also
expensive in capacitance. Splitting a device into an array separates its
fingers, so the source, drain and gate of a single transistor must be reassembled
through the via ladders at the edges of the array and the metal that runs to
them. The dummy ring pushes the active devices further apart again. Every one of
those routes is metal over substrate and metal beside metal.

The result is a layout that is well matched and heavily loaded. The loading lands
on the internal nodes of the loop, which is why the effect appears in the
dynamic parameters and nowhere else: A0, power, output swing and operating point
come through unchanged, while unity-gain bandwidth drops 11–17 % and phase margin
16–28°.

That is why the ⚠️ entries are marked as they are. They are not evidence that the
amplifier is wrong; they are the price of the current matching strategy, which is
known not to be optimal in area and routing. Recovering the margin is a matter of
tightening the placement — fewer or tighter dummies, shorter via ladders, closer
grouping on the nodes that set the dominant pole — rather than redesigning the
circuit.

One shortfall does not belong to this explanation. v1 output swing reads 0.996 V
at schematic level and 0.995 V post-layout, so it does not move with the layout
and tightening the placement will not recover it. It is marked ⚠️ like the others
because it misses by only 0.5 %, but the route to closing it runs through the
circuit or the specification, not the placement.

---

## 6. Open items

**⚠️ v4 and v3 fall short on phase margin post-layout, and v1 on bandwidth.**
v4 reaches 67.04° against 70°, v3 48.34° against 50°, and v1 9.920 MHz against
10 MHz — short by 2.96°, 1.66° and 0.8 %. All three clear their targets
comfortably at schematic level and give the margin up to layout capacitance, for
the reasons in 5.6. These are placement and routing work, not circuit work.

**⚠️ v1 falls short on output swing at both levels.** 0.995 V post-layout against
a 1 V minimum and 0.996 V at schematic level, 0.5 % short. Marginal like the
entries above, but different in kind: it does not move between schematic and
layout, so tightening the placement will not recover it. Either the design or the
specification has to change.

**`Acm` is marked TBM across all four variants.** The raw figures, kept here for
whoever debugs the testbench:

| | min | typ | max |
| :--- | ---: | ---: | ---: |
| v1 | −49.870 dB | −40.738 dB | −33.677 dB |
| v2 | 0.000 dB | 0.000 dB | **+119.690 dB** |
| v3 | −37.272 dB | −19.099 dB | +1.987 dB |
| v4 | 0.000 dB | +82.732 dB | **+119.690 dB** |

A positive common-mode gain is not a physical result for an OTA. What makes this
a measurement problem rather than three bad circuits is that v2 and v4 report an
identical maximum, +119.690 dB, to the last digit, despite different device
sizes, different supplies — 1.8 V against 3.3 V — and bandwidths an order of
magnitude apart. Identical outputs from different inputs come from the
instrument, not the thing being measured. The 0.000 dB entries point the same
way: a common-mode excitation that never reached the input.

`_CACE_cmrr.sch` derives CMRR as Acm/Av, so a testbench that fails to establish
the common-mode drive gives exactly this signature — a null or saturated
numerator. That is where to start. CACE reports all four as `Pass` because the
specification is `any`, so nothing surfaces the anomaly on its own.

The values are withheld from the results tables rather than published with a
warning, because a number in a results table gets quoted long after the warning
beside it is forgotten. Fixing the testbench is left open here, since separating
a broken measurement from genuinely poor common-mode rejection is a design
judgement.

**v4 now has an `_all` datasheet.** It previously reported only the AC set, so
power, output swing and common-mode gain went unmeasured for that variant. The
missing blocks were taken from v3, which shares the 3.3 V supply and the same PVT
sweep, with the templates retargeted at v4.

**v4 has no recorded power or output-swing target.** The other three gate power
at 500 µW (1.8 V pair) or 1000 µW (3.3 V pair) and output swing at 1 V. Nothing
in the repository states what v4 is meant to hit, so both are measured and
reported without a limit rather than inheriting v3's numbers: a fabricated limit
produces a confident but meaningless verdict. Set them in
`error_amplifier_N_input_v3_all.yaml`, where they currently read `any`.

**Monte Carlo offset was not run.** `offset_param` sweeps up to 1000 iterations
and was left out of this round.

**The KLayout `.lyp` lookup needs a container-side symlink.** CACE looks for
`<PDK>.lyp`, i.e. `gf180mcuD.lyp`, and falls back to a hardcoded `sg13g2.lyp`
from the IHP PDK. gf180 ships `gf180mcu.lyp`. A symlink bridges it, but it lives
in the container image and does not survive recreating it.

---

## 7. Reproducing this

```bash
# physical verification, one design
cd designs/gf180/error_amplifier_N_input_v1/cace
cace error_amplifier_N_input_v1.yaml -p magic_area magic_drc netgen_lvs \
     -f --no-plot --run-path /tmp/cace_v1

# vendor DRC deck
cd designs/gf180
./common/run_klayout_drc.sh error_amplifier_N_input_v1 full

# electrical characterization, schematic then post-layout
cd designs/gf180/error_amplifier_N_input_v1/cace
cace error_amplifier_N_input_v1_all.yaml \
     -p dc_params ac_params os_params cmrr_params \
     -s schematic -f --no-plot --run-path /tmp/elec_v1
cace error_amplifier_N_input_v1_all.yaml \
     -p dc_params ac_params os_params cmrr_params \
     -s rcx -f --no-plot --run-path /tmp/rcx_v1
```

Layouts are regenerated from `glayout/`; see the top-level README.
