# Release notes

## 1.0.2, December 28, 2026

- Adds `MBS.FP`, the MB10S bridge rectifier. With it, 100% of the footprints in JLCPCB's
  Basic parts list as of December 25, 2026 are covered.
- The **OrCAD library...** button on the left is now **OrCAD parts...**, because it opens a
  single `.FP` as well as a library.
- New description: a footprint librarian, viewer and KiCad converter.
- The README explains `.MLB` and `.FP`, and how to add an `.FP` to a library.

## 1.0.1, December 27, 2026

First public release.

- Finds, shows and converts KiCad footprints, from KiCad's own site or a downloaded zip.
- Writes single parts (`.FP`) and whole libraries (`.MLB`) for PCB386+ v203.
- Opens PCB386+ libraries to add, copy, rename, compare, delete and update parts.
- Never touches your own or hand-edited parts in an update.
- Saving over a library asks whether to merge or overwrite, and says first what each would
  do. The old one is kept as `.BAK`.
- Comes with `TOP100.TXT`, a list of 109 parts: the 100 most used, plus the JLCPCB
  Basic parts they missed.

### Tested

- Converted parts and libraries load and work in PCB386+ v203, under DOSBox-X.
- About 12,000 KiCad footprints were converted and read back. About 125,000 pads were
  checked for number, position, size and drill, with no errors.
- Slots and a board-edge cutout were plotted from PCB386+ and measured against KiCad, and
  agree to 0.003 mm.

### Not proven yet

- **Most of the turns in `TOP100.TXT`.** Zero can mean "not known yet". Check the
  placement preview.
- **Every part in KiCad 10.** Most of the bulk testing used an older copy of KiCad's
  library.
- **PCB386+ versions other than v203.** Files from other versions are refused.

### Known limits

- No slotted holes, because PCB386+ has none. They are drawn on the Assembly Drawing layer.
- Rounded pads become square.
- Odd-shaped copper pads, copper areas and curved copper are refused.
