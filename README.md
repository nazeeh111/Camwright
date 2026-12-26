<p align="center"><img src="docs/mark.svg" width="96" height="96" alt="Camwright cam profile and roller" /></p>

<h1 align="center">Camwright</h1>

<p align="center">Size an in-line roller cam, check every motion segment and export a profile with bounded approximation error.</p>

<p align="center"><a href="#run-locally">Run locally</a> · <a href="#check-the-bundled-cam">Try the bundled cam</a> · <a href="#size-the-base-for-a-fixed-roller">Size the base</a> · <a href="#explore-in-the-workbench">Explore radius pairs</a> · <a href="https://github.com/nazeeh111/Camwright/releases/latest">Download latest release</a></p>

<picture>
  <source media="(max-width: 600px)" srcset="docs/presentation/inspection-to-profile-mobile.png">
  <img src="docs/presentation/inspection-to-profile.png" alt="Actual failed 20/5 mm check, all nine radius-pair classifications, and the selected 25/4 mm native profile. Inspection survives Fail; geometry requires a fresh Pass. Every emitted vertex is drawn at equal spatial scale." width="100%">
</picture>

**How far can the base shrink with the same roller?** Keep the bundled 5 mm roller and the 20 mm lift. A 20 mm base fails the pressure limit. The new [pressure guide](#size-the-base-for-a-fixed-roller) points to a 22.021 mm trial that passes all three geometry checks. A separate [recorded grid workflow](docs/presentation/README.md), shown above, lets the roller change too and demonstrates reopening the selected profile in CAD.

<details>
<summary>Earlier recorded workspace</summary>

![Camwright with a failed pressure check, inspection saving enabled and geometry export disabled](docs/workspace.jpg)

The recorded 20 mm example fails the pressure check at a 60° cam-angle witness. Its inspection can still be saved; profile export is disabled.

</details>

Current source is the unreleased **0.2.2.dev0** generation. Historical release assets and saved results retain their original implementation identities.

## Run locally

Runs locally with Python and its standard library. No account or network service is used.

From a source checkout, with Python 3.12 or newer:

```sh
python3 run.py
```

Open the printed `http://127.0.0.1:.../` URL if the browser does not open. Stop the local server with Ctrl+C. `python3 -m camwright --no-browser --port 8000` chooses an explicit port. The default chooses a free port.

To install locally:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/camwright
```

Installation builds a wheel using setuptools; running Camwright has no third-party Python dependencies. The source launcher needs no installation. Windows virtual environments use `Scripts` instead of `bin`.

## Check the bundled cam

The workbench opens a 25 mm base with a 5 mm roller and checks it automatically. Change **Base radius** to `20`, then choose **Check geometry**. The pressure check fails. Choose **Witness 60°** to move the linked profile and lift cursors. Use the arrow keys to inspect adjacent angles. **Save inspection** keeps this observation and its exact project before you try a different base.

### Size the base for a fixed roller

Choose **Try 22.021 mm base** under *Pressure sizing*. This edits only the base and moves focus to **Check geometry**. Press Enter to check the new draft. **Undo** restores the prior base. Each edit disables inspection and export until a new result is available.

| Base (mm) | Roller (mm) | Zero-lift pitch (mm) | Check on the bundled cycle |
| ---: | ---: | ---: | --- |
| 20 | 5 | 25 | Pressure fails at a 60° witness |
| 22.020 | 5 | 27.020 | Pressure still fails |
| **22.021** | **5** | **27.021** | **Pass** |
| 25 | 5 | 30 | Pass on the original example |

The exact pressure threshold lies between **27.020010569 and 27.020010570 mm** of zero-lift pitch. The guide subtracts the entered roller and rounds the base upward to a 0.001 mm step. This example exports 265 vertices with physical and pitch deviations bounded by 0.009675 and 0.007737 mm respectively at 0.01 mm requested tolerance. Those are conservative upper bounds on approximation error.

Pressure alone cannot establish a working profile. Set the slope limit to `1` and try the resulting `5.234` mm base. Pressure passes but the pitch fails strict convexity and export remains blocked. [Read the derivation and its limits](docs/geometry.md#pressure-only-sizing).

Reproduce the two adjacent cases from a checkout, with fresh output filenames.

```sh
python3 -m camwright check camwright/examples/rejected.json --summary
python3 -m camwright explore camwright/examples/rejected.json --base-radii 22.020,22.021 --roller-radii 5 --out two.json
python3 -m camwright select two.json --project camwright/examples/rejected.json --out trial.json
python3 -m camwright export trial.json --out trial.zip
python3 -m camwright replay trial.zip
```

To resize that failing cam, export the passing profile, and read the CSV and DXF files back with the standard library:

```sh
python3 examples/csv_dxf_profile_check.py
```

It runs in a temporary directory and needs Python 3.12 or newer.

Inspect `result.status` and `pressure_guide` in the first response. Expect `fail` on that original input. The selected trial is checked again on export. Replay checks every saved member against fresh output and reports `verified-replay`.

### Edit the cycle

Edit spans and ending lifts in the motion table. Cumulative angles and remaining degrees help close the cycle. Add, reorder, remove and undo segments. **Save project** keeps the exact input strings in JSON. **Open project** imports those strings into an unchecked draft.

### Motion and coordinates

All dimensions are millimetres and spans are degrees. The axis passes through the cam center. Zero angle is +X, positive angles are counterclockwise, and +Y is upward. The physical cam is drawn solid; the dashed pitch curve follows the roller center. Its zero-lift radius is base plus roller radius. The physical surface is the inward normal offset by one roller radius.

Each segment uses the 3-4-5 polynomial `s(u)=s0+h(10u³−15u⁴+6u⁵)`. Displacement, velocity and acceleration are continuous at joins. Programs have 1–12 positive spans, nonnegative lifts, exactly 360° total and final zero lift. Pressure uses an exact slope limit `(0,1]`, with its approximate angle displayed. An angle-to-slope conversion is not implemented.

The checker returns Pass, Fail with a witness angle, or Unresolved when its interval/depth limits cannot establish the result. It checks pressure, strictly convex pitch, and local roller curvature separately. Unresolved never means Pass. The displayed preview is sampled, visual-only geometry.

## Save an inspection

After a completed check, **Save inspection** downloads `camwright-inspection.zip` for any of the three statuses. Extract it and open `inspection.html` in a browser to read the observation offline. Its pressure guide records the threshold and any trial for the fixed roller. Its condition and motion tables preserve exact witness fractions, unresolved intervals/reasons, work counts and implementation limits. `inspection.json` preserves the exact entered project strings, identity, native result, model/units, implementation version and completion time. The inspection contains no CAD or profile geometry and establishes no export-tolerance Pass or hardware approval.

Saving uses the server's completed snapshot without recomputing it. One completed inspection is retained in bounded memory, shared by tabs on that server. Editing disables Save inspection; a new check, failed/cancelled check or server restart invalidates the old receipt. A failed save retains the draft; concurrent edits or a new check prevent a delayed response from downloading as current. To reuse a record's inputs, save its `project` object as a project JSON, open it normally and check again. Open project does not accept an inspection as a trusted result. Try `camwright/examples/rejected.json` and `camwright/examples/unresolved.json` for saved failure and numerical-boundary records.

## Export profile geometry

Export recomputes current geometric checks and builds a complete ZIP in memory. It contains `cam.csv`, `pitch.csv`, `cam.svg`, `pitch.svg`, `camwright-project.json`, `checks.json` and `export.json`, with `cam.dxf` and `pitch.dxf` when CAD delivery passes. The export status reports CAD availability separately from the continuous-curve bounds. CSV angles are exact rational degree strings under `angle_deg_exact`; coordinates are `x_mm,y_mm`. SVG negates Y for display and uses millimetres. The default tolerance is 0.01 mm; the application accepts 0.0001–1 mm. Whole-interval bounds cover both continuous curves, every motion join and closure, and the serialized coordinate rounding. Metadata records achieved bounds, orientation, units, project identity and implementation version. Failed or unresolved export produces no geometry download.

## Project input contract

Numbers are ASCII fixed-decimal strings, preserved exactly. Signs and forms such as `+.5` and `1.` are allowed. Strings have at most 32 characters, magnitude at most 100000 and at most 12 fractional places after trailing zeros are removed. Scientific notation, rational literals, whitespace, underscores, JSON floats and booleans are rejected. Projects are versioned, limited to 32 KiB, and reject duplicate or unknown keys. Invalid imports retain the draft.

## Local execution limits

Only one calculation runs at once in a separate process. Checks use 2,048 interval evaluations per condition/segment; export uses 8,192 shared interval evaluations and depth 24. A real 30-second deadline kills and reaps the worker. Busy requests return a retryable error; cancellation is restricted to the current project identity. Requests bind only to 127.0.0.1, enforce the printed Host and same-origin JSON POST, and accept no filesystem paths. Geometry ZIP downloads are limited to 8 MiB; inspection snapshot memory, combined uncompressed contents and download size are each limited to 512 KiB. This is a local workspace, not an internet server.

## Engineering limits

The bounds concern the stated geometric model and mathematical approximation. They do not establish dynamic loads, stress, spring contact, cutter compensation, dimensional accuracy after machining or fitness of hardware. Synthetic native DXF readback is covered by the backend handoff checks below; real machining has not been verified. The bundled `unresolved.json` is a deliberately tuned numerical-boundary example, not a recommended design.

[MIT license](LICENSE). See [geometry contract](docs/geometry.md) and [local API](docs/api.md).

## Development checks

Run checks with `python3 -m unittest discover -v`. The CI workflow runs the complete suite and an installed-wheel workflow on Python 3.12 and 3.14. The source archive includes the tests, installed smoke check, workflow and model/API docs.

When Node.js 18 or newer is available, the suite also checks frontend result announcements, segment focus, witness navigation and stale export gates. Run those cases directly with `node --test tests/frontend.test.cjs`. These checks run the frontend against a test-only DOM and HTTP substitute. The Python 3.14 CI job also drives the installed workbench in Chrome through failure, inspection, a trial base, fresh checks, profile download and undo. It checks keyboard navigation, reduced motion, page width and tagged axe rules at 320, 390, 768 and 1440 pixels. The `camwright-sizing` artifact retains synthetic screen captures for seven days. Automated checks cannot verify screen-reader speech or establish accessibility compliance.

## Finite design selection and CAD handoff

The installed CLI now supports a complete backend workflow, with no extra runtime
dependencies:

```sh
camwright example --out source.json
camwright explore source.json --base-radii 20,25,30 --roller-radii 4,5,6 --out grid.json
camwright select grid.json --out chosen.json
camwright check chosen.json --summary
camwright export chosen.json --out profile.zip
camwright replay profile.zip
```

The nine cells reject all three 20 mm base candidates. The selected 25 mm base and 4 mm roller give a 29 mm pitch radius, compared with 30 mm initially. This is a minimum within the declared grid. The `22.021` mm trial above is outside that grid. A short `--max-candidates` budget can leave the grid unfinished. Check `minimum_within_grid` separately from the presence of a passing candidate. Use `--base-index` and `--roller-index` to choose another cell. Supplying `--project current.json` to `select` refuses a report from different inputs.

The [recorded synthetic handoff](docs/presentation/README.md) includes independent ezdxf and CadQuery readback. Very small profiles at a coarse tolerance can retain valid CSV/SVG while marking CAD unavailable. See the [API and format contract](docs/api.md).

| CLI exit | Meaning |
| --- | --- |
| 0 | Completed command. Read the geometric status separately, including Fail or Unresolved. |
| 2 | Invalid input, I/O error, existing destination or replay mismatch. |
| 3 | Refusal, unfinished exploration or a CSV/SVG archive with CAD unavailable. |
| 130 | Interruption. Check whether a complete file had already been published. |

### Explore in the workbench

![Recorded Camwright radius grid: nine checked pairs, three Fail and six Pass, with a 29 mm minimum pitch radius at base 25 mm and roller 4 mm](docs/radius-grid-current.png)

*Recorded local nine-pair run with three Fail and six Pass results. On this grid, the 25/4 mm pair gives the 29 mm minimum zero-lift pitch radius within this grid. [Capture and source binding](docs/radius-grid-capture.md).*

The optional **Explore radius pairs** panel uses the same finite-grid checker.
Enter comma-separated fixed-decimal base and roller radii and a candidate budget.
It keeps the current motion cycle, pressure limit and export tolerance. Results
retain Pass, Fail and Unresolved for each checked pair, the checked/total count,
and an explicit unfinished state. A passing incumbent does not establish a
minimum when work remains or any checked pair is unresolved.

**Use first passing pair** or a row's **Use pair** performs a fresh geometric
check, applies only the returned exact project, and leaves the normal editor
ready for **Check geometry**, inspection and export. Editing inputs invalidates
selection from the prior grid. **Save grid JSON** preserves the declared source,
indices, outcomes and limits for the CLI workflow. It is not a trusted Pass
receipt; CLI selection also rechecks.

**Stop calculation** requests cancellation of the matching source's active
server calculation and waits for its response. A cancellation that cannot be
confirmed is not labeled as stopped work. Inputs stay editable while earlier
work finishes; late results and errors cannot replace the newer draft. A hard
deadline can return refusal rather than a partial grid. This is the existing
local worker boundary, not background execution or hardware control.

`camwright --version` and the read-only local `/api/health` identify this source
generation. The health response exposes no project, filesystem path or saved
result. Legacy launcher flags and JSON stdout/exit meanings are preserved.
Saved geometry replay compares every archive member, including implementation
identity, against a fresh current export. Use the matching retained release for
an old archive; version metadata differences are not silently certified as an
identical current result.

CLI inputs must be regular files and are captured once through a nonblocking, byte-bounded descriptor. FIFOs and devices are refused. Output publication never overwrites an existing path. If complete publication succeeds but removal of its owned staging file fails, the command succeeds and writes a structured cleanup warning to stderr identifying the leftover staging path. It does not retry a permission failure.
