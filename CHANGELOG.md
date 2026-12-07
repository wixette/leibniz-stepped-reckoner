# Changelog

What changed in each release. Versions follow `package.json` and are tagged `vX.Y.Z` ([docs/development.md](docs/development.md), *Versions and releases*). The design decisions cited (U1, U2, …) are in [docs/ui-design.md](docs/ui-design.md).

## 1.7.0

Klaus Badur answered the questions of 1.6.0 and sent a photograph of the original from above, along its register. This release rebuilds the carry's detent springs after it, and lays out the register and the rows behind it as the original has them: the carry parts close together right behind the result wheels' gears, a frame bar right behind the result discs, the pentagons close behind the springs. The machine is about 21 mm shallower.

**The machine**
- The detent springs as on the original: two to a place, screwed one over the other to the register's rear bar. A cranked J-shaped leaf holds the result wheel by its small ten-wheel, and a flat Z-shaped one holds the carry store by its detent wheel, each with a riveted point. Their outlines are traced from Badur's photograph. The limiting strips and the spring over the Einzahn are gone: the strips were Badur's own addition, not the original's.
- The detent wheel's notches are half-round, as Badur's replica was made.
- The two carry planes stand 3 mm apart, as Badur's drawings of the springs show, not 14: the carry parts of a place form one compact group.
- The register as the photograph shows it: the carry parts right behind the result wheels' gears, the register frame's front bar right behind the result discs, and no bar in between. The result wheels' shafts are square with chamfered edges, as Badur's drawing gives them, and a short round journal shows where each shaft enters the front bar.
- The rows behind the springs closed up: the pentagons stand right behind the ripple carry's parts, as close as they allow, between Badur's two measures. The rear beam, which the original does not have, is gone; the base frame's rear bar, the side walls, the rear feet and the board moved forward with the rows.
- The pentagons are brass, as on the original and Badur's drawing.

**The page**
- The *Stepped drum* view looks from the right and a little behind, so that the revolution counter no longer stands between the camera and the drum.
- *Taken apart*, the lead screw comes forward with the carriage and still runs through its nut.

**Development**
- The collision sweep now tests every shaft against the frame it runs in: only its journal may touch the frame. Until now the whole pair was exempt, so the clearances between the frame's bars and the wheels on those shafts were checked by hand.
- A new acceptance check (A2-15): at rest, for every digit, each detent spring's point stands just clear of its wheel.
- The owner's tracing of the springs on Badur's photograph is in `design/drawings/detent-springs-026.svg`.
- The model stays within the 320 k triangle budget (about 316 k).

## 1.6.0

Klaus Badur answered the questions of 1.5.0: where the carriage stands in the base frame, the guide frames under it, R. C. Wagner's protocol and the detent's material. This release builds his answers, adds the carry's detent springs after his drawings and photograph, gives the machine engraved old-style figures, and adds a lesson for the revolution counter.

**The machine**
- The carriage stands where Badur measured it: 28 mm from the frame's left wall at its leftmost place, and 3.5 mm past the right wall at its first place (10.75 mm further right than before). Its two front guide shoes sit under drums 7 and 0, and the detent catch is all steel; only the rail's inserts are brass.
- The figures look like the original's hand-engraved ones: early-modern old-style figures of mixed heights (EB Garamond's), engraved into the setting plates and the revolution counter and filled with aged black and red wax. The result discs and the knobs' window digits are printed in the same figures.
- The carry's detent springs, after Badur's sheet of springs and his photograph of the carry: three to a place, one over the small ten-wheel, one over the detent wheel behind the five-horn and one over the Einzahn. Each is a spring-bronze strip with a riveted steel point under a limiting strip. They hang from a bar along the register with an L-shaped arm for each place, as on the TU Dresden replica, and stand just clear of their wheels (the model does not bend springs).
- The detent wheel's notches have round bottoms, as on Badur's photograph, at the depths of his drawing.
- The counter's left frame has a round opening, so that knob 0's whole dial shows, as on Badur's photograph of the original.
- Taken apart, each knob's white digit disc stays under its brass plate.

**The page**
- A new lesson, *The revolution counter: stop or count*, before multiplying: the pin as a stop and as a count, adding and subtracting, the black numbers and the red. The Lessons panel counts eight lessons.
- The lessons light only the knobs a number takes, say the turn's result before it is made, show the two carries in the Carry view, slide the carriage in a Carriage view, and let the reader put in dividing's pin.
- *Clear lesson progress…*, the last item of the *Free play* menu, removes the check marks after asking in a dialog.
- All ten languages proofread: the welcome and the tutorial say what they will show, the view menu is named by its camera icon, and the Chinese is rewritten in a natural written style (Traditional Chinese in Taiwan usage).
- The page's colors follow the 8800 simulator's palette: neutral grays with an amber primary, and blue only for links.
- *Color by part* tells neighbors apart: the end crank from its lead screw, the main crank from the Magna Rota, the carriage's frame from the fixed frame, and the detent springs (rose) from the carry wheels. *Show the frame* also hides the springs' bar, and keeps the lead screw's nut and the carriage's catch, which move the carriage.
- The Carry view of the ripple carry looks from behind and above, so that its parts stand apart.

**Development**
- The detent springs, the rounded notches and the new figures fit the 320 k triangle budget (the result discs' circles at 80 segments instead of 96).
- The digit disc is a part of its own, fixed to its knob.

## 1.5.0

Klaus Badur answered the questions of 1.4.0 and sent his remaining drawing sheet, a photo of the original's revolution counter and the protocol of a multiplication Leibniz's assistant R. C. Wagner made in 1706. This release follows them.

**The machine**
- The lead screw has the original's flat thread (Badur's sheet 4): 17.7 mm across, a groove 6.3 mm wide and 3 mm deep. Its nut is a brass cylinder, 22 × 48 mm, whose three guide pins ride in the groove.
- The carriage's detent catch is Badur's: a bowed spring-steel strip along the carriage's lower front, screwed by its tab to the carriage's frame, with a gold cross-shaped base, a pin that drops into the pits of the front rail, and a gold hook. On the original it is released by hand before the lead screw is turned, and so it is here: before each shift the catch is pulled out by its hook, and after it springs back into the next pit.
- The carriage is 19 mm deeper at the front (Badur's carriage frame): its front panel, the large gears and the Magna Rota with its crank stand further forward, and the carriage's left end comes down in front of the rail as a narrow side wall, as on his replica.
- The revolution counter's top follows Badur's photo of the original: the counter about centred in three-ridge frames, a wider counter section, a scalloped plate under the outer numbers, the pin's rest clear of the numbers. A three-ridge frame behind the knobs' short front wall.
- The feet are Badur's (sheet 4): a wider base and bead. The frame is 613 mm between its side walls (Badur's base frame).

**The page**
- The board under the machine is wider (its margin 33 mm on every side), so that it still reaches in front of the Magna Rota.
- German: the electronic calculators that replaced the stepped drum are "elektronische Rechner", not "Taschenrechner" (Badur).

**Development**
- Wagner's multiplication of 1706, 12405897 × 96878532 = 1201865089503204, is a test, forward and backward, in both carry modes; the original's carry needs no idle turn along the way and one at the end.
- New acceptance tests: the detent catch locks the carriage when held in and clears the rail when pulled.
- The triangle budget is 320 k (300 k before).

## 1.4.0

Klaus Badur, who measured the original and built his replica as it, looked at 1.3.0 and sent remarks on the frame and the carriage. This release builds them.

**The machine**
- The lead screw that shifts the carriage lies between the base frame's front and middle rails, as on the original: 18 mm across, its thread a cut groove, which drives the carriage through a follower pin in its nut. It passes through round holes in round lobes of the side walls.
- The base frame is Klaus Badur's: three upright steel bars, 25 mm high, the front rail, a middle rail and the rear bar between the two rows of pentagons. The carriage rides on the front and middle rails, on a floor plate and a foot with shoes, its end bars joining them to the rear bearings. Lehmann's beam behind the carriage is gone.
- The carriage's detent as on the original: eight brass inserts in the front rail's top edge, each with a rounded pit, and at the carriage's left end a sprung catch, a silver spring plate carrying a gold J-shaped catch, whose head rides out of its pit and drops into the next as the carriage moves. (On the original it is lifted by hand before a shift.)
- The blocks under the feet are higher, so that the end crank's handle still clears the board.

**The page**
- *Color by part* colors the frame and the feet too; the board and blocks keep their wood.
- The References: N. J. Lehmann's replicas carry in a little more than one turn, about 30° more, as Klaus Badur found on one of them; on the original only the last turn of a series needs idle turns, and Badur and Rottstedt multiplied two 8-digit numbers after a protocol of 1706 by Leibniz's assistant R. C. Wagner without finishing carries in between. In ten languages.
- Hover labels for the detent catch and the front and middle rails follow the new frame.
- English is spelled the US way (color, center, license, …) in the page, the README and the docs.

**Development**
- New tests: the original's carry multiplies 8 × 8 digits with no idle turns in between; the catch rides out of its pit and into the next; the nut's pin rides in the screw's groove; *Color by part* leaves no part uncolored (A3-17).
- The detent inserts and the grooved screw are generated meshes; MeshBuilder gains flat polygons and plates in any plane.

## 1.3.0

**The machine**
- Adding turns the crank anticlockwise seen from the front, and the counter's ring anticlockwise seen from above, as Klaus Badur confirms on the original (clockwise before). The whole drive and carry turn the other way with it; the + and − buttons' icons and dragging the crank follow.
- The stepped drums have the original's sizes (Klaus Badur's measurements): 35 mm across the ribs on a 32.5 mm pitch circle, 28.5 mm long, the ribs stepped 3.15 mm a digit (Lehmann's replica: 36, 27.2 and 3.02). The setting knob's pinion is sized so that one division still moves the drum one rib.
- The revolution counter on the carriage's top right works, as on the original: its steel ring with 10 holes turns one hole a turn, the pin sits in a hole and points at the black numbers on the centre (adding) or the red ones round the ring (turning back), and it stops the crank at the stop. The pin and its holes moved here from the Magna Rota, which follows Leupold's 1727 description rather than the surviving machine.
- The Magna Rota is the original's: a pierced brass plate with two steel plates behind it, 116.5 mm across, fixed to the crank and turning with it. Its pattern is drawn from Klaus Badur's saw template and photographs of the original. A spring detent behind it holds the crank at rest, handle down (Badur).
- The crank on the Magna Rota as on the replica: a shaped steel rod across the plate, a turned oak handle with a gold ball standing out to the front, and two bolts holding the plates.
- The end crank that shifts the carriage as on the replica: a bent steel bar with the same turned oak handle and gold ball as the main crank.
- The carriage box is shaped as on the original: a short wall along the front, the setting dials lower behind it at the counter's height, the counter section's stepped front with its corner under the counter, and moulded frames of three ridges on the front, along the top's back and left edges, and round the counter's top.
- The oak case is gone for now: the machine stands on four turned brass feet under the frame's side walls, on four low wooden blocks on a dark oak board, as Lehmann's replica stands in its museum (his drawing of the feet); the oak case is not rebuilt, so the mechanism shows from every side.
- The frame is built as Lehmann's replica: three steel beams below (the front one with the carriage's 8 detent holes), the feet under the side walls, steel beams above; the carriage rides on the front and middle beams instead of standing on a floor plate. The register has no cover, as on the original: its digits are read through the window plate.
- How the crank drives the machine, as on the original: the crank sits on the axis of the fifth drum (counting the units as the first) and turns it directly; three large gears behind the Magna Rota pass the turn to two carry-lever shafts. A row of 17 gears links all eight drums and the eight lever shafts; each drum's gear slides with the drum along a long gear on its neighbouring lever shaft. The 17th shaft, beside the units drum, is there to drive the revolution counter.
- The setting mechanism is laid out as on the original: at the front of each drum's axis a sleeve carries the rack on an upright wall, and the knob's pinion meshes it there; behind it come the row of gears, then the drums. The setting knobs moved accordingly (closer to their drums and further forward, in line with the revolution counter, as in Klaus Badur's drawing).
- The revolution counter moved to where Klaus Badur measured it on the original: 82 mm right of the units drum (14 mm further left than on Lehmann's replica), in line with the setting knobs.
- The carry is the original's, built from Klaus Badur's part drawings: on an intermediate shaft half-way between two result wheels, two five-horns cut as gear teeth, a detent wheel and the pentagon; on each result shaft a short one-toothed Einzahn and a small ten-toothed wheel; under each store the lever's Zweihorn. The simulator works out how the parts push each other from their shapes. The carry works as on the original (all levers together).
- The *Ripple* carry, the default: in each digit a modern pair of carry parts of our design (a long thin carry lever and a small five-horned star) takes the place of two of the original's, and the levers follow each other about 6° apart, units first, so a whole chain of carries runs through within one turn. It is not historical and not Lehmann's (the *Carry* box used to call the one-turn carry *Lehmann*). It sits behind the drums' axes, where its long horns have room, so the register frame's bar moved slightly forward. The *Carry* box switches between *Ripple* and *Original*; Reset keeps the choice, and the *Carry* view looks at whichever set is fitted.
- The result digits are as large as the setting dials' and face up at the windows, easy to read: the result discs are 8 mm deep instead of the original's 3, and the parts behind them sit 5 mm further back (nothing else in how the machine works changes).
- The revolution counter is driven as on the original: a single tooth on the 17th shaft steps a star wheel once a turn, and a crown wheel and two gears carry the step to the ring, a tenth of a turn (Klaus Badur's drawings of the gears; Burkhardt's description). The ring now steps once a turn instead of turning smoothly.
- Each carry lever's Zweihorn is one part with its two horns, as on the original (Klaus Badur's drawing), in both carry sets.
- The setting knobs have the original's 12 divisions (digits 30° apart, a 60° blank), and the pentagons the original's size.
- The register's intermediate shafts are the original's square steel shafts with their long curved cuts along the edges (Klaus Badur's drawing, photos of Lehmann's replica).
- The setting knobs are built as Lehmann drew the replica's (and as the original has them): a steel finger lever whose C handle and pointer are one part, with a pin under the pointer in a hole beside the set digit, and a window at the back of each dial, in the gap between 9 and 0, where a white digit disc under the plate shows the set digit. The dial plates lie flush in round holes of the carriage's cover.

**The page**
- A *Counter* view, and the *Setting knobs* view looks from nearly above, so that the knobs' handles no longer hide their windows.
- Taken apart, Reset and the Carriage box are disabled too, like the crank and the knobs.
- *Show the frame* (was *Show case*): with it off, the board and feet, the frame, the carriage's top, front panel and floor go, and the whole mechanism shows (the large gears behind the panel among it).
- The revolution counter's pin works both ways: its menu offers the black numbers for adding and the red ones for subtracting, and a new button turns the crank back until the pin meets the stop. The Pin box shows the number red when it was set by the red circle, and says so to a screen reader ("Pin at red 3").
- *Colour by part*, a switch in the Views menu: every kind of part in its own colour, so that the parts inside the machine can be told apart.
- *Slow motion*, a switch in the Views menu: every turn and shift plays at a quarter speed, so that quick moments such as a carry being stored can be followed.
- The lessons and the tutorial follow the v1.3.0 machine, in ten languages: the revolution counter, not the Magna Rota, counts the turns and holds the pin; multiplying puts the pin at a black number; dividing counts the subtractions with the pin, set beside the stop at black 0 (as Klaus Badur describes); the knobs' windows and the receiving gear are named. The Pin box offers hole 0 too, and the status line and click hints name the pin's place by its black number.
- More parts have their own hover label, in ten languages: the counter's stop, a carry store's pentagon, five-horn and detent wheel, a result wheel's single tooth (Einzahn), ten-wheel and receiving gear, a knob's finger lever, digit disc and pinion, the drive row's gears, the carriage's bearing bar, slide shoes, detent catch and nut, and the frame's beams.
- The model is packed with meshoptimizer: 2.3 MB to download instead of 11.8 MB (about 1 MB with the server's compression).
- On a phone held upright every view fits the screen (the camera may go as far back as a view needs), the dock starts lower, and its tabs show their icons alone.

**Development**
- The Blender collision sweep is about 3 times faster (about 3.5 minutes for the whole machine).
- Unit tests for the revolution counter and its pin, the lesson player's actions, clicking the parts and the labels of parts within a part.
- The developer page of the full machine (`dev/03-full-machine/`) is removed, with its step mode (`js/sim/narrate.js`, `Machine.stepStops()` and their tests): the models were checked in the simulator itself, with `?selftest`, the acceptance tests and the Blender collision sweep.

## 1.2.0

The model moves toward the original in Hannover. Klaus Badur, who measured the original before building his replica, sent its dimensions and the angle of its carry levers, in agreement with the Gottfried Wilhelm Leibniz Library, and pages of his chapter in *Das letzte Original* on how it carries. The page now follows the original where he measured it and N. J. Lehmann's drawings of the Dresden replica elsewhere, and it can carry either way ([decision 0002](design/decisions/0002-original-replica-and-releases.md)).

**The carry of the original**
- A new carry, *Original*, follows the original: all eight carry levers act at the same moment, each 90° across its two horns. A carry made while carries are being passed on waits, its pentagon tilted; each further turn with 0 on the knobs finishes two, and the next sum finishes them by itself. 9999 + 1 shows 9900, then 0000, then 10000, and the book's example 099 + 3 shows 002, then 102. The model gets there from the lever geometry alone.
- It replaces the *historical* mode, whose levers came highest digit first, which no source supports ([decision 0001](design/decisions/0001-carry-interpretation.md), addenda of 2026-11-21 and 2026-11-24).
- A new lesson 3, *Carries that wait: the original*, adds 9999 + 1 again as on the original, turn by turn: the units' carry stored, 9900 with the tens' pentagon tilted, then two idle turns the learner makes, and a task on the new *Carry* box. Lesson 2 stays on Lehmann's one-turn carry, the default, and now says that a tilted pentagon means its wheel owes the next one a carry. All in ten languages; seven lessons now.

**The machine**
- The parts Badur measured have the original's sizes: result discs Ø35.5, setting discs Ø36, the carriage hood 444 mm long with its front 111 mm high, and the carriage frame 333 mm long.
- The revolution-counter dial on the carriage is only resized: its steel ring is now the original's Ø69.5 outside and Ø45 inside, reaching the edge, round a smaller brass centre. It is still a static dial with ten dot marks and no digits; the working counter is for 1.3.0.
- The pentagons are the original's, 40 mm across the corners (26 before), in two staggered rows behind the register's rear wall, so that neighbours do not touch. They stand level with the register's cover, which now ends just in front of them, and the oak case still hides them: turn *Show case* off to see them.
- The oak case is the original's 755 mm long (806 before).

**The page**
- A *Carry* box in the toolbar chooses between the two in free play: *Lehmann* or *Original* (U30). It sits before Reset, and the two keep together where the toolbar wraps.
- The toolbar drops Reset's label and its separators on narrower stages than before, so it stays one row on a 1280 px laptop with the panel open and on a 768 px tablet (two rows there before). A phone now has three rows of controls.
- The References tab opens with *The original and its replicas*: how the original carries, what Lehmann, Stein and Kopp, and Badur and Rottstedt did with it, and which of them the model follows.
- The About box is short again, as in the 8800 simulator: the version, what the page is, the source and the licences, with a *References* button. The credits moved to the end of the References tab, which that button opens, as a short list (the research, the original's dimensions, the Dresden replica's, the photographs); they and the tutorial say which sizes are the original's and which Lehmann's, and credit Badur's measurements as he approved.

**Developers**
- The developer pages of the first two milestones (one digit, `dev/01-digit-slice/`, and the three-digit carry slice, `dev/02-carry-slice/`) are removed, with their models, Blender scripts, simulations and checks: their part sizes no longer matched the machine. Their carry tests now run on a 3-digit `Machine` (`tests/sim/smallMachine.test.js`); `dev/03-full-machine/` stays. `pnpm build:model` and `pnpm check:model` now build and check the full machine only.

**Research**
- Badur's measurements and the facts of his chapter (how the original carries, its counter, its carriage, how it is operated) are in the research notes, as facts only ([notes-mechanism.md](research/sources/notes-mechanism.md) §10); the book's text and figures are not in the repository.
- Left for 1.3.0, waiting for Badur's answers or too large for this release: the crank's direction, the revolution counter and the Magna Rota, the stepped drums at the original's sizes, and the large gears behind the Magna Rota (decision 0002).

## 1.1.1

The README is rewritten for newcomers; the simulator itself is unchanged.

- It opens with the machine: a photo of the original in Hannover beside the simulator, seen from the same side.
- *Your first sum* introduces the page as you use it, up to a look inside with the Stepped drum view; the full list of controls is folded away under *All the controls*.
- *How it calculates, in six lessons* explains the mechanism one lesson at a time, each with a picture, instead of a table of lessons and a separate text.
- `pnpm shots` takes the new picture of the whole machine (`view-whole`), cropped to the machine; a shot can now give a crop.

## 1.1.0

The machine follows N. J. Lehmann's workshop drawings of the TU Dresden replica, kept in the Deutsches Museum's archive (NL 183/465 and NL 183/466 PLAN), where they fit the model ([design/m4-notes.md](design/m4-notes.md)).

**The machine**
- The digit pitch and the lead screw are 36.5 mm (37 before, from Burkhardt's description of the original).
- The stepped drum is a 16-tooth module-2 wheel, 36 mm across, with its 9 ribs in 3.02 mm steps and a boss; the receiving gear has 10 pointed, profile-shifted teeth, 26.5 mm from the drum.
- The setting dial has 13 divisions, the digits on ten of them, and a stop the knob's pointer meets at 0 and at 9; one digit moves the drum 3.02 mm, one rib.
- The carriage has 8 positions, as on the replica: it shifts 7 places, so the 16th result digit is reached only by a carry.
- The frame follows the drawings in length: side walls 610 mm apart with the lead screw running in them, the base 629 mm long, and the counter dial 73 mm right of the units knob.
- The drive chain between the drums and the carry levers has the replica's gears: 10 teeth, 22.9 mm across and 7 mm wide, with a collar on each drum's gear.
- The About box and the tutorial credit the drawings, and say which sizes follow them, in all ten languages.

**Fixed**
- A thin strip at the left end of the carriage's front panel flickered when the view moved (since 1.0.0): the end walls of the carriage cover lay in the panel's faces. They now start behind it, and a new acceptance check, A2-14, finds faces of two parts lying in one plane.

**Tools and pages**
- `pnpm shots` takes the release screenshots, the README's and a set for posts, in any of the languages ([docs/development.md](docs/development.md), *Versions and releases*).
- `pnpm video` makes the release videos, with the machine's sound: taken apart, the drum, the carry, an addition and a multiplication, in any of the languages.
- Both write to `~/Downloads/leibniz-v<version>-media/` by default: release media are never kept in the repository.
- The page's description (for search engines and the installed app) and `package.json`'s now say what the simulator is first, and name the lessons and the ten languages, as the GitHub repository's description does.

## 1.0.0

The first public release: the prototype's teaching page becomes the simulator, with free play first and a tutorial, six lessons and references beside the machine.

**The page**
- Free play is the home: a working machine at once, with the tutorial, the lessons and the references in one dock beside or under it (U1–U3). The dock resizes by its edge, and can be hidden (U17).
- The mode is in the top bar: free play, or the lesson and its step, with the way back to free play and a lesson that can be resumed where it was left (U27).
- A five-minute tutorial in three chapters, and six lessons from adding to dividing: the stepped drum, the carry (9999 + 1), subtracting, the carriage, 1709 × 365 and 623785 ÷ 1709 (U6).
- Ten languages: English, Español, Français, Deutsch, Italiano, Português (Brasil), 简体中文, 繁體中文, 日本語 and 한국어 (U7).
- A dark classroom theme in Material 3, with one meaning per colour (U5), and the new logo and app icons.
- What is read can be selected and copied; the controls around it cannot (U28).

**The machine**
- One toolbar under the machine: the number on the knobs, set as it is typed (U19); the crank's + and − (U20); the carriage (U21); the Magna Rota's pin and Run to stop (U22, U23); Reset; and the machine's sound (U29).
- Both cranks can be dragged round either way, or Shift-clicked (U16).
- The pin's backward turns: turned back, the crank goes on until the pin meets the far side of the stop, instead of refusing at once.
- The machine's own sounds: the knobs, the crank, the carriage, the carries, the pin and the stop, with a mute button.

**The 3D view**
- Every view fits its parts into the free part of the stage, and refits when the stage changes size, until the reader moves the camera (U10).
- One Views menu: seven views (Taken apart among them) and a Show case switch (U15). The Stepped drum and Carry views are inside views, which hide the case, open the front and fade the other parts while the machine keeps working (U11–U14).
- The 3D view works by keyboard, and has zoom buttons (U24).

**Fixed in the release review**
- A carry could be lost in a turn whose wheel passed 9 twice: after the carriage was shifted over a waiting carry, the wheel took it and then a second carry before its lever came. The machine now refuses that turn, as it does for any store asked to hold two carries.
- The result readout and the register's value are exact for all 16 digits (the largest product, 99999999 × 99999999, read one too low), and an overdrawn register is always seen as below zero.
- Sound now starts on touch screens, and comes back after the system interrupts it.
- Run to stop says why when a full carry store, not the pin, stops the crank.
- A turn refused because a carry store would have to hold two carries says what to do in either case: shift over a carry no lever reaches and pass it on with an idle turn, or, when the lever would come too late, turn once with 0 on the knobs first (it used to say "no carry lever reaches" in both).
- A right-click or middle-click on a part no longer works it.
- A lesson left for another, or by reloading the page, is remembered at its step.
- A lesson step that sets the machine up is silent, as setting up is (U29).
- Keyboard and screen reader: the focus stays on Next and Back from step to step, and a task's buttons keep it while the machine moves; the step's progress, the visible labels of Reset, the number box and the lesson chip, and the readouts are named; the mute button has one name for each state; the number box looks greyed when it is.
- A browser too old for the page says so, instead of loading for ever.
- The page no longer loads the acceptance checks' code (three-mesh-bvh) when it starts; highlighting reuses its materials instead of making new ones at every step.
- Translations: corrections in Korean, Portuguese, German, Italian, Japanese, Traditional and Simplified Chinese, Spanish and French, and the tutorial's and the lessons' "Completed" each in its own grammatical gender.
- `pnpm build:model` and `pnpm check:model` fail when a Blender script fails (they always passed), and take Blender's path from `$BLENDER`. The site is deployed only once the tests pass on `main`, and CI uses the actions' Node 24 releases.

## 0.0.1

The prototype: the full machine modelled and checked (milestones M0–M2), and a first teaching page with four lessons in English and German (M3).
