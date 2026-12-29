# kic2orc

**A footprint librarian, viewer and KiCad converter for OrCAD PCB386+**, the DOS board
layout program.

Open your PCB386+ libraries, see every part, and add, copy, rename, compare or delete
them. Bring in any of KiCad's 15,000+ footprints that will convert, straight from KiCad's
own site. Save one part (`.FP`) or a whole library (`.MLB`), and keep the KiCad parts up
to date without touching the ones you drew yourself.

It is one Python file. It runs on Windows and Linux, and should run on a Mac, though that
hasn't been tried. PCB386+ itself is not needed to run it.

![Search](images/search.png)

## Quick start

1. **Install Python** 3.6 or newer from [python.org](https://www.python.org/downloads/).
   Nothing else is needed. On Linux you may also have to install `python3-tk`.
2. **Put `kic2orc.py` and `TOP100.TXT` in a folder** of their own.
3. **Double-click `kic2orc.py`**, or type `python kic2orc.py`. The first start takes a
   moment while it reads KiCad's list of names.
4. Click **Add a list...** and pick `TOP100.TXT`. The 109 parts appear on the right.
5. Click **Save library...** and save it as `TOP100.MLB` where you keep your PCB386+
   libraries.
6. **Restart PCB386+**, because it reads its folders only when it starts. Then add
   `TOP100` to its list of libraries, as you would any other.

That's a working library of the most used parts. To add one of your own choosing, type a
name on the left, such as `to-252`, pick it, give it a short name and click **Add >>**.

## What a converted part looks like

![SOIC8 in PCB386+](images/pcb386.png)

| Layer | Holds |
|---|---|
| Copper, mask, paste | KiCad's pads, at KiCad's size and position |
| Silkscreen | KiCad's outline and pin 1 mark |
| Comment | The space the part takes up |
| Assembly Drawing | Slots and cutouts, if it has any |
| ECO 2 | Where the part came from, and notes |

Read the ECO 2 notes the first time you use a part. They say what was changed or left out.

## The window

| Side | What it is |
|---|---|
| **Left** | Where parts come from: KiCad online, a KiCad zip, or OrCAD parts (an `.MLB` or a single `.FP`). Only read, never changed |
| **Middle** | The picked part. Green is pad 1. The wheel zooms, and dragging moves it |
| **Right** | The library you are working on. **Blue** is new, **red** is your own or edited by hand |

Nothing on disk changes until you click **Save library...**. If a library by that name is
already there, it asks whether to merge or overwrite, and tells you first what each one
would do. The old file is always kept as `.BAK`.

| Button | What it does |
|---|---|
| Turn 90 | Turns the part counterclockwise |
| Apply changes | Keeps a new name, note or turn |
| Compare | Lays two parts over each other |
| Save .FP... | Saves the one part as a file of its own |
| Duplicate... | Copies a part under another name |
| Revert to KiCad | Makes an edited part again from KiCad. The hand edits are lost |
| Show changes | Shows only what the next save will change |
| Save list... | Writes the KiCad parts as a list you can edit and use again |
| Update from KiCad | Makes every KiCad part again. Red parts are left alone |

### Your own libraries

**Open library...** shows any PCB386+ v203 library, including the ones you drew by hand.

![An old library](images/old-library.png)

### `.MLB` and `.FP`

An `.MLB` is a library with many parts, and it's what PCB386+ places parts from. An `.FP`
is one single part, and it has to be put into an `.MLB` before you can use it.

To add an `.FP` to a library:

1. **Open library...** on the right, and open the library it goes in.
2. **OrCAD parts...** on the left, and pick the `.FP`.
3. Click the part, then **Add >>**.
4. **Save library...** over the same file. If it asks, choose **Merge**.
5. Restart PCB386+.

### Compare

Pick one part on the left and one on the right, then click **Compare**. The left one is
orange, the right one is blue, and white is where they agree. **Turn 90** turns the
orange one, for looking only. **Detail** lists the measurements side by side.

![Compare](images/compare.png)

## Editing a part by hand

Every KiCad part has a line like this on ECO 2:

    KEY: 2399  CHANGE IF EDITED BY HAND

If you edit the part in PCB386+, **change one character of the key**. The part then shows
in red, and **Update from KiCad** never touches it. Parts with no key, like the ones you
drew yourself, are protected the same way.

If you don't change the key, kic2orc can't tell, and the next update replaces your edit.

## Parts lists

A list is a text file with one part on each line:

    VERSION  | 10.0.9
    SOIC8    | Package_SO:SOIC-8_3.9x4.9mm_P1.27mm   | 90 | my note
    TO252    | Package_TO_SOT_SMD:TO-252-2           | 90 |

These are your name for it, KiCad's folder and footprint, the turn, and a note for ECO 2.
The turn can be 0, 90, 180 or 270. `VERSION` is the KiCad release to use, and `#` starts a
comment.

The library has the 100 footprints used by the most designers in 1,958 public KiCad
boards on GitHub, plus the ones needed for JLCPCB's Basic parts, 109 in all. **Together
with `MBS.FP`, it covers 100% of the footprints in JLCPCB's Basic parts list as of
December 25, 2026.**

`MBS.FP` is the MB10S bridge rectifier (C2488). It is a separate file because KiCad has no
matching footprint, so it was drawn from the manufacturer's datasheet. Pin 1 is plus, pin
2 is minus, and pins 3 and 4 are AC. [Add it like any other `.FP`](#mlb-and-fp).

### About the turns

Assembly houses each expect a part at a certain angle. The turns in `TOP100.TXT` are for
**JLCPCB**. Nine parts are turned: `SOIC8`, `SOIC14`, `SOIC16`, `SOT23`, `SOT23-5`,
`SOT89`, `SOD123F`, `TO252` and `MINIMELF`. They were worked out from older footprints used on
boards made there. For the rest, **0 means already right, or not known yet**.

**Always look at the placement preview before you order.**

### Pin 1 on two-pin parts

These follow KiCad. Check that your schematic symbols agree.

- **Diodes and LEDs:** pin 1 is the cathode.
- **Polarized capacitors:** pin 1 is plus.

## Drills

A library made here brings its drill sizes with it. A single `.FP` does not, so if its
ECO 2 notes say `DRILL: 0.0394 - MUST BE IN DRILL LIST`, add that size to your PCB386+
drill list.

## Slots and cutouts

PCB386+ has no slotted hole, so slots and cutouts are drawn on the **Assembly Drawing**
layer.

- **Plot that layer into your outline Gerber.** A slot that isn't there won't be cut.
- **Plated slots:** a Gerber can't say that a slot is plated. Add a remark to your order,
  such as "slots with copper on both sides are plated".
- **Parts that sit in a notch at the board edge:** the notch is open on one side. Put the
  part at the edge, and break the board outline there so the two join up.

## What it won't convert

A part is either right, or refused with the reason. It isn't guessed at. Refused parts
include odd-shaped copper pads, copper areas and curved copper. About 1 in 23 of KiCad's
footprints is refused.

Small things are changed and noted on ECO 2: rounded pads become square, and lettering or
fine silkscreen detail may be left out. Drills go to the nearest 0.0001 inch, which is as
fine as PCB386+ goes.

## The command line

    python kic2orc.py                            open the window
    python kic2orc.py -w SMT.MLB                 open the window with a library
    python kic2orc.py -w -l TOP100.TXT           open the window with a list

    python kic2orc.py -l TOP100.TXT -b TOP100    build a list into a library, TOP100.MLB
    python kic2orc.py -l TOP100.TXT              build a list into separate .FP files

    python kic2orc.py -a SMT.MLB TO-252          add one part to a library
    python kic2orc.py -a SMT.MLB -l MORE.TXT     add a list to a library
    python kic2orc.py -u SMT.MLB                 update a library from the same KiCad release
    python kic2orc.py -u SMT.MLB -v 10.0.9       move a library to another release
    python kic2orc.py -x SMT.MLB                 write out a library's parts list

    python kic2orc.py TO-252                     search, pick one, save it as .FP
    python kic2orc.py part.kicad_mod             convert a KiCad file you already have

| Option | |
|---|---|
| `-o DIR` | Put the files in this folder |
| `-v 10.0.9` | Use this KiCad release |
| `-y` | Don't ask, and overwrite what is already there |
| `-n NAME` | Name for a single part |
| `-r 90` | Turn a single part 90, 180 or 270 degrees counterclockwise |
| `-t "text"` | Your own note on ECO 2, for a single part |
| `-h` | Help |

With `-b`, `-y` overwrites the **whole** library, your own parts included. The old one is
kept as `.BAK`. To merge instead, use `-a`. With `-a`, `-y` replaces only KiCad parts of
the same name, never your own or edited ones.

### Without internet

Download KiCad's footprint library as a zip and add its name to any of these:

    python kic2orc.py -w kicad-footprints.zip
    python kic2orc.py -l TOP100.TXT -b TOP100 kicad-footprints.zip

## Before you ask

**My new library isn't in PCB386+.** Restart it. It reads its folders only when it starts.

**A part on my board didn't change after I updated the library.** PCB386+ keeps its own
copy on the board until you delete the part and place it again.

**Will changing footprint names in the schematic update my board?** PCB386+ sees a new
package and rips up the layout. Do that only for boards you haven't laid out yet.

**It says a library can't be written.** It may be open in PCB386+. Close it there first.

**Where are my settings?** In `KIC2ORC.INI`, which holds the last two folders you used.
You can delete it at any time.

## Credits and license

Written by Michael A. Solis and Claude (Anthropic).

**The program** is Copyright (C) 2026 Michael A. Solis, GPL-2.0-or-later. See
`COPYING.TXT`. It comes with no warranty.

**The footprints** belong to the
[KiCad library](https://gitlab.com/kicad/libraries/kicad-footprints), by the KiCad Library
Team and its contributors, under CC-BY-SA 4.0 with an exception for use in designs. Boards
you design with them need no credit. If you pass on a library made here, keep
`KICADLIC.TXT` with it. KiCad does not endorse this program.

`MBS.FP` is not from KiCad. It was drawn for this project.

OrCAD is a trademark of its owner. This project is not connected with it.
