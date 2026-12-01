# Norman Shades

**Norman Shades** is every blind in your home, grouped by room, each drawn as a window with its
shade hanging in it. The window is the control: **drag a rail's pull tab** to move it. It is in
Home Assistant's sidebar as soon as the integration is set up, with nothing to add or configure.

<img src="../images/dashboard-card.png" alt="Norman Shades: the hub's name with a summary, a refresh button and the Privacy, View and Favorite presets, then each room with open, stop and close, and a grid of windows showing each shade where it is — cellular shades in ivory, one of them closing, a roller shade on its roll, two-rail shades with the see-through light-filtering fabric above the blackout, a SmartDrape part drawn with its vanes open, a PerfectSheer lowered with its vanes open, a Roman shade part raised with its folds above the hem, and two shutters with their louvers half open and open. Under each window are its name, its state, its battery and a refresh button." width="560">

*The card on a dashboard: eleven blinds across four rooms. Den_2 is on its way down: the shade is drawn where it is
going, the dashed line is where it is now, and its Stop button sits on the corner. The two-rail
blinds in the Front Guest Bedroom show Best privacy (the blackout across the window), both rails
part-way, and both rails down (the light-filtering fabric across the window, with the view
showing through it). The Study's two Shutters have their louvers half open and open; Study_2's
battery is the low one the summary counts. The **⟳** beside each battery, and the one in the
header, ask for fresh status.*

## Opening it

Click **Norman Shades** in Home Assistant's sidebar (the address is <code>/norman-shades</code>).
It fills the page; on a phone it runs edge to edge, and its header carries the usual button for
opening the sidebar. The header stays at the top as you scroll, so that button is always to hand,
and on a phone with a notch it keeps clear of the status bar and the home indicator, in the
Home Assistant app and in a browser alike. On a wide screen the rooms sit side by side, each
with its buttons beside its blinds. It is there for every user of your Home Assistant, like any
dashboard.

On a phone a bar at the foot of the screen goes to each room: **Home** for the top of the page,
then a button for each room. The room in view is marked as you scroll, a blue dot says a shade
in that room is moving, and an amber one that a battery there is low. It shows wherever there
are two rooms or more.

It speaks the integration's languages (English, German, Spanish, French, Japanese, and Simplified
and Traditional Chinese), following each user's language in their Home Assistant profile; any
other language gets English. The sidebar entry's own title follows the server's language
instead, set under **Settings → System → General**, because Home Assistant shows a custom
sidebar entry's title as registered. A change of server language reaches it after a restart or
a reload of the integration.

- **More than one hub?** Each gets its own sidebar entry, named after its integration entry
  (rename the entry to rename it) and showing only that hub's blinds.
- **Don't want it in the sidebar?** Turn off **Show Norman Shades in the sidebar** in the
  integration's [options](options.md#show-norman-shades-in-the-sidebar); the entry disappears
  straight away. You can still [put it on a dashboard](#on-a-dashboard).

## The view from the windows

On the sidebar page every window looks out on a real place, in place of the drawn sky and
hills: the **Big Sur coast**, or **Lake Tahoe** if you choose it in the integration's
[options](options.md#view-from-the-windows). A room's windows look out on one view between
them, as through openings in one wall, each on the part behind it, so a shade drawn half way
down hides half of its part. The page behind the rooms takes the photograph's colors, deep in
Home Assistant's dark theme and pale in its light one: the hub's name, the temperature and the
weather at the top with the forecast beside them, then the whole-house buttons and each room on
glass.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/sidebar-view-dark.jpg">
  <img src="../images/sidebar-view-light.jpg" alt="Norman Shades in Home Assistant's sidebar on a sunny morning: the hub's name, 66 degrees and Sunny with the count of shades, the forecast for the next hours beside them, and the refresh and settings buttons; then the Privacy, View and Favorite buttons and the Bedroom, Guest Room, Kitchen, Living Room and Study on glass, each with its open, stop and close buttons and its windows. Through the open windows is the Big Sur coast by day, each window showing its own part of it. The bedroom's shades are navy and sand, the study's shutter oak, and the bedroom's windows are divided six over six while the living room's have no bars." width="720">
</picture>

*The sidebar page on a sunny morning, on a desktop: in the light theme, or the dark one if you
are reading this in a dark theme. Each room's windows look out on the coast between them.*

**Which photograph** follows your Home Assistant. The weather decides first, from a weather
entity ([which one](options.md#weather-for-the-view)): cloud, fog, rain, a thunderstorm and
snow each have a photograph of their own. Under a clear sky the sun decides, from `sun.sun`:
early morning, the day, the golden hour, sunset, dusk, twilight and a night of stars. A
photograph of rain or cloud was taken by day, so after sunset it is shown darker. One
photograph fades into the next as the weather and the light change.

**The forecast** sits beside the temperature on a wide screen and under it on a phone: now,
then the hours ahead from the same weather entity, each with its weather, its temperature and,
at 30% or more, its chance of rain or snow, with the night's icon once the sun is down. An
entity that forecasts only by the day shows the days ahead instead, each with its high and low,
and one with no forecast shows none. The hours follow the clock set in your Home Assistant
profile. To leave the weather off the page, the temperature and conditions with the forecast,
turn off **Show the weather** in the [options](options.md#show-the-weather); the house's counts
stay under the hub's name.

**It moves**, where the photograph itself can. The clouds drift and the water runs, by sliding
the photograph's own sky and water; the land stays still. Rain that is in the photograph falls,
lightning that is in it flickers, and its stars twinkle. Added to that, in the air: rain and
snow, fog, birds by day and bats at dusk, shooting stars on a clear night, and the moon on the
nights it is really up, with its real phase. The birds are the ones from the
[Light Control card](https://github.com/kedube/ha-light-control).

**Every picture is a real photograph**, cropped and resized and otherwise untouched. All
twenty-five were released by their authors under CC0 or are in the public domain, so the page
carries no credit; the repository's [`NOTICE`](../NOTICE) file credits every one, and the
integration's options link to it, from **View from the windows**. They ship with the integration, so the page needs nothing from the internet: only the
strip of each that the windows look out on, small enough that together they add under 1 MB.

A few things to know:

- **It needs WebGL 2 to move**, which every current browser and the Home Assistant apps have.
  Without it the windows show the photograph still, and the page works the same.
- **Turn the motion off** with **Moving view** in the [options](options.md#moving-view), or
  with **reduce motion** in your device's accessibility settings. With **reduce transparency**
  the glass is solid.
- **A slow device draws less.** If drawing takes too long, the view draws fewer pixels, and
  then holds the windows still.
- **It follows Home Assistant's light and dark theme**, the one set in your profile: deep
  colors, dark glass and white words in the dark theme, pale colors, light glass and dark
  words in the light theme. Set to **Auto**, it changes when your device does, at once and with
  no reload. The windows are the same either way: their trim darkens with the light outside,
  not with the theme. Like Home Assistant's own cards, the page goes by its dark mode, so a
  custom theme that has no dark mode of its own shows the light page.
- **Prefer the plain page?** Choose **None** for the view in the
  [options](options.md#view-from-the-windows). A card on a dashboard is always the plain
  one.

## Shade colors and divided lights

Each window is drawn in its blind's own color: a fabric for a shade (White, Ivory, Linen, Sand,
Taupe, Gray, Slate, Charcoal, Navy, Sage or Terracotta) and a paint or a stain for a Shutter
(White, Ivory, Gray, Black, Oak or Walnut). Every blind starts in the color the card has always
drawn, ivory for a shade and white for a Shutter.

Each window's glass is divided as the real one is, by its **divided lights**. A double-hung
window is named for its two sashes, upper over lower: Two over two is a cross, which every
window starts with as it always has; Four over four is two by two panes in each sash, and Six
over six three by two. "Over none" divides the upper sash alone: Two, Three, Four or Six over
none, above a plain lower sash. One over one is the meeting rail alone, across the middle. The
others are None, for a picture window; Two side by side, a bar down the middle; and Prairie, a
border of narrow panes round the edge.

To choose them, press the settings button (⚙) beside the refresh at the top of the sidebar
page, then **Shade colors** or **Divided lights**.

**Shade colors** shows each window's color on a swatch at its corner and its name beneath. Tap
or click a window to pick its color from a list; it is drawn in it straight away, against the
view. **Every shade**, in the bar that takes the whole-house buttons' place, colors them all at
once (Shutters, whose colors are paints, keep theirs), and **Done** goes back to the page.

**Divided lights** works the same way. The shades are drawn out of the way while you choose,
so each window shows its glass and its bars; tap or click a window to pick its pattern, or use
**Every window** to give them all one. Dragging a rail waits until you are done with either.

Both are kept on each blind, as its **Shade color** (or **Shutter color**) and its **Divided
lights** under Configuration on its device page, where they can be set too. So every user and
every device sees the same windows, and a card on a dashboard draws them as well. On a two-rail
shade the color is the blackout's; the light-filtering sheer stays white. See
[Shade color](entities.md#shade-color) and [Divided lights](entities.md#divided-lights).

## What it shows

The header is named after your **hub**, with the name it has in the Norman app, even if its
device has been renamed in Home Assistant, so two hubs are easy to tell apart. A dashboard card
showing the blinds of more than one hub is headed "Shades" instead. Under the name, a summary
line counts the shades, how many are open, any that are moving, and any low batteries.

Blinds are grouped by their Home Assistant **area**, which the integration seeds from the
hub's own room names, so the grouping matches the Norman app out of the box. Moving a blind to
a different area in Home Assistant moves it here too. Each room's blinds sit in a grid that
fits as many windows across as there is room for; on a wide card the rooms themselves sit side
by side, in columns.

| Element | Notes |
|---|---|
| Room heading | The area name, with **▲ ■ ▼** for the whole room and **⋯** for the room's presets, scenes and **Refresh**. Blinds with no area are grouped under "Unassigned", with the same. |
| The window | The blind, drawn where the hub says each rail is. **Drag a pull tab** to move that rail; the percentage shows above it as you drag, in steps of 10, and the position is sent when you let go. |
| Blind name | Click it to open the usual more-info dialog. |
| Battery | Beside the status: the battery icon, filled to the level, and the percentage. Amber at 30% and below, red at 15% and below. Click it for the battery's history. |
| **⟳** | Beside the battery: asks the blind to report in, through its **Request status** button. Nothing moves. Greyed out while that button is unavailable. See [Refreshing](#refreshing). |
| Status | "Open", "Closed", "40% open"; on a two-rail blind "Privacy" for the app's preset, or both rails, e.g. "Middle 70% · Bottom 30%". |
| While moving | The shade is drawn where it is **going**, a dashed line marks where the rail actually **is**, the status reads "Closing · 70%", and a **■ Stop** button appears on the window's corner until it arrives. |

A blind the hub has stopped reporting is greyed out, reads "Unavailable", and cannot be dragged.
It is drawn where the card last saw it, or raised if the card never has, and is left out of the
summary line's open and closed counts: with any blind unavailable the line never says "all
closed" or "all open".

A blind the hub has not heard arrive 3½ minutes after it was sent somewhere reads **"Not
confirmed"**, with no Stop button. It is drawn where it was sent, with the dashed line where the
hub last heard it. Either could be wrong. The blind may have missed the command, or carried it
out without the hub hearing its report: the hub keeps both values until the blind next reports
in, which can be hours. The blind's **⟳** (its **Request status** button) settles it.

3½ minutes is as long as the integration keeps checking and resending a move, and that check
asks a silent blind to report in ([Data updates](entities.md#data-updates)). So after a
command from Home Assistant this is rare; after one from the Norman app or a hub schedule,
nothing checks. Sending the blind a position from the card starts a new move, the position it
is drawn at included: drag its rail away and back, or press ↑ then ↓.

### Moving a blind

- **Mouse:** press anywhere on the window and the nearest rail follows the pointer. Where a
  two-rail blind's rails are together, press on the side of the tab you want.
- **Touch:** start on a rail's pull tab — a finger-sized area around it — or a Shutter's tilt
  rod, or a SmartDrape's leading edge. A swipe that starts anywhere else on the window scrolls
  the page instead, and so does one up or down a SmartDrape's edge, so scrolling past a row of
  windows does not move a blind.
- **Keyboard:** Tab to a rail, then ↑ / ↓ (10%), Page Up / Page Down (30%), Home (closed) and
  End (open); on a Shutter's tilt rod ↑ / ↓ move one stop, Page Up / Page Down three, and End
  goes to 100, past horizontal. The position is sent once you stop pressing keys, because the hub drops commands
  that arrive closer together than about 1.6 seconds. A key held with Alt, Ctrl or ⌘ moves
  nothing, so the browser's shortcuts, such as Alt+← for Back, still work.

A press that does not move sends nothing, so a mis-tap cannot move a blind. The drag follows
your finger's movement rather than jumping to where you pressed.

After you let go, the shade stays where you put it while the hub takes the command up. If the
hub has not reported that position as its target within 15 seconds, the window goes back to
what the hub reports, so a command the hub dropped is visible rather than hidden.

### Two-rail blinds

On a **two-rail** blind the window shows both fabrics, arranged the way the blind is: the
**light-filtering** fabric hangs from the headrail down to the **middle rail**, drawn
see-through so the view shows through it — bright by day, dark at night — and the **blackout**
hangs from the middle rail down to the **bottom rail**, drawn in the same ivory cloth as a
single-rail shade.

That is why the app's presets look the way they do:

| Preset | Rails | The window shows |
|---|---|---|
| **Best view** | both 100 | A clear window — both rails tucked under the headrail. |
| **Best privacy** | bottom 0, middle 100 | The **blackout** across the whole window, the light-filtering fabric stacked away. |
| Both down | both 0 | The **light-filtering** fabric across the whole window, the blackout stacked on the sill. |

Each rail has its own pull tab, and either one can be moved at any time: the **left** tab is the
middle rail, the **right** tab the bottom rail. They sit apart so that both can still be reached
when the rails are together — fully open, both down, or anywhere between. The middle rail always
hangs above the bottom rail, so a rail taken past the other carries it along, as it does on the
blind: pull the middle rail down from fully open and the bottom rail comes down with it; push
the bottom rail up past the middle rail and the middle rail goes up. Norman Shades sends one
command for the rail you moved, and the integration moves the other rail in the same command.

On a top-down/bottom-up blind the same two bands read as the open top and the covered bottom.

### Shutters

A Shutter is drawn as a plantation shutter in its window: a painted frame, a column of louvers
and the tilt rod down their middle. The louvers turn as they do on the shutter — flat and
overlapping when shut, nearly edge-on with the view between them when horizontal, and leaning
the other way past it. **Drag the tilt rod** up from shut to open them, on up to turn them past
horizontal, and down to bring them back: through the hub's eight stops, as the cover's tilt
(0 shut, 50 horizontal, 100 turned as far as they go the other way). The keyboard moves them a
stop per arrow, and the list layout's slider a stop at a time. The status reads "Closed",
"Open" at horizontal, and the tilt otherwise ("Tilt 25%", "Tilt 83%").

The room's open and close turn a Shutter's louvers along with every other blind; Stop sends
it none, since louvers take no stop.

### Roller shades

A Roller Shade is drawn as plain woven fabric hanging off a roll at the top of the window, with
brackets at each end and a weighted bar at the hem. The roll grows as the shade winds up onto
it: thickest fully open, thinnest fully down. **Drag the bottom bar**, as on any single-rail
shade.

### SmartDrapes

A SmartDrape is drawn as it hangs: fabric vanes on a sheer, from a track to the sill, drawn
sideways. Open, it is gathered to the side it stacks to — left, right, or half to each side
for a split drape, from the hub's `MSDStackType`, kept while the drape is unavailable — and
closed, it spreads across the window.
**Drag its leading edge** sideways: towards its stack opens it, away draws it across. The left
and right arrow keys move the edge the same way. A split drape has an edge on each half, and
both move together.

The vanes turn with the cover's tilt: flat and overlapping when closed, nearly edge-on when
open, with the view showing through the sheer between them. Dragging does not turn them; use
the blind's more-info dialog (click its name).

### Roman shades

A Roman Shade is drawn as Norman's flat fold with a batten back: a woven panel under a
fabric-covered head, with a seam at each batten. As the shade rises its bottom folds up into
soft horizontal folds above the hem, each lapping over the one below. They hang loose part way
up and pack tighter under the head fully open, where the stack still covers the top of the
window, as a real Roman shade's does. **Drag the hem**, as on any single-rail shade.

### PerfectSheer

A PerfectSheer is drawn as soft fabric vanes between two sheers, under a curved cassette. The
fabric rolls up into the cassette as the shade rises. With the shade fully down its vanes turn
with the cover's tilt: closed they meet in a soft wall of cloth, and open they narrow to bands
with the view through the sheer between them. Raised, they are drawn closed, as the shade
closes them before it rolls up. **Drag the bottom rail** to raise or lower it. Dragging does
not turn the vanes; use the blind's more-info dialog (click its name).

### The view

On the sidebar page each window looks out on [a real photograph](#the-view-from-the-windows),
moving, and the window's trim darkens with the light outside.

On a dashboard, and on the sidebar page with its view turned off, the window's view follows the
sun (`sun.sun`): blue sky by day, a warm low sun near sunrise and sunset, dusk, and a night sky
with a moon. On a dark theme the window's trim darkens too. The shade itself is drawn entirely
in CSS — no images — in both, so it stays sharp on any screen and scales with the window.

With **reduce motion** turned on in your device's accessibility settings, a shade goes straight to
its new place instead of sliding, and a moving rail's pull tab shows it in the accent colour
instead of pulsing. With **reduce transparency**, the see-through fabrics are drawn without their
soft blur.

### Whole-room control

Each room heading carries **▲ ■ ▼** of its own, acting on every blind in that room at once —
including the middle rails of two-rail blinds, so "close the bedroom" puts both rails down.
**▲** and **▼** are one service call per press, and one command to the hub per blind, paced like
any other: **▲** goes to each blind's bottom rail, which takes a two-rail blind's middle rail up
with it, and **▼** to a two-rail blind's middle rail, which takes its bottom rail down.

**■** cannot wait its turn blind by blind — in a room of six the last stop would go out eight
seconds late. It goes through [`norman.room_command`](services.md#chosen-blinds) with the blinds
under the heading: a room of the hub's that they make up gets the room's one stop, which the hub
carries to every blind at once, and any other blind its own.

On a dashboard, `hide_room_controls: true` gives plain headings instead. The buttons live in
the heading, so `hide_room_names: true` removes them too — there is nowhere left to put them,
and the rooms run together as one grid.

These buttons fan out over Home Assistant's cover entities, so **close** puts *both* rails of a
two-rail blind down, which leaves the light-filtering fabric across the window. That is not the
same as the Norman app's **Best Privacy**, which raises the middle rail fully and lowers the
bottom rail — the blackout across the window.

### The app's room buttons

The **⋯** at the end of each room heading folds out the app's own three for that room, then
the room's scenes, then the room's [**Refresh**](#refreshing). On a dashboard,
`hide_room_presets: true` removes the three and the scenes, and the **⋯** stays with only
Refresh in it; add `hide_refresh: true` as well and there is no **⋯** at all.

| Button | Does |
|---|---|
| **Privacy** (Best privacy) | Bottom rail to 0, middle rail to 100 |
| **View** (Best view) | Both rails to 100 |
| **Favorite** | The room's stored favorite position |

These send the hub's own room verbs through the
[`norman.room_command`](services.md#chosen-blinds) action, naming the blinds under the heading:
a room of the hub's that they make up gets one request for the room, not one per blind, so it
behaves exactly as the app does, and any other blind gets the preset on its own. So the presets
reach exactly the blinds you see, even after an area is renamed or a blind moved to another, and
blinds in no area get them too. Favorite has no Home Assistant equivalent and is only reachable
this way. Each button flashes when pressed, since the blinds take a while to answer.

**Scenes** saved in the Norman app for the room follow the three, one button each in name order;
a room without scenes shows only the three. A button runs its scene: one request to the hub, then
every blind the scene moves is checked ([Scenes](entities.md#scenes)). It is greyed out while
the scene is unavailable. A scene shows under the area it is in, which is its room's unless you
move it. Scenes hidden in Home Assistant are left out, and so are scene groups, which act on
several rooms.

### The whole house

The same three buttons sit in the header, where they move **every** blind on the hub, followed by
the hub's **scene groups** and preceded by the whole house's [**⟳**](#refreshing). In the
sidebar they sit in a row of their own beneath the header, which stays at the top as you scroll.
Only on a really narrow card — under about 300 pixels — do the three shrink to their icons. On a
dashboard, `hide_home_controls: true` leaves the header plain.

| Button | Does |
|---|---|
| Best privacy | Every blind: bottom rail to 0, middle rail to 100 |
| Best view | Every blind: both rails to 100 |
| Favorite | Every blind to its own stored favorite |

Like the room presets these go through `norman.room_command`, but with no room at all — the hub
treats a command with no scope as "everything", so it is one request for the house however many
blinds you have. These are the same three buttons the app's own **All Rooms** screen sends.
Because they are the hub's own verbs this is not a fan-out and needs no room-name match.

They deliberately carry the app's names rather than open/close arrows. **Best privacy** is not a
close: it raises the middle rail fully, so a two-rail blind ends with the blackout across the
window rather than the light-filtering fabric.

All three work on single-rail blinds as well as two-rail ones — a capture of the app driving a
single-rail shade shows it sending the same three verbs unchanged.

**Scene groups** saved in the Norman app — room scenes in several rooms, run together — follow the
three, one button each in name order; with none, there is nothing after the three. A button runs
its group: one request to the hub, then every blind its scenes move is checked
([Scenes](entities.md#scenes)). The buttons keep their names on a narrow screen and wrap instead,
since one scene's icon looks like another's. Like a room's scenes, a group's button is greyed out
while the group is unavailable, and groups hidden in Home Assistant are left out.

There is no house-wide **stop** here: the hub took an unscoped stop in a direct test, but
stopping motors in several rooms at once has not been tried. Use a room's stop, or the **■ Stop**
on a moving blind; the hub's **All blinds stop** button and `norman.room_command`'s `stop` with
no room send the unscoped one.

### Refreshing

A refresh asks blinds to report in — battery, position and last seen — and moves nothing. There
is one for each blind, each room and the whole house:

| Button | Where | Does |
|---|---|---|
| **⟳** | Beside each blind's battery | Presses the blind's **Request status** button. |
| **Refresh** | In each room's **⋯** | Presses the **Request status** button of every blind the card shows in the room, in one call: one status request per blind, paced through the hub's command queue, as the room's own **Refresh blinds** sends. It follows the card's rooms, which are areas, so it works for "Unassigned" and for an area renamed since. |
| **⟳** | In the header, before the whole-house presets | Sends `norman.room_command` with `refresh` and no room: one request, which reaches every blind on the hub. |

The icon turns once when pressed, to show the request went. The answers arrive as the blinds
report in, and the card redraws with each: a single blind's within seconds, a room's or the
whole house's over up to a couple of minutes. Measured on real hardware: an unscoped request
reached all 13 blinds on one hub within two minutes. A second press of the same button within 5
seconds does nothing, since each press queues more requests at the hub and repeats only delay
the answers.

With more than one hub, a card with no `config_entry_id` sends the header's refresh to each
hub with blinds on the card, as it does the presets. A room's Refresh needs no hub: it presses
the blinds' own buttons.

Norman Shades does not offer the hub's and rooms' **Report battery levels (may close shades)**
buttons.

On a dashboard, `hide_refresh: true` removes all three. `hide_home_controls: true` removes the
header's with the presets, and `hide_room_presets: true` leaves each room's **⋯** with only
Refresh in it. A room's Refresh is in its heading, so `hide_room_names: true` removes it along
with the room's presets; each blind's **⟳** and the header's stay.

## On a dashboard

Norman Shades is also a card you can put on a dashboard, beside your other cards or with some of
it turned off. The integration registers the card itself, so there is nothing to install. After
setting up the integration (and one Home Assistant restart, if you had just installed the
integration itself):

1. Open the dashboard you want it on and enter edit mode.
2. **Add card**, then search for **Norman Shades**.
3. Save. There is nothing to configure; the card finds your blinds by itself.

In **YAML mode** dashboards the resource list is not writable by an integration, so add it
once under your `resources:` as a JavaScript module — the log line at startup names the exact
URL, which is `/norman/norman-shades-card.js?v=<integration version>`. The sidebar needs none
of this.

### Options

These change the card on a dashboard; the sidebar always shows everything. Every option is
optional, and the card works with none of them.

```yaml
type: custom:norman-shades-card
title: Upstairs            # omit to use the hub's own name
config_entry_id: <id>      # only with more than one hub: show just this one
hide_picture: false        # list layout: a slider per rail instead of the windows
hide_battery: false        # hide the battery readings
hide_room_names: false     # one grid instead of room headings
hide_room_controls: false  # remove the open/stop/close from each room heading
hide_room_presets: false   # remove each room's presets and scenes (its ⋯ keeps Refresh)
hide_home_controls: false  # remove the whole-house presets, scene groups and ⟳ from the header
hide_refresh: false        # remove every refresh: each blind's ⟳, each room's and the header's
rooms:                     # only these areas, in this order
  - Master Bedroom
  - Den
default_room: Unassigned   # heading for blinds with no area
bottom_label: Bottom rail  # rename the rails (the status line uses the first word)
middle_label: Middle rail
```

`title`, the hub and every `hide_*` option above, `hide_refresh` included, are also available in
the card's visual editor.
The header names the hub as the Norman app does, even where its device has been renamed in Home
Assistant; until the hub has given its name, Home Assistant's name for it is used.
`title` replaces the hub's name in the header, and `title: ""` leaves no heading text at all;
the visual editor keeps it while other options change, and emptying its title field gives the
hub's name again. A card added before v0.30 may already have `title: Shades` saved in its
config — the card picker used to supply that automatically. Remove the `title` line to get the
hub name.

With more than one hub, a card with no `config_entry_id` shows every hub's blinds together,
under the heading "Shades". Its room presets go to each hub the room's blinds are on, and its
whole-house presets and **⟳** to each hub with blinds on the card, one request per hub.
Unavailable blinds do not count while others are available, so a hub that is not set up, whose
blinds show as unavailable, is left out. When every one of them is unavailable the request still
goes to their hubs, and the error says what is wrong with them. To give each hub a card of its
own, pick the hub in the visual editor, which fills in `config_entry_id` for you. The sidebar
already has one entry per hub.

### List layout

For a compact card with a slider per rail instead of the windows:

```yaml
type: custom:norman-shades-card
hide_picture: true
```

The sliders drive the integration's `number` entities, so they move in the same 10% steps as
those entities and never disagree with the covers. A slider moved with the arrow keys sends its
position once you stop pressing them, as a window does. Each row keeps its battery and **⟳**.
A row's state shows beside its name only while the blind is moving, its move is not confirmed,
or it is unavailable. Each slider is named for its blind, and its rail on a two-rail blind, for
screen readers.

## Building your own instead

Norman Shades is a convenience, not a requirement — everything it does is available from Home
Assistant's own cards, since the integration exposes plain covers, numbers, buttons, and
sensors. A tile card with a position feature gives one blind a slider:

```yaml
type: tile
entity: cover.living_drape_bottom_rail
features:
  - type: cover-open-close
  - type: cover-position
```

And the rail sliders are ordinary `number` entities, so they work in any card that takes one:

```yaml
type: entities
entities:
  - number.living_drape_bottom_rail_position
  - number.living_drape_middle_rail_position
  - sensor.living_drape_battery
```

## Checking which version you are running

Norman Shades takes its version from the URL the integration serves it at, so it always reports
the build the browser actually loaded rather than a number compiled into the file. On load it
prints one line to the browser console (⌥⌘I, or F12, then Console):

```
 NORMAN-SHADES-CARD  v0.19
```

That should match the **Version** shown on the Norman entry under **Settings → Devices &
services**. If it is lower, the browser is running a cached copy — hard-refresh the page. If
it says `unknown`, a dashboard resource was added by hand without the `?v=` stamp; the card
still works, but it can no longer be cache-busted on upgrade, so re-register it with the stamp.

A [diagnostics download](../README.md#diagnostics) reports the same comparison under
`frontend`, as `integration_version`, `registered_versions`, and a `version_matches` flag —
useful when attaching to an issue, since it does not depend on the reporter's browser.

## Troubleshooting

**There is no Norman Shades in the sidebar.** Check that **Show Norman Shades in the sidebar**
is on in the integration's options, and that the hub's entry is loaded: the sidebar entry is
added when the hub is set up, so a hub that was unreachable at startup adds it once it
connects. Then refresh the browser. A [diagnostics download](../README.md#diagnostics) lists the
sidebar entries the integration added, under `frontend` as `sidebar_panels`.

**Norman Shades is not in the "Add card" list.** Hard-refresh the browser (⇧ and reload) — the
resource is registered at startup, and a tab open from before will not have it. If it is still
missing, check the log for `Registered the Norman shades card` and look under
**Settings → Dashboards → ⋮ → Resources** for `/norman/norman-shades-card.js`.

**"Custom element doesn't exist".** The browser has an older copy cached, or two resource
entries point at the card. The integration repoints stale entries on every start, so a restart
plus a hard refresh usually clears it. A [diagnostics download](../README.md#diagnostics)
reports the version the card should be and what Lovelace actually has registered, under
`frontend`.

**A blind is missing.** Norman Shades lists blinds that have a Norman cover entity
which is not hidden or disabled. Check the blind's entities on its device page.
