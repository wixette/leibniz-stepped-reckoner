# UI design

The principles the simulator's page is laid out by, and why. Where a control ends up, and what it looks like, is the code's business. This document holds the rules that decide those things, so that the next change can follow them, or argue with them in the open.

**If a change needs to break a principle, change the principle here first, with its reason.** Decisions are recorded in [Part 3](#part-3--decisions) as U1, U2 and so on, each with what it supersedes and the alternatives rejected, and the code cites them by number.

## Part 1 — Principles

### P1 — The machine is the one primary surface

It is always on screen. Nothing covers it, and nothing pushes it out of view.

*Why:* the machine's windows, dials and wheels *are* its state. Every other view (a cut-away, a lesson, a readout) is read against them.

### P2 — A control has one home

If a control is wanted somewhere else, move it, or make both places visible at once. Don't make a second copy.

*Not copies:* operating a part by clicking it in 3D, and the control that does the same thing. They are two ways to the same operation, and follow the same rules.

### P3 — Tools in one dock, one at a time

The tutorial, the lessons and the references share one dock beside or under the machine. The reader chooses which one it shows, and whether it is open.

### P4 — Occasional actions go in menus and dialogs

Space that is always there is for things that change while you watch. Things done once a session (a language, About) go in the top bar.

### P5 — Each surface keeps its voice

The machine's own markings (the digits on its wheels and dials) stay as on the machine, and are not translated. The instrument around it (top bar, dock, labels, status line) is translated.

### P6 — Unavailable is grayed and explained, never hidden

A control that cannot be used right now stays where it is, grayed, and when used it answers in the status line with the reason: the crank is locked while the machine is taken apart; a lesson step asks for something else; the pin is on the stop.

### P7 — One status line, always visible

It says what just happened, and why something is grayed.

### P8 — A link is a public contract

A link that opens the simulator in a state (a lesson step, numbers on the machine, a language) ends up in worksheets nobody edits again. Once the format is released, fields may be added, but an existing field is never renamed, dropped or read differently. The format lives in one module with nothing of the page in it, and its own test pins it down.

### P9 — A phone gets the same app

Same regions, same order, every feature. Nothing depends on hover or on a precise drag: a single tap does what a click does. A laptop or Chromebook is the main target (U1); a phone must be good enough to do every lesson.

### P10 — One component for each kind of thing

Menu, dialog, icon button, tab, card, chip: each kind of control is one component, used the same way everywhere. They follow Material Design 3 (states, shapes, elevation, motion), in our own colors.

Also:
- **Icons are Material Symbols, inline SVG.** No icon fonts, and no fonts or scripts from a CDN: the page must not need any network but its own site (school networks block a lot). Fonts and icons are vendored like three.js (`pnpm vendor`).
- **Every icon button has a tooltip and a screen-reader name**, both translated.
- **Keyboard first-class:** every control is reachable with Tab, has a visible focus ring, and the dock's tabs follow the WAI-ARIA tabs pattern. The 3D view itself takes the focus: arrows turn it, + and − zoom (U24).
- **Motion is short and optional:** camera flights and panel transitions honor `prefers-reduced-motion`.

## Part 2 — The layout

```
┌ [logo] Stepped Reckoner [🎓 The carry · 3/8│✕ Free play]   [dock] [文A EN ▾] [ⓘ] ┐  top bar
├─────────────────────────────────────────────────────┬────────────────────────────┤
│ RESULT 0 000 000 010 000  TURNS 1   [⌂][🎥 Carry ▾] ┃ Get started│Lessons│Refs   │  dock tabs
│                                                     ┃ ┌────────────────────────┐ │
│                THE MACHINE (3D stage)               ┃ │ Lesson 2 · The carry   │ │
│                                                     ┃ │ ●●●○○○○○  step 3 of 8  │ │
│                                                     ┃ │ Behind each result...  │ │
│                                                     ┃ │ ▸ Your turn  [Number]  │ │  task line (U18)
│ ╭[00000001] [↺ + │ ↻ −] [‹‹ 0 ››] [|←│Pin – ▾│→|] ⟳ ╮ ┃ └────────────────────────┘ │  toolbar (U18)
├─────────────────────────────────────────────────────┴────────────────────────────┤
│ The ribs added 1 to the units: 9 → 0, and the carry is stored.                   │  status bar
└──────────────────────────────────────────────────────────────────────────────────┘
  ┃ = the dock's edge, its resize handle (U17)
```

On a narrow (under 900 px) or portrait window the same regions stack: top bar, stage (with its toolbar), dock, status bar. The dock then takes the lower part and scrolls; its top edge carries a grab pill to resize it (U17).

## Part 3 — Decisions

### U1 — Desktop first: the dock on the right of a wide window, below on a narrow one

The page is a fixed frame: top bar, stage (with the machine's toolbar floating at its bottom, U18), dock, status bar; the page itself never scrolls. On a wide (landscape, 900 px or more) window the dock sits to the right of the stage, 340–440 px wide by default and resizable by its edge (U17), and can be closed from the top bar; the stage takes the rest. On a narrow or portrait window the dock goes below the stage. Either way the stage keeps a shape not far from square, which suits a 3D view that also flies to close-ups.

*Why on the right, unlike the [8800 simulator](https://github.com/wixette/8800-simulator) (dock below):* the 8800's panel is a flat 2.24 : 1 picture, so the room it leaves is underneath. Our machine, seen whole, is about 2.3 : 1, so its size on a wide screen is limited by the stage's *height*. A dock below takes height: on a 1366 × 768 Chromebook it leaves the machine about 620 px wide, against about 900 px with the dock on the right (and about 1,070 against 1,400 px on a 1920 × 1080 screen). The close-up views (drum, carry, Magna Rota) are nearly square subjects, and lesson text reads better in a column than in a wide strip. *Rejected:* dock below on wide screens (letterboxes the 3D view); a floating lesson card over the stage (breaks P1).

### U2 — Free play is the home; the tutorial and lessons are modes over it

Opening the page gives a working machine at once: every control enabled, nothing to choose first. The dock opens on *Get started* the first time (and on the reader's last tab after that), inviting the tutorial without blocking the machine.

Starting the tutorial or a lesson enters **course mode**: the step player takes the dock, the machine toolbar grays the controls the current step does not use (P6, the status line says why), and the top bar shows where you are (U27). Leaving (the top bar's ✕ Free play, the lesson's ✕, Finish, or opening another lesson) returns to free play with the machine as it is; a lesson left unfinished can be resumed at its step.

### U3 — Three dock tabs: Get started, Lessons, References

- **Get started**: the tutorial in three short chapters: *What is it?* (the machine's story, with historical pictures), *What's inside?* (a tour of the parts in 3D, taking it apart), *Your first sum* (2 + 3, done by the reader).
- **Lessons**: a path of eight lessons, each building on the one before (U6), with progress check marks remembered in the browser.
- **References**: where to see the machine and read more, grouped, each link with one line on why it is worth a click. It opens with a short text on the original and its replicas, and which of them the model follows (decision 0002). It ends with the credits, which About's *References* button opens.

Free play has no tab: its controls are the machine toolbar, under the machine (P2).

### U4 — The machine's toolbar and the stage's own tools

- **Machine toolbar** (floating at the stage's bottom, centered under the machine, U18): the number on the setting knobs, turn forward (+) and back (−) as one pair, carriage left and right with its place as another, boxed and named like the number box (U21), the revolution counter's pin (a dropdown box, U22) with a run to the stop on each side, backward and forward (U23), how the carry levers act (a dropdown box, U30), reset (U20), and the machine's sound on or off (U29). Icon plus short label where there is room, icons with tooltips where there is not (U18).
- **Readouts** sit on the stage's top edge: the result as on the machine, grouped in threes; the turns the revolution counter has counted (red when backward); the carriage's place.
- **View controls** float at the stage's top right (U15): a Reset view button (⌂), a − / + zoom pair (U24) and the Views menu, whose button names the view on show. The menu holds the nine views (two of them inside views, U11, and Taken apart) and three switches, Show the frame (U32), Color by part (U31) and Slow motion (U33). Opening the front, fading and taking apart follow the view (U14, U15). They change how the machine is *shown*, not its state, so they stay enabled in a lesson, except where a step depends on them.

### U5 — A dark Material 3 theme for a classroom: blue, with one color per meaning

A dark scheme (the 8800's family): the 3D stage reads better on dark, and the brass and oak of the machine are the brightest, warmest things on screen. The interface around them is cool blue on blue-gray neutrals. Blue is the complement of the machine's gold, so the machine stands out from its frame instead of being echoed by it, and blue with amber highlights is the palette of science and school, not of luxury.

The first version used a brass-gold primary on warm neutrals to match the machine. It looked cohesive, but it read as luxury rather than as a classroom tool. The machine also blended into its own frame, and "your turn" was the same gold as everything else, so it did not stand out. A side-by-side trial of the two palettes settled it.

**Since 1.6.0 the palette is the 8800 simulator's** (the owner, 2026-12-03: the 8800 simulator is the reference for the UI controls): neutral grays, and amber for what is active, selected or to be pressed. The blue primary on blue-gray neutrals described above is gone; blue is left only for links. The 3D stage's backdrop is a neutral gray too, as the 8800's is. The earlier worry that "your turn" would not stand out from an amber primary is met by its form, not its hue: the asked-for control alone glows (a halo around it), and the task line is a filled amber band; a selected tab or a filled button has no halo.

| Color | Means | Where |
|---|---|---|
| Amber (primary) | Active, selected, to be pressed | Filled buttons (Start, Next), the selected tab and its bar, the focus ring, a field being edited, the dock's edge under the pointer and while it is dragged, the lesson's progress and current step, a lesson under way in another tab (dot), the course chip, check marks in menus, the result readout, the stage's frame in a lesson |
| Amber glow (attention) | Your turn | The halo on the control a step asks for, the task line's "Your turn", and in 3D the glow on the parts a step points at (the same hue) |
| Gray (secondary) | The machine's controls | The tonal buttons: + and −, the carriage's arrows, Run to stop and Run back to stop |
| Blue (link) | A link | Links in the panels and the About dialog |
| Green (success) | Done | The task line's "Done", a finished lesson's badge, the tutorial's *Completed* beside its button, the lesson-done icon |
| Red (error) | Something was refused | A refused control's reason in the status line |
| The machine's red | Counting backward | The turns readout when the crank turns back, as the counter's red digits do |

- **The dock has three surface levels,** so its parts do not blur together in the dark: the tab bar is a raised band with a divider under it, the body is the darkest well the content sits in, and cards (a step, a lesson, Get started's welcome) are raised above it with a fine edge. Before, the tab bar, the body and the space around the content shared one color, and only the cards differed, and only slightly.
- **Hover and press are visible:** a control lightens by 14% under the pointer and 22% when pressed (Material's 8% and 12% barely showed on the blue-gray buttons). A dropdown box also lightens its fill on hover.
- **Contrast:** every text color on its background reaches at least 7:1 (WCAG AAA). The outlines of the setting boxes reach 5.4:1 against the toolbar.
- Type is Roboto Flex (Latin, Latin Extended, Greek, Cyrillic; CJK falls back to the system's Noto/PingFang/Hiragino/Malgun), with tabular figures for every number.

*Rejected:* a light theme for now (the 3D stage reads better on dark; open question); several themes to choose from (one well-made theme is enough for the first release).

### U6 — The learning path

1. **Adding: the stepped drum** — one digit, then whole numbers at once.
2. **The carry: 9999 + 1** — stored, then passed on, in one turn (the ripple carry, the page's default: a modern pair of carry parts of our design, design/v1.3-notes.md).
3. **Carries that wait: the original** — 9999 + 1 again as on the original in Hannover, whose levers all act at once: 9900, then two idle turns with 0, the learner turning them; ends with the toolbar's *Carry* box. (Split from lesson 2 in 1.2.0, which had grown to 15 steps that cannot be skipped.)
4. **Subtracting: turn the other way** — 1000 − 1, borrowing as the mirror of carrying.
5. **The carriage: places and × 10** — shifting multiplies the step by 10.
6. **The revolution counter: stop or count** — the pin as a stop after n turns (black adding, red subtracting) and as a count from the hole beside the stop (red 0 adding, black 0 subtracting), the reader setting it each time. (Added in 1.6.0, the owner: the counter's two circles and two jobs had been left to the multiplying and dividing lessons, which used one case each; the subtracting lesson's counter step, a still ring, is gone.)
7. **Multiplying: 1709 × 365** — with the revolution counter's pin, in 14 turns.
8. **Dividing: 623785 ÷ 1709** — subtracting until it goes below zero.

Every lesson opens with what you will learn, has a task the reader does at least every few steps, and ends with a one-line recap and a *Next lesson* button. A task names the control to use, and that control is the only one not grayed.

### U7 — Ten languages, one file each

The locales of the 8800 simulator: English, Español, Français, Deutsch, Italiano, Português (Brasil), 简体中文, 繁體中文, 日本語, 한국어. Each is one module (`js/l10n/<locale>.js`) holding every string of the page, the tutorial, the lessons and the part names, keyed alike; English is the reference and the fallback. A test checks that every locale has every key and keeps every `{placeholder}`. The language comes from `?lang=`, then the reader's last choice, then the browser's languages; the menu lists each language in its own name.

### U8 — The top bar: logo, title, the mode, and three icons

Logo and title on the left; on the right the dock toggle, the language menu and About. About is a dialog with a title band (its name, and an ✕ to close it, as a dialog's title bar has; Escape and a click on the dimmed backdrop close it too): logo, version, one line on what the simulator is, the link to the source and the licenses one per line, then two buttons: *References* and *Close*. It is kept short, as in the 8800 simulator: the credits (how the model was made, the sources, photographers and libraries) are at the end of the References tab, and *References* closes About and opens that tab at them. The developer pages are for developers and are not linked from the app (the README names them). It is the app's only dialog; another would take the same band.

### U9 — The 3D stage behaves like a 3D viewer

Orbit by dragging, pan with the right button or two fingers, zoom with the wheel or a pinch, damped and limited so the machine cannot be lost; *Reset view* always brings it back, framed by U10. Hovering a part shows its name and live value; a part that can be operated shows a pointer cursor and what a click will do. The model loads with a progress indicator on the stage; until then the toolbar is grayed with the reason in the status line.

### U10 — Each view fits its parts into the stage's free area

The readouts and the view controls on the stage's top edge float over the canvas. Every camera view frames its parts (the whole machine, or the parts of a close-up) in the **free area** below that band, by two rules:

1. **Nothing covers the machine.** The fit uses the free area, not the whole canvas, so no readout, tool or the dock (which sits beside or under the canvas) ever hides part of it. The camera's center is moved to the free area's center (a view offset), so the machine sits in the middle of what is free, and orbiting pivots around it.
2. **Contain at 90%.** The parts are as large as they can be while all of them show: they fill 90% of whichever side of the free area runs out first. In a wide, flat stage that is the height; in a laptop's stage beside the dock, in a portrait or a phone's stage, usually the width or the height, whichever the machine's 2.3 : 1 silhouette meets first.

The camera keeps each view's direction; the fit moves it only nearer or farther and sideways, measured on the corners of each part's own bounding box as the camera sees them. Not a bounding sphere, which would leave them smaller; and not one box around all the parts, whose far corners, seen at an angle, reach well beyond parts that do not fill a box (taken apart, the machine spreads into an L and came out at 68% and 9% off-center). Acceptance check A3-14 measures every view on the parts' own geometry: about 90% of the limiting side, centered. The whole machine is fitted with its case whether the case is shown or not, so hiding the case does not move the camera; taken apart, it is fitted at its taken-apart size.

**Resizing refits; the reader's camera is the reader's.** While the camera is in a view the page chose (on load, from the Views menu, Reset view or a lesson step), a change of the stage's size (the window, the dock opened or closed, a phone turned) or taking the machine apart refits it at once. Once the reader turns, moves or zooms the camera, it stays where they put it until they choose a view or Reset view. Code: `js/scene/framing.js`, tested in `tests/scene/framing.test.js`.

*Supersedes* the fixed views of M3 (a bounding sphere fitted once to the camera's narrower angle, which ignored the bands and let the machine run off a narrow stage and look small in a flat one). *Rejected:* fitting the shorter side of the stage at 90% (on a 1.9 : 1 laptop stage the 2.3 : 1 machine would then overflow the width); filling 90% of the whole canvas (the readouts and tools would cover the machine's ends).

### U11 — The drum and carry views are inside views; the machine keeps working

*Since 1.3.0 the machine has no oak case: in U11 to U15, "the case" is what the* Show the frame *switch hides (U32): the board with the feet and blocks, the carriage's top, and the frame's and the carriage's structure.*

The stepped drum and the carry sit inside the case and behind the carriage's front, so a camera view alone would show the case. These two views are **inside views**, in free play and in a lesson alike (U13): besides flying the camera they hide the case, open the carriage front, highlight their parts (the units drum, its rack and its result wheel; the first four carry stores, result wheels and carry levers) and fade everything else, as a lesson step does. The Case chip shows the case is off and can put it back; the status line says it is an inside view.

- **The machine works as usual.** An inside view changes how parts are drawn, not where they are, so every control stays enabled: watching the drum turn and the carry pass on is what the views are for. This is the difference from *Take apart*, which moves parts out of their working places and therefore locks the crank and the knobs.
- **Faded parts are context, not obstacles:** clicks and hover labels pass through them, so a drum or a wheel can be pointed at and clicked through a faded frame.
- **It ends when the reader chooses another view or Reset view:** the front closes, fading stops and the case goes back to how it was. If the reader switched the case themselves meanwhile, it is theirs and is left as they set it. Turning or zooming the camera does not end it; starting the tutorial or a lesson does, and the step's presentation takes over.

*Rejected:* locking the controls in an inside view (it would hide the very motion it exists to show); a clipping plane through the case and carriage (clearer, but it belongs to the 3D quality work; it would follow the same rules).

### U12 — Fading keeps what the step asks you to see, digits included

Fading (in an inside view, U13, U14) fades everything except what the step or view is about. A step names the parts it highlights, but the model splits some parts from the digits you read on them, so fading "everything not highlighted" faded the digits too (the windows' plate stayed, the 16 result digits behind it faded). Fading therefore keeps three things:

- **The highlighted parts.** They glow, in any view.
- **Their readouts,** kept as they are, without the glow: the result wheels behind the windows, the dial around each knob, and the revolution counter's plate, whose numbers the pin points at. This is one table in the scene code, so every step, every inside view and every later lesson gets it.
- **The step's context:** parts the text needs to be seen working but does not single out. The carry lever step keeps the stores and wheels it acts on, and the carry store step keeps the wheels they sit behind.

Acceptance check A3-12 holds every step and every inside view to this.

### U13 — A step names its subject and its view; the view clears the way

Three things used to be mixed up under "focus". They are separate:

1. **The subject:** the parts the step is about. A step names them (`highlight`), and they glow.
2. **The camera:** where we look from. A step names a view, and the view frames its subject (U10).
3. **Clearing the way:** hiding the case, opening the carriage front and fading the other parts. This only matters when the subject sits inside the machine, where the camera alone would show the case.

Clearing the way follows from the view, not from the step. The drum and carry views are the **inside views**: their subject is inside. They hide the case, open the front and fade the others, both in free play (U11) and in a lesson. Every other view shows the machine closed, with nothing faded. The view decides rather than the part, because the same part can be outside from one view and inside from another. The result wheels' digits show through the windows from the register view, with nothing faded; their gears need the drum view.

- **Steps no longer set the case, the front or fading.** They name the subject and the view (and when the machine is taken apart, and the labels), and the rest follows. No step's case, front or fading carries over from an earlier one. Of the 64 steps then, every one with the case hidden was already in the drum or carry view, so the case comes out as before. Fading now comes on in all of them, where some had it off: Add 6, Carry 3–5 and 8, and Subtract 3.
- **The Views menu works the same in a lesson as in free play.** Choosing the drum or carry view during a step makes it an inside view: it fades around the step's subject if the step uses that view, or else around the view's own parts. Choosing another view ends it and puts the tools back, also when the step itself was in an inside view, so the machine closes again. *Reset view* in a lesson goes back to the step's own view and presentation; in free play it goes to the overview.
- **Show the frame (formerly Show case) stays a manual override,** in any step or view. The next step, Reset view, or an inside view sets it again. The front and fading have no switches any more (U14).
- **Acceptance check A3-13** holds lessons to this. A step that highlights a part inside the case must use an inside view (unless the machine is taken apart), an inside view must have a subject, and every step's case, front and fading follow its view.

*Rejected:* deciding by part ("every internal part fades the rest"). Parts like the result wheels are both outside and inside, and the camera is what decides whether something is in the way.

### U14 — Only the case and taking apart are chips; the view does the rest

Once the view decides the case, the front and fading (U13), the Open front and Fade others chips only undid or redid what the view had already got right. Each one could also leave the page out of step with its view. Both are gone, and the stage tools are **Case** and **Take apart**, beside the Views menu and Reset view. (U15 then moves both into the Views menu.)

- **The front is open, and the other parts are faded, exactly while an inside view is on**, whether a step or the Views menu set it. Another view or Reset view ends it. Orbiting does not.
- **Case stays.** It isn't tied to a subject: in free play it lets the reader look at the whole mechanism working, for example the overview with the case off. In an inside view it puts the case back as a faded shell, if the reader wants it.
- **Take apart stays.** It moves parts rather than hiding them, and it locks the controls (U11).
- **What is lost:** seeing an inside view's subject unfaded among solid parts, or fading around a subject in an outside view. Orbiting a faded view shows where the subject sits. Outside views' subjects are in plain sight, and their glow is enough.
- **Nothing shows the inside view as a pressed chip any more,** so the status line still announces it, and the open machine shows it.

*Rejected:* dropping the Case chip as well (it is the one way to see the whole mechanism at once, outside the inside views).

### U15 — One view menu at the top right: the views, a case switch, and Reset

Taking apart is a way of looking at the machine, like the close-ups: it has its own best camera, and it never combines well with the other views (taken apart *and* faded would be a mess). So it is a view, **Taken apart**, and the view controls gather in one place at the stage's top right, where Blender and Unity put theirs:

```
[⌂] [🎥 Stepped drum ▾]       ⌂ = Reset view
      Whole machine
      Taken apart
      ─────────────
      Result
      Setting knobs
      Magna Rota
      Counter
      ── INSIDE ───
      Stepped drum
      Carry
      ─────────────
      ☑ Show the frame
      ☐ Colour by part
      ☐ Slow motion
```

(As of 1.3.0: the Counter view and the Slow motion switch were added later, U33.)

- **The button names the view on show** (the current one is checked in the menu), since no pressed chip shows the state any more. On a phone it shrinks to its icons.
- **Taken apart flies to its own framing** (U10, fitted to the parts in their taken-apart places) while the parts move out, so it always shows from a good angle, whatever the reader did to the camera. It locks the crank and the knobs (P6); the status line says to choose another view to put the machine back together. Any other view puts it together. In a lesson the step names `view: "apart"`, so steps now name only a subject and a view; it is refused while the machine is moving.
- **Show the frame (formerly Show case) is a switch, not a view:** a checkbox after the views, with Color by part and Slow motion. It is the reader's override (U13, U14).
- **Reset view (⌂) is a separate button, because it means something else than Whole machine.** Whole machine is a place. Reset means "back to where I should be": in free play the whole machine with the case on, in a lesson the step's own view and presentation. It is one click, since undoing a bad orbit is the most common camera action.
- **The bottom tool row is gone,** so only the top band limits the free area, and every view frames the machine a little larger (U10).
- **The view stays when a course ends:** closing or finishing a lesson keeps the view on show, as free play shows it.

*Rejected:* keeping Case and Take apart as chips (two controls for what the menu already says); folding Reset into Whole machine (in a lesson they differ).

### U16 — The cranks turn either way: drag them round, or Shift-click

A click on the main crank turned it forward, and a click on the end crank shifted the carriage left. The other ways were only in the toolbar, and the one-way crank taught the wrong thing: on the real machine, the way you turn the crank is what decides between adding and subtracting.

- **Drag a crank round its axle.** Pressing on a crank grabs it, rather than turning the camera, and dragging it about 30° round one way (and at least 10 pixels) commits one full turn that way. Forward adds and backward subtracts. For the end crank, the two ways shift the carriage left and right. One drag makes one turn; the next turn needs a new drag. The turn then plays as from the toolbar, so a crank is never left half-turned in the middle of a carry.
- **How the angle is read:** the grabbed point moves on a circle round the axle. The pointer's ray meets that circle's plane, and the angle it sweeps there, signed by the crank's axis, is how far the crank has been turned. That works from any view in which the plane is not seen exactly edge-on. Forward is the way the rig turns the crank as the machine adds, or as the carriage goes left.
- **A click keeps its quick action** (forward, or left), and **Shift-click** goes the other way. The hover hint says all three, and changes as Shift is pressed. The cursor shows a hand over a crank, and a closed hand while it is held. The Get started panel names the drag too, since a touch screen has no hover.
- **The same rules as the toolbar:** a drag or Shift-click resolves to the same operation as Add, Subtract or the carriage arrows, so locks and lesson rules apply. A crank that cannot turn either way now is not grabbed, and the drag turns the camera instead. A drag the way a lesson step does not allow, or against a carriage end or a full carry store, is refused, and the status line says why.
- **Acceptance checks:** A3-11 clicks and Shift-clicks both cranks on the model. A3-15 turns each crank 40° each way with the rig, from two views, and checks that the drag reads the same angle and sign.

*Rejected:* ↻ and ↺ buttons beside the crank (controls floating in the scene, against U14 and U15); following the pointer turn by turn (a part-turn would stop in the middle of a carry); Shift-click alone (invisible, and impossible on a touch screen).

### U17 — The dock resizes by its own edge

The dock had a fixed size, so the reader could not give the machine more room, or the lesson text more. Now the dock's own edge is a resize handle: its left edge while it stands beside the machine, its top edge while it lies below.

- **Below the machine it is a grab pill on the dock's top border,** like a phone's bottom sheet. The machine area above it is one block (the 3D view with its toolbar, U18), so the handle separates two regions, not a control from what it controls. Beside the machine the pill shows on hover and focus.
- **Drag it, or move it with the arrow keys** (Shift for bigger steps; Home and End for the smallest and largest). Double-click or Enter returns the default size.
- **The size is remembered for each layout,** beside and below, and clamped to the window as it changes. The dock keeps at least 300 px beside or 160 px below; the machine area keeps at least 360 px wide or 220 px tall.
- **Dragged well past its smallest size** (by 60 px), the dock closes, as with the top bar's dock button. Its remembered size is kept for when it opens again.
- **The 3D view refits as the dock moves** (U10).
- It is a focusable separator (WAI-ARIA window splitter) that reports its size. Its tooltip says how to use it.

### U18 — The toolbar floats under the machine, and the lesson brings its control

With the dock on the right, the toolbar ran the full width under the stage, left-aligned, at the window's bottom-left corner: far from the machine, centered above it, and from the lesson text in the dock.

- **The toolbar floats at the stage's bottom, centered under the machine,** as a compact bar like the view controls at the top right. It sits where the reader is already looking, and the 3D view gets the full height. The framing (U10) keeps the machine clear of it, and refits when the bar re-wraps (a longer language, a narrower stage). It wraps to two rows when the stage is narrow, and shows icons with tooltips on a phone.
- **A step's task line shows the controls it asks for,** for example "Your turn [↺ Add]". Each button works the toolbar's own control, so the same locks, lesson rules and reasons apply (P6). It is grayed when that control is, and the toolbar still makes the asked-for control glow. In a lesson, the moment the reader most often hunts for a control, their eyes can stay in the dock. The number box is a button that puts the cursor in the toolbar's number field.

*Rejected:* the controls in the top band beside the readouts (it would crowd the band that holds the numbers and the camera: top is state and camera, bottom is acting); the controls inside the dock (in free play the dock may be closed).

### U19 — The number box sets the knobs as you type

The number typed into the box under the machine reached the knobs only on Enter, Tab or leaving the box: a hidden step, and on a phone, where there is no Tab and Enter is a keyboard key labeled "Return", not an obvious one.

- **The knobs follow every keystroke.** Typing 3 turns the units knob to 3, typing 30 brings the tens knob in. It is direct manipulation, like the machine itself, and the same as the other way round: clicking a knob updates the box at once.
- **The status line waits** about 0.6 s after the last keystroke before it says "Knobs set to 30" (and, in a lesson, whether the step is done), so it does not change with each digit, and a screen reader does not read each one out. Enter, Tab or leaving the box says it at once.
- **Lesson tasks** check the machine as it is, so the digits on the way to the number asked for are not mistakes: a "set 20" task is done when the box reads 20.
- **On a phone** the keyboard is numeric, and its Enter key reads "Done" (`enterkeyhint`) and puts the keyboard away. On a computer Enter selects the number for the next one.
- **Unchanged:** non-digits are dropped, at most 8 digits (one per knob), an empty box sets 0, and while the machine turns, or when a step does not use the knobs, typing is refused with the reason (P6).

*Rejected:* a Set button beside the box (one more step, and a button next to Add and Subtract suggests that setting the knobs calculates something).

### U20 — The crank's two buttons: its turning icons with + and −, an equal pair

The buttons were labeled Add and Subtract, and Add was filled (the main action, in Material) while Subtract was tonal, so they looked like one active and one inactive button, which they are not. The words were also long in some languages ("Addieren / Subtrahieren", "Additionner / Soustraire").

- **The labels are the crank's turning icon and the sign of what the turn does,** ↺ + and ↻ −: adding turns the crank counterclockwise seen from the front, as the model does. The signs are the same in every language, so the buttons are equally short in all ten. The icons keep them from reading as "make the number bigger or smaller": they say "turn forward: add", as the machine does (U16). The words stay in the tooltip and the accessible name ("Turn the crank forward once: adds the number on the knobs"). The minus is the true minus sign (−), larger than the body text.
- **They are one joined pair, alike:** one crank, two ways. The carriage's left and right arrows are a joined pair too, with its place between them.
- **The toolbar is consistent:** every machine operation is a tonal button. None looks like the default or the active one; in a lesson the step's own control is marked by the glow and its task-line button (U18). Reset, which clears the machine, is the one quiet text button, at the end of the operations (only the sound switch follows it, U29).
- **The texts that named the buttons say "press +" or "press −"** (in the tutorial and the subtraction lesson, and in Get started), and the task line shows the same ↺ + and ↻ −.

*Rejected:* "Add" and "Sub" (only shortens English; "Sub" means nothing, or something else, in most of our languages); signs without the crank icons (a bare − reads as "smaller" or "remove").

### U21 — The carriage control is boxed and named like the number box, and counts whole places

Its name, "Carriage", was loose text in a third size, smaller than the toolbar's other labels, and it disappeared on a narrower stage, leaving its arrows unnamed. While the carriage moved, its place read 1.2, 1.3, 1.4…, which means nothing to the reader: the carriage works only at a whole place.

- **The place is a value in an outlined box, like the number box and the pin's hole,** with "Carriage" on its border in the same caption style. The left and right arrows are joined to the box's two edges, at the box's full height and with one outer corner shape, as Run to stop is joined to the pin's box (U23). (A first version put smaller buttons inside the box; their corners clashed with the box's, and they stood lower than every other control.) A border label takes no width, so it stays at every size. The boxes read as a set: what is set on the knobs, where the carriage stands, and the pin's hole.
- **Only whole places are shown,** in the toolbar and in the Carriage readout. The number is the last place the carriage has reached: a one-place shift changes it when the carriage arrives, and a longer move (clicking a result wheel) counts up or down place by place as the carriage passes them, like an odometer. The moving carriage in the 3D view shows the motion itself.

### U22 — The pin is a dropdown box: what is set is a box, what is done is a button

The pin control was a tonal button with a circled-dot icon (meant as "a pin in a hole", read as a radio or a record button) and no sign that it opens a list, although it does: the pin out, or a hole.

- **It is an outlined dropdown, boxed and named like the number box and the carriage (U21):** "Pin" on its border, the hole inside ("–" when the pin is out), and a ▾. The dot icon is gone. Its border lights while its menu is open.
- **One rule for the toolbar:** what the reader *sets* is a box with its name on the border (the number on the knobs, the carriage's place, the pin's hole); what they *do* is a button (+ and −, run to stop, reset). The pin box and Run to stop stay side by side: one sets the stop, the other runs to it.
- **Its menu** lists "Out", then which numbers to count by, *Adding (black)* or *Subtracting (red)*, then the holes 0 to 9 under a "Hole" heading, numbered in that circle, with the current one checked. Since 1.3.0 the pin sits in the revolution counter's ring, whose every hole has a black number (adding: the crank stops after that many forward turns) and a red one, 9 minus it (turning back: after that many backward turns). Choosing the other circle with the pin in moves it to the same number there. The box shows the number, red when set by the red circle. Its accessible name says the setting ("Pin at black 5.", "Pin at red 3.", "Pin: out"), and its tooltip what the pin does.

### U23 — Run to stop is an icon, joined to the pin's box (and Run back to stop, since 1.3.0)

Run to stop showed ⏩ and its words. The icon read as a video's fast-forward, and the words took room for a control that does something only once a pin is in.

- **It is icon only, with →| (an arrow running into a bar): turn until the stop.** Since 1.3.0 a second button, |← on the box's other side, runs the crank backward to the stop, for the red numbers (subtracting a number of times, as dividing does).
- **It is joined to the pin's box, like a split button:** the box sets the stop, the button runs the crank to it. On its own an icon is a guess; attached to "Pin" its meaning comes from the box. It is grayed when the box shows "–", or while the pin is on the stop, and says why when pressed (P6).
- **Its name stays** in the tooltip and the accessible name ("Turn the crank forward until the pin reaches the stop"), and the lesson task line still shows it with its words (U18).
- **Reset keeps its word where there is room** (it drops to its icon on a narrow stage). Its ⟳ is easily taken for the view's Reset (⌂), and it clears the machine, so the word guards against a slip.

### U24 — The 3D view by keyboard, and zoom buttons

The wheel, a trackpad's pinch and a touch screen's pinch zoom the 3D view, within a nearest and a farthest distance. Two gaps remained. The 3D view could not be used by keyboard at all, the one exception to "every control reachable with Tab". And classroom boards and projector touch screens often pass neither a wheel nor a pinch through, while some readers never find the pinch.

- **The 3D view takes the keyboard's focus** (Tab reaches it; its ring sits just inside the stage). While it has the focus:
  - the arrow keys turn it, each as dragging that way does (8° a press; up and down within the same limits as the mouse, never from underneath);
  - Shift and the arrow keys move it;
  - + and − zoom (also = and the underscore, so no Shift is needed);
  - Home resets the view, as ⌂ does.

  Each press is a short animated step. Keys act only while the 3D view has the focus, so typing a number is never affected, and the browser's own Ctrl/⌘ shortcuts pass through. Its accessible name lists the keys, and the Get started panel names them too (Home aside: ⌂ is beside the zoom buttons).
- **A joined zoom-out / zoom-in pair** (magnifying glasses with − and +, the usual zoom icons, not bare signs that could be read as the crank's + and −, U20) sits in the view controls at the top right, between ⌂ and the Views menu. Each press zooms by a factor of 1.25 toward the orbit's center, in a short flight. A button grays at its limit; the limits are checked as the camera moves, whatever moved it.
- **A step by key or button is the reader's camera,** like a drag (U10): a resize no longer refits the view, and Reset view brings it back.

*Rejected:* double-click or double-tap to zoom (a click on the machine already works its knobs and crank, so a double-click would turn a knob twice).

### U25 — A wide dock lays its tabs out in a row

The dock's three tabs stack each icon above its label. That suits a narrow dock beside the machine, but a wide dock has room to spare across and is short of height, especially below the machine, where a thinner tab bar leaves more room for the lesson.

- **When the dock is about 480 px or wider, each tab's icon sits beside its label,** and the tab bar is 42 px tall instead of 60. Narrower, the tabs stack as before.
- **It goes by the dock's own width,** not by where the dock is: a dock dragged wide beside the machine (U17) gets the row too, and a phone's dock below the machine (about 375 px) keeps the stacked tabs. In practice the row appears below the machine from tablets up, and beside it once the dock is widened.
- **On a phone (under 600 px wide) the tabs show their icons alone,** in a bar about 40 px tall, and the dock starts at 36% of the height instead of 45% (dragging it still sets and keeps its own height, U17): the machine's toolbar already takes much of a phone's height. The labels stay for screen readers.
- **All ten languages fit at the narrowest row width.** The longest labels (Portuguese) leave 8 px to spare; the "lesson under way" dot sits after the label. The selected tab keeps its bar, and the keys are unchanged.

### U26 — A step is a card that adapts to the dock's width

In a wide dock (below the machine on a large screen), a step looked unfinished. Its picture sat letterboxed in a dark band across the full width, the text ran to about 150 characters a line, and Next ended up far from the content.

- **A step is one card:** its picture, its text and its task line together. Back and Next sit under the card.
- **The picture keeps its own shape,** never letterboxed, with rounded corners and its credit underneath.
- **The card adapts to the dock's own width:** below about 640 px the picture sits above the text, the full width of the card; wider, it sits beside the text (two fifths and three fifths), up to 320 px tall. A tall picture, such as the 1727 engraving, stays upright beside the text.
- **Text keeps a reading measure:** a step's text is at most about 68 characters a line, and every panel's content (Get started, the lessons, the references, a step) is centered at no more than 960 px in a wide dock.

### U27 — The mode is in the top bar: where you are, and the way back

Free play or a lesson was shown only by a small tag at the right end of the status bar, which new readers did not notice. The only way back to free play was the small ✕ in the lesson's header. A reader who had started a lesson could not tell why controls were grayed, or how to get out.

- **The top bar shows the mode, always, beside the title.** It is where an app shows its overall state, and the first place people look. The mode is the whole app's state (the dock, the camera, which controls work, the machine's starting state), not the toolbar's, and the toolbar has no room left.
- **In free play, a quiet chip "Free play ▾".** Its menu offers "Resume: *lesson*, step *i* of *n*" when a lesson was left unfinished, "Start the tutorial" (or "again"), and "Choose a lesson…". Each of these brings the dock forward, opening it if it was closed.
- **In a lesson, a blue chip with the lesson and the step** ("The carry: 9999 + 1 · 3/9"), which brings the lesson's tab forward, **joined to "✕ Free play"**, which leaves it. The ✕ in the lesson's header stays as a second way.
- **Leaving keeps the place:** a lesson left unfinished is remembered at its step, so the reader can step out to try something and come back. Resuming sets the machine as that step starts. One lesson is remembered at a time; finishing it, or starting it afresh, forgets it.
- **The dock stays closable during a lesson.** Many steps say "watch", and on a phone the dock takes nearly half the height, so a reader may want the machine full-size for a while; a close button that refused would read as broken. Instead the lesson survives a closed dock:
  - the top bar's lesson chip (with its step) stays in view, and brings the dock back;
  - the dock button carries a dot, like the tabs' "lesson under way" dot, and its tooltip says the lesson is in the panel;
  - a finished task says "Done! Open the lesson (top bar) for the next step" rather than "Press Next", which is out of sight;
  - the machine's own cues (the amber glow on the asked-for control and on the parts the step points at) work without the dock.

  *Rejected:* blocking the dock's close during a lesson.
- **The 3D view is framed during a lesson:** a slim line (2 px) in the lesson chip's blue with a soft inner glow runs round its inside, so the mode is in sight where the eyes are. It is a shape rather than a color change: the scene, its lighting and its background stay as they are, so the machine looks the same in both modes, and a color-blind reader sees it as well. *Rejected:* a green background in lessons (green means done, U5; a tinted background changes how the brass reads; dark green and dark blue look alike to many color-blind readers).
- **The refusal says where the way out is:** a control a step does not use answers "…To use it freely, leave the lesson for free play (top bar)."
- **On a phone** the bar cannot grow a second row (height is what a phone lacks), so it frees room instead: the title text goes (the logo stays; the full title is the page's title and is in About), the language button shows only its 文A (the current language is checked in its menu), and a lesson shows only its step ("3/9", its name is in the dock's header) beside the ✕. Under 360 px the free-play chip also drops its icon, keeping its words and ▾. The mode's text is the one part of the bar that may shorten (with "…"); the ✕ never does. Checked in all ten languages at 320 and 375 px.
- **The status bar's mode tag is gone;** the status line keeps its messages.

### U28 — What can be selected and dragged

Only buttons were protected: the logo could be dragged, and labels, chips, tabs, the title and the status bar could be dragged across and selected, as on a document. The page is an instrument, so it follows the platform's rules for apps.

- **Chrome is neither selectable nor draggable:** the top bar (logo, title, mode, buttons), the stage's readout labels, view controls and 3D view, the toolbar, the dock's tabs and handle, menus, tooltips and labels, the dialog's title band, and the controls inside reading areas (Back and Next, the task line, the progress, the lesson list's buttons, links). The logo and its link are marked not draggable (Firefox ignores the CSS for that). A long press shows no image or link callout, and a tap shows no gray flash.
- **What is read stays selectable,** so a teacher can copy it into a worksheet: the dock's text (steps, captions, Get started, the lesson summaries, references), About's text, the status line's message, the readouts' values (the result), and whatever is typed in the number box.
- **The lessons' pictures** can still be dragged or long-pressed, as content (each carries its credit and license).

### U29 — The machine sounds; the interface does not

The machine is a mechanism of gears, racks and levers, and hearing it work tells the reader what it is doing: how many knobs moved, that the crank went round, that a carry ran along. Five short sounds, adapted from Pixabay sound effects (`audio/`, under the Pixabay Content License, credited in About), cover it:

| What moves | Sound |
|---|---|
| A setting knob (clicked, or set by typing) | a short tick, one per knob that moved, a few hundredths of a second apart, not one per digit the knob passes (setting 1234 at once is four ticks, not ten; typed, each keystroke ticks the knobs it moves) |
| The main crank, one turn (by +, −, a drag, a click, or a lesson's demonstration) | the full revolution, slowed to the turn's 1.2 s (lower in pitch: the heavier mechanism) |
| The carriage, one place (each turn of the end crank) | the full revolution, slowed to the place's 0.83 s; a longer move sounds once a place |
| A carry stored (a wheel passing 9) | a short tick |
| A carry passed on by its lever | a step: in 9999 + 1 the carries are heard rippling along |
| The pin into a hole, or out | a step |
| Run to stop reaching the pin | a turn for each turn, then the stop |
| The crank blocked (the pin on the stop, a full carry store) | the refusal |
| Reset | a quick ratchet of three steps |

- **One observer watches the machine every frame** and sounds whatever moved, so the reader's operations and a lesson's demonstrations sound alike. A lesson step setting the machine up (replaying the steps before it) is silent: it is not an operation.
- **Each play varies a little** (±4% pitch, ±12% loudness), so repeated clicks do not sound recorded. The files are levelled to full scale and play at half.
- **The interface is silent:** menus, tabs, dialogs and a control refused by a lesson's rules make no sound. Only the machine itself refusing (the blocked crank) does.
- **A mute button sits at the end of the toolbar,** as a media player keeps its volume with its controls; it is remembered. On a phone it joins the toolbar's first row. Sound starts after the reader's first press or key, as browsers require; without Web Audio the machine is silent and works the same.

## Part 4 — Open questions

- The link format (P8): which fields the first release promises (language, lesson and step, numbers on the machine).
- A light theme.
- A teacher's view (all lessons unlocked, notes per lesson).

### U30 — The carry is a dropdown box in the toolbar

The machine can carry two ways (decision 0001): with the ripple carry, the default, whose levers come one after another, units first, so a chain of carries runs through within one turn (a modern pair of carry parts of our design in place of two of the original's in each digit, design/v1.3-notes.md: not historical, and not Lehmann's); or like the original in Hannover, whose levers all act at once, so a carry made while carries are being passed on waits, its pentagon tilted, for another turn. The reader chooses in free play.

- **It is a setting, so it is a box (U22's rule):** "Carry" on its border, a short word inside (*Ripple*, *Original*), and a ▾. Its menu names the two carries on one line each and says what each does on a second, smaller line; the current one is checked. Its accessible name says the setting ("Carry: The original (Hannover)"), its tooltip what it chooses.
- **It sits after the pin, before Reset,** and the two stay together where the toolbar wraps: on a phone they make the last row (number, crank and sound; carriage and pin; carry and reset). The word inside is short so the box stays narrow (80–100 px); its minimum width keeps the longest name on its border (Japanese 繰り上がり) inside it. Reset's label goes below a 940 px stage and the separators below 820 px, so a 1280 px laptop with the dock and a 768 px tablet still have one row. A phone has three rows (it had two from 390 px): the toolbar's boxes are wider than two rows of a phone hold, and the carry's name should stay readable rather than become an icon.
- **Only at rest, only in free play.** It changes the levers' phases, so it waits for the crank to stop; a lesson sets its own carry with each step's reset, so in a lesson the box is grayed like every control the step does not ask for. Reset keeps the choice; leaving a lesson keeps the machine as the lesson left it, the carry included, as for everything else.
- The status line says what the choice means, and the carry set is exchanged at once: the original's horns and star s at the front, or the ripple set's at the back, behind the drums, visible in the Carry view. That view draws the pentagons half-transparent (their tilt still shows a stored carry), since the ripple set's star works right in front of them.


### U31 — Color by part

Inside the machine most moving parts are brass, as they are on the original, and in the inside views they glow amber besides: the parts at the back are hard to tell apart. The Views menu's **Color by part** switch, under *Show the frame*, draws every kind of part in a color of its own (`PART_COLOURS` in js/scene/teachScene.js): the drums orange, the result wheels with their Einzahn and ten-wheel blue, the carry stores (five-horn p, detent wheel, pentagon, shaft) green, the stars s and s' cyan, the Zweihörner red, the lever shafts with their long gears purple, the setting heads mustard, the counter and its drive pink, the large gears magenta, the Magna Rota and crank brown, the frame and the feet gray, the carry wheels' detent springs rose. The board and blocks the machine stands on keep their wood: they are its stand, not a part of it.

- **Any time, in free play and in lessons.** It changes only the colors: highlighting, fading and the half-transparent pentagons of the inside views work on top of it, and a highlighted part glows in its own color rather than amber, so its color still says what it is.
- **The numbers stay readable:** the digits and the white bands they are printed on keep their colors.
- **Every part has its color:** acceptance check A3-17 fails if a mesh keeps its own look in this mode, other than the digits, their bands and the stand's wood. (Until 1.4.0 the frame did: a pattern for numbered parts, `frame.*`, named it and matched nothing.)
- The status line says what the colors are for, and to hover over a part for its name.
- **Neighbors differ** (the owner, 2026-12-03): the gray fixed frame, the slate carriage frame, the lime lead screw and its indigo end crank, the red-orange catch (its whole strip, the fixed end too), the gold nut, the teal main crank on the brown Magna Rota; the carriage's narrow left wall is part of the carriage's cover, as the end wall above it is. A colour may name materials (`PART_COLOURS`' third entry), for a part built within another's node: the end crank within its screw's, the strip's fixed end and the nut within the carriage's.

### U32 — Show the frame

With the frame off the reader wants the mechanism, and since v1.3.0 much of it stands behind structure: the three large gears behind the carriage's front panel, the drive row behind its bearing bar, the counter's train under the hood. The switch (formerly *Show case*, then *Show case and frame*; the oak case and the covers are gone since 1.3.0) therefore hides the structure: the frame (side walls, beams, the bars), the board with the feet and blocks, the carriage's top, its front panel, its floor and bearing bar, and the counter drive's bracket. What works stays, with its shafts left floating: every moving part, the lead screw, and the springs (the detent springs of the result wheels and carry stores, the Magna Rota's detent, the counter's star-wheel leaf), which are nodes of their own for that reason.

- The carriage's own floor and bearing bar are in the node that carries everything riding on it, so the page does not hide that node: it draws its own meshes with an invisible material (js/app/stage.js `structure()`, the Highlighter's `setConcealed`); clicks and hover labels pass through them.
- The inside views hide all of it, as they hid the case.
- **The parts that move the carriage stay** (the owner, 2026-12-03): the lead screw's nut with its pins and bracket, and the detent catch with its whole strip. The nut and the strip's fixed part are in the carriage's node, so they have materials of their own (`brass_nut`, `brass_nut_pin`, `steel_strip`) that the page leaves shown (js/scene/teachScene.js `KEEP_SHOWN`). The carriage's own meshes are told by their numbered names (`pmcarriage_3`); a name prefix alone had also caught the catch (`pmcarriage_catch`).


### U33 — Slow motion

The crank turns at 300° a second, so one turn takes 1.2 s, and the quick moments of a carry are over in a few frames: the single tooth turns a carry store by 18° in 0.065 s, and the ripple set's Zweihorn turns it on by 54° in 0.045 s. The reader who zooms in to watch them sees jumps. The Views menu's **Slow motion** switch, after *Color by part*, plays every motion, crank turns and carriage shifts alike, at a quarter speed (about 5 s a turn; `SLOW_SPEED` in js/app/animator.js).

- **Any time, in free play and in lessons,** like the other switches: it changes only how fast the page shows the motion, not what the machine does, and a lesson step plays the same, only slower. A motion under way changes speed at once.
- **The sounds follow the motion,** since they are struck by the parts as they pass, not by a clock.
- It is not remembered: a page opens at the normal speed.
- The status line says what it does.

### U34 — The Carriage view, and alternatives in the task line

Two things in the lessons read wrong (the owner, 2026-12-03).

- **Sliding the carriage is watched from the front.** The overview looks at the machine on a diagonal, so "slide the carriage to the left" had no plain left and right. The **Carriage** view shows the whole machine straight from the front and about 37° above, the lead screw across the picture. Every lesson step that slides the carriage uses it, and it is in the Views menu after Counter.
- **Alternatives stand with "or" between them.** A task line's buttons read as steps to take in order (set the number, then turn), so "[Run to stop] [+]" read as "run to the stop, then turn". A task names alternatives as an inner list (`controls: ["pin", ["toStop", "add"]]`), and the task line puts "or" between them: "[Pin] [Run to stop] or [+]".
- **A step highlights only the setting dials its number takes:** "Set 2000" lights the four lowest dials, as "Set 3" lights the units dial alone (`dials(n)` in js/teach/lessons.js). Only the steps that introduce the knobs light them all.
- **The Pin box names its circles by color,** *Black numbers* and *Red numbers* (they were *Adding (black)* and *Subtracting (red)*): dividing counts subtractions on the black numbers, so the old names told the reader to choose "Adding" to subtract.
- **The Pin box shows the hole the pin is in, not the count:** counting, the pin moves on while the box keeps the number it was set at. The counter lesson says so where the reader first counts, rather than the box changing its meaning. A lesson step may say its pin is counted by the red numbers (`pinRed`), so that the box keeps the number the reader chose.
- **A step asks the reader to watch only what its view shows:** "watch the two carries" (lesson 2) is now a step in the Carry view of its own, after the step that sets 1 on the knobs.
- **A step about the counter's pin highlights the ring and the pin, not the plate:** the highlight's tint made the plate's black numbers hard to tell from the red, while the text names them by color.

### U35 — Clear lesson progress

The check marks of the tutorial and the lessons, and the course to resume, are remembered in the browser (U27), and until 1.6.0 only clearing the site's data in the browser removed them: a classroom computer, or a reader who wants to start over, had no way to (the owner, 2026-12-03).

- **The Free play menu's last item, after a divider:** *Clear lesson progress…*, shown only when there is something to clear. It is not in a lesson's menu, so no course is open when it runs.
- **It asks first, in the page:** a small dialog in About's look, "Clear the check marks of the tutorial and all lessons, and the lesson to resume? This cannot be undone.", with *Cancel* (which has the focus) and *Clear* (js/app/confirm.js). Never the browser's own confirm(), which blocks the page.
- **It clears only the progress:** the check marks and the course to resume. Language, sound, the dock and the machine stay. The status line says "Lesson progress cleared."

*Rejected:* clearing at once with an Undo in the status line (easy to miss, and the page has no undo); the same action under the lesson list as well (the owner: the top bar only).
