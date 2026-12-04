# Entities

Per blind the integration creates a **cover** (two for two-rail blinds), a **position slider**
per rail, a **color** and **divided lights** for its window, six to eight **buttons** depending on the product,
four **diagnostic sensors**, and a **connection** sensor, all on one **device**. The hub gets a device of its own carrying four
diagnostic sensors, a pairing-mode sensor, a push-updates sensor, a slider per rail for every
blind at once, and nine buttons. Each of the hub's
**rooms** gets a device too, with a slider per rail and eight buttons that act on the whole room
([Rooms and the whole house](#rooms-and-the-whole-house)).

| | Per blind | Per room | On the hub |
|---|---|---|---|
| Cover | Bottom rail (Louvers on a Shutter); Middle rail on two-rail blinds | — | — |
| Number | Bottom rail position (not on a Shutter); Middle rail position on two-rail blinds | Bottom rail position, Middle rail position, when a blind in the room has that rail | All blinds bottom rail position, All blinds middle rail position |
| Select | Shade color (Shutter color on a Shutter), Divided lights | — | — |
| Button | Best privacy, Best view, Favorite position, Jog up, Jog down, Request status; Calibration\* on every type but a SmartDrape; Find top\* on dual-rail cellular shades | Stop, Best privacy, Best view, Favorite position, Jog up, Jog down, Refresh blinds, Report battery levels (may close shades) | All blinds best privacy, All blinds best view, All blinds favorite position, All blinds stop, All blinds jog up, All blinds jog down, Refresh blinds, Report battery levels (may close shades), Start pairing |
| Sensor | Battery, Last seen, Signal strength\*, Firmware version\* | — | MAC address, Time zone, Wi-Fi network, Wi-Fi signal\* |
| Binary sensor | Connection | — | Pairing mode, Push updates |

\* disabled by default; enable from the entity's settings.

<img src="../images/blind-device.png" alt="A two-rail blind's device page in Home Assistant, showing the Controls, Configuration and Diagnostic sections and the Activity timeline." width="820">

*Everything in that table, on one blind's device page. **Controls** holds the covers and
sliders, **Configuration** the five buttons that move or set something with the blind's color
and its window's divided lights, and **Diagnostic** the sensors plus the Request status button —
Home Assistant sorts them by the entity category each one declares.*

## Devices

| Device | Identifiers | Notes |
|---|---|---|
| Hub | `norman` / `hub_<entry id>` | Named as in the Norman app (for example "ShadeAuto Hub"); model and firmware from the hub (`NienMadeHub`, 6.x); configuration URL is the hub's base address; the MAC address is attached as a network connection when it can be resolved (see below). |
| Room | `norman` / `room_<entry id>_<RoomID>` | Named after the room in the Norman app, model "Room", suggested into the area of the same name so its controls sit beside its blinds on the area's page; `via_device` links it to the hub. One per room that holds a blind or a scene. |
| Blind | `norman` / `<PeripheralUID>` | Named after the blind's name in the Norman app; model is the Norman app's product name for its `ModuleType` and `ModuleDetail` — "Shutter", "Cellular Shade", "Cellular Shade (dual rail)", "Roller Shade", "Roman Shade", "PerfectSheer" or "SmartDrape" (see [Cover entities](#cover-entities)); a type the app does not know is "Window covering" with the hub's `ModuleType/ModuleDetail` as model id; `via_device` links it to the hub; `sw_version` is the version the app shows (see [Firmware](#firmware-version)); the serial number is the `PeripheralUID`, which the Norman app shows in hexadecimal; the suggested area is the hub's room name. |

The device page therefore mirrors the app's blind details: room (area), battery (sensor),
version, module type (model id), and serial number.

Renaming a blind, a room or the hub in the Norman app renames the device here too (the hub
announces the edit and the integration re-reads the names). A name set in Home Assistant is kept; the
app's name shows underneath it as the device's original name. Room changes update the
*suggested* area only, which Home Assistant applies when a device is first created.

## Cover entities

The hub's `ModuleType`, and for some types its `ModuleDetail`, decide what kind of cover a
blind gets. The table is the Norman app's own (ShadeAuto 0.8.33): the controls it shows each
product and the values it sends. 32/2 and 33/3 are verified on real hardware, and 48/1 and
80/1 were seen in issue #2; the rest follow the app alone.

| `ModuleType` / `ModuleDetail` | Product | Cover entities | Device class | Features |
|---|---|---|---|---|
| 33 | Cellular Shade (dual rail: day/night) | two-rail: the **primary** cover, plus a **Middle rail** cover | `blind`, `shade` | primary: open, close, set position, stop, open tilt, close tilt, set tilt position, stop tilt. Middle rail: open, close, set position, stop |
| 32 / 3–5 | Cellular Shade, top-down/bottom-up | as 33; the middle rail is the top rail | `blind`, `shade` | as 33 |
| 32 / 0, 2 | Cellular Shade | single-rail | `shade` | open, close, set position, stop |
| 48, 49 / 1 | Roller Shade | single-rail | `shade` | open, close, set position, stop |
| 48, 49 / 2 | Roman Shade | single-rail | `shade` | open, close, set position, stop |
| 48, 49 / 3 | PerfectSheer | one cover: the shade, and its vanes as tilt | `shade` | open, close, set position, stop, open tilt, close tilt, set tilt position, stop tilt |
| 80 / 1 | SmartDrape | one cover: the draw, and its vanes as tilt | `curtain` | as PerfectSheer |
| 1 | Shutter | one cover, **Louvers** | `shutter` | open, close, open tilt, close tilt, set tilt position |
| other | — | treated as two-rail; a warning asks for a report | `blind` | as two-rail |

48 and 49 are two generations of the app's roller module (MRS1 and MRS2), named alike.

**Two-rail blinds are two covers.** Each is named for the rail it drives: **Bottom rail** and
**Middle rail**, so a blind called "Living Drape" has entities named "Living Drape Bottom rail"
and "Living Drape Middle rail". The middle rail (`cover.<blind>_middle_rail`) is: on a
day/night shade the second fabric, and on a top-down/bottom-up shade the top rail. The
integration does not need to know which of those it is: it drives the rail, and the product
decides what the rail means. The primary cover also exposes the middle rail as *tilt*; for
shades, use the Middle rail cover, whose slider means the same thing it means in the Norman
app. Both read the same hub values, so they never disagree. The `nudge_position` action works
on either; on the Middle rail cover it nudges the middle rail.

The two rails of a shade hang one above the other, so a command that would take one past the
other carries the other along.

**A SmartDrape is one cover.** The hub reports it in the same two fields as a two-rail shade,
but they mean how far the drape is drawn (`BottomRailPosition`, the cover's position) and how
its vanes are turned (`MiddleRailPosition`, the cover's tilt). Those are independent: opening
the drape leaves the vanes as they are, and turning the vanes does not move the drape. It gets
no Middle rail cover or slider, since its tilt already is one.

The vanes take seven positions and nothing else — the app sends only 0, 17, 33, 50, 66, 83 and
100 — and they are open at 50 and closed at both ends, turned opposite ways. So the tilt is how
open they are: **0, 33, 67 or 100**, with either closed end reading 0. A tilt set here goes to
the nearest of those, closing towards 100 (where Best privacy puts them): tilt 100 sends 50,
67 sends 66, 33 sends 83 and 0 sends 100. A nudge moves at least one stop. The `stack`
attribute says which side the drape gathers to when open (`left`, `right` or `split`), from the
hub's device list; Norman Shades draws it there.

**A PerfectSheer is one cover.** The bottom rail is the shade and the middle rail the vanes
between its two sheers, 0 closed to 100 open, as the tilt. The vanes open only with the shade
fully lowered, and the app draws them only then. A tilt sent with the shade raised is accepted
by the hub and then dropped, so a tilt that opens the vanes lowers the shade first. Raising the
shade closes them. Closing the vanes leaves the shade where it is.

**A Shutter is one cover, named Louvers.** It has no rails: the hub reports its louvers as
`Position` 0–7 — 7 fully closed, 3 horizontal, and 0 as far as they turn the other way, which
still lets light in. The tilt is their whole turn, in the hub's eight stops, with **50
horizontal**:

| `Position` | 7 | 6 | 5 | 4 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|---|---|---|---|
| Tilt | 0 (shut) | 13 | 25 | 38 | 50 (horizontal) | 67 | 83 | 100 |

There are four stops between shut and horizontal and three beyond it, so the steps are
uneven. A tilt set here turns the louvers to the stop nearest it, on either side of
horizontal. Open and close turn the louvers too (horizontal and shut), so "open the shutters"
does what it says; open tilt turns them horizontal as well, to 50 rather than 100. The
`louver_position` attribute carries the hub's own 0–7 value. A Shutter has no stop and no
position sliders.

Verified on real hardware ([issue #7](https://github.com/kedube/ha-norman/issues/7),
PerfectTilt shutters): Positions 7 to 3 turn the louvers from shut, tilted up, to horizontal,
and with 1.00 (2026-11-21) a tilt of 100 turns them past horizontal to Position 0 and a tilt
of 50 back to horizontal.

**Upgrading from the fallback.** A blind whose `ModuleType` was unmapped was given two-rail
entities. Once its type is mapped as something else, the Middle rail cover and the sliders it
no longer has are deleted from the entity registry at startup, so they do not linger as "no
longer provided" or show up in Norman Shades as a second fabric.

Entity ids are derived from the blind's name in the Norman app and the entity's own name,
prefixed with the blind's area on Home Assistant 2026.9 and newer. A two-rail blind called
"Living Drape" in the hub's "Living Room" gets `cover.living_room_living_drape_bottom_rail` and
`cover.living_room_living_drape_middle_rail`. Home Assistant keeps the id an entity was first
given, so existing installs may have shorter ids such as `cover.living_drape`. A peripheral the
hub reports status for but does not list by name gets `Norman <uid>`.

| Property | Source | Notes |
|---|---|---|
| State | bottom rail | `closed` when the position is 0, otherwise `open`; `unknown` if the hub has not reported a position. A Shutter is `closed` only at `Position` 7. |
| `current_position` | `BottomRailPosition` | 0 = closed, 100 = open, matching Home Assistant's convention. |
| `current_tilt_position` | `MiddleRailPosition`; a Shutter's `Position` | Two-rail blinds: the middle rail, 0–100. PerfectSheer: how open the vanes are. SmartDrape: how open the vanes are, in their stops. Shutter: where the louvers are in their turn, 0 shut, 50 horizontal, 100 at `Position` 0 (see above). |
| `target_position` (attribute) | `TargetBottomRailPosition` | Where the bottom rail is heading. Equal to `current_position` when idle. |
| `target_tilt` (attribute) | `TargetMiddleRailPosition`; a Shutter's `TargetPosition` | Where the tilt is heading, in the same terms as `current_tilt_position`. |
| `louver_position` (attribute) | `Position` | Shutter only. The hub's own 0–7. |
| `stack` (attribute) | `MSDStackType` | SmartDrape only. The side it gathers to when open: `left`, `right` or `split`. |

A cover reads **opening** or **closing** while the hub has a target for its rail that the rail
has not reached: from when the hub first shows the target until the blind reports it is there,
for at most 3½ minutes, as long as a move is checked and resent. A blind that missed a command
leaves the hub showing the target until it next reports in, which can be hours, so past that
the cover reads open or closed again. A blind can report its arrival a minute or more after it
stops, unless the move's check asks it first. The Middle rail cover follows the middle rail,
and a Shutter its louvers: opening while they turn towards horizontal, from either side, and
closing while they turn away from it.

### Availability

A cover (and each of its sensors) is **unavailable** when:

- the last refresh of the hub failed (the hub is unreachable), or
- the hub's status no longer lists that peripheral (it was removed or is not responding).

It becomes available again automatically on the next successful refresh.

### Data updates

**Move watchdog.** A blind can answer a move with `Error 0` and then not move: the hub keeps
reporting the old position with the new target, indefinitely, until the blind next reports in
(one blind sat at middle 0 with target 100 for twelve minutes on 2026-09-18). Nothing the hub
says at the time tells a delivered command from a dropped one, so every move and every preset
press (Best privacy, Best view, Favorite) is followed by a check that runs in the background —
it never holds up the next command.

- The check listens to the updates the hub pushes anyway. As soon as the blind reports it has
  moved towards where it was sent, the check ends; a blind that moves costs no extra requests.
  A rail within one point of where it was sent counts as there: two shades sent to 25 reported
  25 and 24, and one sent there again from 24 may have nothing to move.
- A blind still silent after 60 seconds is asked to report in (a `StatusRequest`). If its
  answer shows it never moved, the command is sent again, with a warning in the log — up to
  three sends in all. The answer also corrects a blind that did move but whose report the hub
  missed: on 2026-10-12 one closed for Best privacy while the hub showed it open, heading for
  closed, for two hours, until it was asked.
- A newer command from elsewhere ends the check. The Norman app's commands go to the hub
  without passing through Home Assistant, and the hub shows a command's target as soon as it
  accepts it, before the blind reports in. So once the hub has shown the target Home Assistant
  sent, a different target before the blind has reported in is a newer command, and the check
  ends without sending anything, with an info line in the log. Without this, a blind stopped in
  the app and sent back to where it started looked as if it had never moved, and the command
  went again. A blind whose status has no `Timestamp` is always chased, because for it a
  report-in at its old position looks the same as a new command.
- So does a blind sent elsewhere at its remote. A Norman remote talks to the blind directly: the
  hub hears nothing until the blind reports in where it stopped, and its target follows it
  there. A blind that misses a command stays silent, while one that hears a command reports in
  when it is done. So a report-in that Home Assistant did not ask for, not nearer where the
  blind was sent, ends the check too, with an info line in the log. A blind that heard the
  command and would not move reads the same, and is not sent it again either. The report-in has
  to arrive before the check asks the blind to report in, 60 seconds after the command. A blind
  back where it started that has not reported in by then answers from there, exactly as one that
  missed the command does, and is sent the command again. Neither a blind the hub showed still
  heading for an earlier target when the command went out (its report-in may be that move
  ending) nor one whose status has no `Timestamp` is let off this way. The answers to a refresh
  from Home Assistant do not count, but a refresh in the Norman app during the check reads as a
  move at the remote.
- A blind that ignores all three is logged as a warning naming it (Settings → System → Logs)
  and fires a `norman_command_failed` event, which an automation can turn into a notification.
  It is not raised in Repairs: one command going unanswered is not something you have to fix,
  and a flat battery already shows on the blind's battery sensor.

For a preset, the check aims at the position the hub records when it accepts the command. It
has to read that straight away: once the blind reports in, the hub replaces its target with
wherever the blind actually is. A new move, preset or jog for the same blind replaces the check
and a stop cancels it.

Commands go to the hub one at a time, 1.6 s apart by default, because it drops commands sent
closer together ([Options](options.md)). A stop goes ahead of every other command waiting, and
a command whose blind a stop or a newer command took over while it waited is not sent at all.
After a stop, a jog or a preset, the next move of a blind reads the hub first, so a two-rail
blind's other rail is sent where the blind actually stopped
([`control`](NORMAN_API.md#post-nmv1control)). A blind not heard from since it stopped is given
up to 10 seconds to report where; a stop, a jog or a preset in that time drops the move, and a
scene waiting for it leaves that blind out and sends its other blinds one by one.

A room-wide or hub-wide preset (a room's or the hub's Best privacy, Best view or Favorite
button, or `norman.room_command`) goes to every blind in one request, which the hub carries
to each blind itself. Every blind it reaches is then checked as if it had been sent the
preset on its own, and a blind that ignores it is sent the preset on its own, addressed by its
room and group as the app addresses one blind. A blind the hub lists in no room is not
checked. Room and hub-wide stop and jog have nothing to check. Every one of these replaces
the check of each blind it reaches: left running, that check would take the blind's new
heading for a move that never arrived, and send the move again. The room and hub-wide
**sliders** are checked the same way, blind by blind: a blind that ignores the room's request
is sent the move on its own ([Rooms and the whole house](#rooms-and-the-whole-house)).

The event's data, for automations that want to notify someone or try something else:

| Field | Value |
|---|---|
| `device_id` | the blind's Home Assistant device id |
| `peripheral_uid` | the blind's hub id |
| `name` | the blind's name on the hub |
| `attempts` | how many times the command was sent (3) |
| `bottom_rail_position`, `middle_rail_position` | where it was sent (`middle_rail_position` is `null` on a single-rail blind; both are `null` on a Shutter) |
| `louver_position` | a Shutter's `Position` it was sent to, 0–7; `null` on every other blind |

Updates are pushed. The integration holds a long-poll open to the hub and refreshes every
cover whenever the hub reports a change, including changes made with a remote or the Norman
app. It also refreshes after every command it sends and every time the long-poll is
reconnected. A read that fails is tried again every 15 seconds until the hub answers, and the
covers are unavailable until then.

The long-poll is reconnected every 5 minutes, so a notification that goes missing leaves a
blind out of date for 5 minutes at most. There is no poll on top of that
([options.md](options.md#polling-and-wake-sweeps)).

Re-reading the hub does not help a blind whose radio sleeps. The hub only hears from a battery blind when
it wakes -- after a day of silence its [Connection](#connection) sensor turns off, though a
command still wakes it and works -- and until then the hub's own copy of its position is out
of date, so re-reading that copy changes nothing. A stale position makes `is_closed` answer
about the past, which quietly breaks automations that check state before acting ("close it if
it isn't closed"). **Request status**, or **Refresh blinds** for a room or the hub, has the
blind report in.
See [docs/NORMAN_API.md](NORMAN_API.md#post-nmv1notification) for the mechanics.

**Best privacy** and **Best view** are the app's own buttons, per blind: privacy puts the
bottom rail at 0 and the middle rail at 100 (closed for privacy, sheer fabric still open), and
view opens both. They send the hub's `Switch` verb addressed at the single blind by its room
and group, exactly as the app does, so the positions are the hub's rather than this
integration's idea of them. On a PerfectSheer both close the vanes: privacy lowers the shade
and view raises it.

[Norman Shades](dashboard.md), in the sidebar, puts all of this on one screen, grouped by room.

## Position sliders

| Entity | Rail | Range |
|---|---|---|
| Bottom rail position | `BottomRailPosition` | 0–100%, in steps of 10. Every blind but a Shutter. |
| Middle rail position | `MiddleRailPosition` | 0–100%, in steps of 10. Two-rail blinds only. |

These are `number` entities and they read and write exactly what the covers do, so the two
never disagree. They exist because Home Assistant renders a cover as up/stop/down buttons in
most places and keeps its position slider in the more-info dialog, whereas a `number` renders
as a slider wherever you put it — closer to the Norman app, and easier to drive from an
automation or a voice assistant ("set the bedroom shade to 30").

The 10% step is a usability choice, not a hub limit: the hub accepts any whole percentage. For
finer movement use the **Jog** buttons (the motor's own fine-tune) or the
[`nudge_position`](services.md#normannudge_position) action, which takes any step from -100 to
100.

They sit in the device page's **Controls** group beside the covers, so a two-rail blind shows
its two covers and its two sliders together, with the buttons below the divider.

## Shade color

| Entity | Blinds | Colors |
|---|---|---|
| Shade color | every blind but a Shutter | White, Ivory (the default), Linen, Sand, Taupe, Gray, Slate, Charcoal, Navy, Sage, Terracotta |
| Shutter color | a Shutter | White (the default), Ivory, Gray, Black, Oak, Walnut |

What the real shade looks like, so the [Norman Shades card and page](dashboard.md#shade-colors-and-divided-lights)
draw it in its own color: a fabric for a shade, a paint or a stain for a Shutter. On a two-rail
shade the color is the blackout's; the light-filtering sheer stays white. Choose it here, under
the device page's **Configuration**, or from the settings button at the top of the Norman
Shades page in the sidebar, which sets these same entities.

The hub keeps no color for a blind, so nothing is sent to it. Home Assistant keeps the choice
and restores it at start, and the select stays available while the hub is out of reach, so the
shades keep their colors then. The defaults are the colors the card has always drawn. Hiding
the select keeps the shade's color on the card; disabling it draws the shade in the default.

## Divided lights

| Entity | Blinds | Patterns |
|---|---|---|
| Divided lights | every blind | None, One over one, Two side by side, Two over none, Two over two (the default), Three over none, Four over none, Four over four, Six over none, Six over six, Prairie |

How the glass of the blind's window is divided, so the
[Norman Shades card and page](dashboard.md#shade-colors-and-divided-lights) draw its glazing
bars as the real window has them. A double-hung window's pattern is named for its sashes,
upper over lower, with its meeting rail across the middle: two over two is a cross, four over
four two by two panes in each sash and six over six three by two, and "over none" divides the
upper sash alone, above a plain lower one. One over one is the meeting rail alone. The others
are none, for a picture window; two side by side, one bar down the middle, for a pair of
casements; and Prairie, a border of narrow panes round the edge. Choose it here, under the
device page's **Configuration**, or from the settings button at the top of the Norman Shades
page in the sidebar, which sets these same entities.

Like the color, it is Home Assistant's alone: nothing is sent to the hub, the choice is restored
at start, and the select stays available while the hub is out of reach. Two over two is the
glass the card has always drawn. Hiding the select keeps the pattern on the card; disabling it
draws the window two over two.

## Buttons

One press is one verb sent to the hub for that blind (see
[docs/NORMAN_API.md](NORMAN_API.md#control-verbs)), followed by a status re-read so the cover
catches up with the motor.

The five everyday buttons that move or set something are **enabled** but carry Home Assistant's
*configuration* entity category. That is a layout choice rather than a statement about how often they are used: the device page lists
uncategorised entities first, sorted by entity id, so leaving the buttons uncategorised placed
them between a two-rail blind's two covers. With them categorised, the bottom-rail and
middle-rail covers stay side by side at the top of the page and the buttons follow the
divider. Being categorised also keeps them off auto-generated dashboards; add them to a
dashboard by hand if you want them there.

| Button | Hub verb | Notes |
|---|---|---|
| Best privacy / Best view | `Switch: 0` / `Switch: 1` | The app's own buttons, addressed at this blind by its room and group. Privacy is bottom rail 0 with the middle rail at 100; view opens both. On a PerfectSheer both close the vanes, and privacy lowers the shade and view raises it. Blinds paired to the same remote channel move together on each one's buttons, and the integration logs a warning when it finds them. |
| Favorite position | `Favorite: 0` | Moves to the favorite stored in the blind, addressed the same way. Works on both rail types. |
| Jog up / Jog down | `MotorFineTuneToUp` / `…Down: 170` | One small motor step, addressed by `PeripheralUID`. The app uses it while setting limits and as the Fine-tune step of calibration, tapping it repeatedly to inch a rail into place. Independent of position targets, and the hub reports no position change until the motor settles. |
| Request status | `StatusRequest: 0` | Asks this one blind to report in; nothing moves. Filed under **Diagnostic**, next to the sensors it refreshes. A battery blind's radio sleeps between commands and the hub stops hearing from it, so its battery, last-seen and position go stale and the Norman app eventually lists it as "Disconnect". This is the per-blind form of the app's refresh, confirmed by a live app capture; on hardware the blind answered within five seconds every time. The answer arrives as a hub notification a few seconds after the press, not in the press itself. See [Waking a blind](NORMAN_API.md#waking-a-blind). |
| Calibration | `Calibration: 0` | **Disabled by default.** The motor runs its calibration routine. Every type but a SmartDrape, as in the app. |
| Find top | `FindTop: 0` | **Disabled by default.** Presumably drives the shade up to find its top again. Dual-rail cellular shades (type 33) only, as in the app. |

**Calibration** and **Find top** are the two motor routines on a blind's **Advanced Settings**
page in the Norman app. Like the app's own, each sends one request addressed by
`PeripheralUID`. They sit under **Diagnostic**, beside Request status, because they are
maintenance rather than everyday moves. Each blind gets only the ones the app offers its type
([Advanced Settings](NORMAN_API.md#advanced-settings)): a SmartDrape gets neither, and a type
the app does not know gets neither.

Both are **disabled by default**; enable one from the entity's settings on the blind's device
page when you need it. The app asks you to make sure nothing is in the way before it sends
either one. A button press does not ask, so clear the window first. The hub's reply only says it accepted the request,
and the app waits for nothing more; the blind's position updates when it next reports in. A
move still in flight is replaced, as a jog replaces it. Neither button has been pressed against
a real hub yet.

Errors follow the cover convention: a hub error or timeout fails the press with a message
naming the verb and the blind.

### Hub buttons

**All blinds best privacy**, **All blinds best view** and **All blinds favorite position** are
the three buttons the Norman app offers on its **All Rooms** header, for the whole house. Each
is **one** request carrying the bare verb and no scope field at all — `{"Switch": 0}`,
`{"Switch": 1}`, `{"Favorite": 0}` — because an omitted scope means "everything", not
"nothing". The hub then fans out over its own radio, so unlike thirteen per-blind commands
these are not paced from Home Assistant (see
[Command spacing](options.md#command-spacing)); one press is one request however many blinds
you have.

Verified on real hardware with every blind staged at 50/50 first, which matters: an
earlier capture could not tell whether single-rail blinds honour a hub-wide `Favorite`, because
they were already at their end position when it fired. Staged away from it, all thirteen moved
— the single-rail blinds to 50%. Best privacy puts the bottom rail at 0 and the middle rail at
100 (the blackout across the window, the sheer stacked open); best view opens both; favorite runs each blind
to its own stored position. A PerfectSheer's vanes close for both privacy and view.

Blinds take 30–60 s to travel and the hub keeps reporting the old position meanwhile, so the
entities will lag the press. The room-scoped forms are each room's own buttons
([Rooms and the whole house](#rooms-and-the-whole-house)), or `norman.room_command` with a
`room`.

**All blinds stop**, **All blinds jog up** and **All blinds jog down** are the same idea for
the motor verbs: `{"MotorStop": 170}` and the two fine-tune verbs with no scope field. The app
has no such buttons; the hub accepted all three in direct tests on 2026-10-10. An unscoped stop
halted the one shade moving at the time, and an unscoped jog nudged every blind, but stopping
motors in several rooms at once has not been tried. Stop sits with the hub's sliders, under
Controls; the jogs are under Configuration with the presets.

**Refresh blinds** sends one unscoped `{"StatusRequest": 0}` on the hub. In a live test all 13
blinds reported in within two minutes without moving: one by 10 seconds, six by 30 seconds,
12 by 60 seconds, and all 13 by 120 seconds. A room's **Refresh blinds** sends one addressed
`StatusRequest` per blind in that room, because a `RoomID` on this verb also woke blinds
outside the room. `norman.room_command` with `refresh` sends the same requests
([docs/services.md](services.md)). Each reply arrives later as a hub notification, updating
position, battery and last-seen.

**Report battery levels (may close shades)** sends the Norman app's separate
`{"ReportBatteryLevel": 0}` request, with `RoomID` for a room or no scope on the hub. It closed
type 48 roller shades ([#5](https://github.com/kedube/ha-norman/issues/5)) and nine type 33
cellular shades in direct tests. The app also closes shades when this action is used.
Two isolated `ReportBatteryLevel` requests, each addressed to one Office shade by
`PeripheralUID`, caused that shade and eight others to report; shades outside Office
physically moved both times. The integration therefore offers this action only on room and
hub devices. In a separate isolated Office `RoomID` test, both Office shades reported and
none of the eleven shades outside Office changed through two minutes; only the Office shades
physically moved.

**Start pairing** sends `{"PairingMode": 5}`, which opens the hub's pairing window for ten
minutes; the **Pairing mode** sensor shows it. Under *Configuration*. What happens next — putting
the new blind into pairing, searching, assigning a room — is the Norman app's job and is not
modelled here; the button exists so the window can be opened from an automation or a dashboard
when someone is at the blind. The hub refuses it (Error 8 has been seen) while it is busy, for
instance during a refresh sweep.

Moves sent while the battery-report sweep is running have been answered with the hub's
`Error 2`; the integration retries a move a few times, five seconds apart, before failing it.

### Firmware version

Single-rail blinds report two versions: `FirmwareVersion` (4.1.0.4 on every one seen) and
`RfFirmwareVersion` (0.3.20). The Norman app shows the **Rf** one as the blind's version, so
that is what the device's `sw_version` and the firmware sensor show; both raw values are on
the sensor as the `module_firmware` and `rf_firmware` attributes. Two-rail blinds report only
`FirmwareVersion`, which is shown as is.

## Rooms and the whole house

The hub takes most of its commands for a whole room (`RoomID`) or for every blind it has (no
address at all) as readily as for one blind, in **one** request that it carries to each blind
itself ([docs/NORMAN_API.md](NORMAN_API.md#room-wide-and-hub-wide-control)). So each of the
hub's rooms gets a device of its own, named after the room and placed in its area beside its
blinds, and the hub's device carries the same controls for the whole house.

| Entity | On each room | On the hub | Sends |
|---|---|---|---|
| Bottom rail position | when a blind in the room has a bottom rail (all but a Shutter) | All blinds bottom rail position | both rail fields, with `RoomID` / no address |
| Middle rail position | when a two-rail blind is in the room | All blinds middle rail position | the same |
| Stop | always | All blinds stop | `MotorStop: 170` |
| Best privacy, Best view, Favorite position | always, under Configuration | All blinds best privacy, best view, favorite position | `Switch: 0`, `Switch: 1`, `Favorite: 0` |
| Jog up, Jog down | always, under Configuration | All blinds jog up, jog down | `MotorFineTuneToUp` / `…Down: 170` |
| Refresh blinds | always, under Diagnostic | Refresh blinds | hub: one unscoped `StatusRequest: 0`; room: one addressed `StatusRequest` per blind |
| Report battery levels (may close shades) | always, under Diagnostic | the same | `ReportBatteryLevel: 0`, with `RoomID` for a room |

A room's entities are named after the room ("Office Bottom rail position", "Office Stop").
There is deliberately **no room cover**: "close the office blinds", or a `cover` action aimed
at the Office area, already reaches every blind's own cover there, and a room cover in the same
area would have the hub sent each command twice. The rooms are the hub's own, as the Norman app
has them, not Home Assistant areas: moving a blind to another area does not change which room
the hub moves it with.

**The sliders move each blind as its own slider would.** Setting a room's bottom rail to 30
moves the bottom rail of every blind in the room that has one to 30, and leaves each blind's
middle rail where *that* blind is heading, carried along where the bottom rail would pass it,
exactly as on a blind's own slider. The hub's room request cannot do that by itself: it sends
every blind the same pair, and it needs both rails (a room request with the middle rail alone
was refused, and one with the bottom rail alone reset every middle rail to 0). So:

- When every blind in the room would be sent the same pair anyway — a room moved together, by
  a preset or by an earlier room move, which is the usual case — that pair goes as **one**
  request, and every blind moves at once.
- When they would not, one request would drag a blind's middle rail to its neighbour's. Each
  blind is sent its own move instead, paced like any batch (about 1.6 s apart), so the room
  still gets there and nothing else is disturbed.
- A room holding a SmartDrape, a PerfectSheer or a Shutter is always moved blind by blind. A
  room-wide position has only been tried on single- and two-rail shades, and what it does to
  a drape's vanes or a Shutter's louvers is unknown. A Shutter has no rails, so the sliders do
  not move it at all.

A slider shows the average of its blinds' positions, as a Home Assistant cover group does: once
they have all arrived it reads what it was set to. A room with no two-rail blind has no middle
rail slider.

**Every blind a slider moves is watched,** like any other move ([data updates](#data-updates)).
The hub accepting a room request is not the blinds carrying it out: in a live test it acked a
room restore that one of two shades only made once its own command was resent. So a blind that
has not moved a minute later is asked to report in and, if it still has not, sent the move on
its own — up to three sends, then the `norman_command_failed` event. So is every blind a room's
or the hub's preset reaches; stop and the jogs have nothing to watch.

Stop, the presets and the jogs were tried at room scope on cellular shades; the hub takes them
for any room, but what a drape or a Shutter makes of a room-wide jog has not been seen. A room's
device can be deleted once the hub no longer has the room, or any scene saved in it (see
[Removing a blind](#removing-a-blind)).

## Scenes

Scenes saved in the Norman app are Home Assistant
[scenes](https://www.home-assistant.io/integrations/scene/), named as the app names them (one
saved without a name is called "Scene" or "Scene group"). Norman Shades lists a room's scenes
after its presets ([dashboard](dashboard.md#the-apps-room-buttons)), and the scene groups in its
header after the whole-house presets ([dashboard](dashboard.md#the-whole-house)).

| Saved on the hub | Device | Sends |
|---|---|---|
| A room scene | the room's, beside its presets | `SetToScene: <SceneID>` with the room's `RoomID` |
| A scene group (room scenes run together) | the hub's | `SceneGroupID: <id>`, with no room |

Running one is a single request: the hub sends each blind to the position the scene stored for
that blind. That is quicker than a Home Assistant scene setting the same covers, which sends one
command per blind, about 1.6 seconds apart. **Every blind the scene sends is then watched**, as
a move is ([data updates](#data-updates)): the hub acknowledging a scene does not mean every
blind went, and in its one test a scene group left a blind where it was. A blind that has not
moved a minute later is asked to report in and, if it still has not, sent its position in the
scene on its own, not the whole scene again: up to three sends, then the
`norman_command_failed` event. The check aims at the position the hub records for each blind
when it runs the scene, as for a preset, so a scene changed in the Norman app runs as changed
even before Home Assistant has read the change, which it then reads at once.

A scene added, renamed or deleted in the Norman app follows the next time the hub's device list
is read: at once if the hub announces the change, otherwise within 5 minutes. A deleted scene's
entity is removed. The integration only runs scenes and never creates or edits them: a run of
scene edits while testing was followed by the hub failing to read its own configuration
([docs/NORMAN_API.md](NORMAN_API.md#configuration-endpoints)). Make and change them in the app.

Scenes have only been run on two-rail cellular shades. Every scene stores a louver position and
both rails for each blind; which of them a Shutter, a SmartDrape or a roller shade uses is
assumed from its covers, and has not been seen.

## Diagnostic sensors

Each blind also gets these sensors, filed under **Diagnostic** on the device page. They update
on the same push refreshes as the cover and are unavailable under the same conditions.

| Sensor | Source | Notes |
|---|---|---|
| **Battery** | `BatteryVoltage` | A percentage, despite the hub's field name: every hub seen reports 0–100 and its registration calls the feature `ReportBatteryLevel`. Battery device class, so it shows the usual icons and can drive low-battery automations. |
| **Last seen** | `Timestamp` | When the hub last **heard from** the blind. It moves whenever the blind reports in, including with nothing changed (a Request status press, or the hub's sweep after Refresh blinds), so it is a liveness signal rather than a last-change time. Accepts epoch seconds, epoch milliseconds, or ISO 8601 from the hub; anything else shows *unknown*. |
| **Signal strength** | `RssiMean` | **Disabled by default.** The hub's `RssiMean` exactly as sent: a unitless number, not dBm. Despite the name it does not measure the radio link, so it cannot show a blind at the edge of range. **Verified on real hardware** (2026-10-15): every single-rail blind reads 34 and every two-rail blind reads 0. Roller shades (type 48) do not send it, so theirs is *unknown*. |
| **Firmware version** | `RfFirmwareVersion` on single-rail blinds, `FirmwareVersion` otherwise (see [Firmware version](#firmware-version)) | **Disabled by default**: the same value is already on the device page as `sw_version`. Enable it from the entity settings if you want history or automations on it. Carries both raw values as the `module_firmware` and `rf_firmware` attributes. |

Sensor entity ids follow the same pattern as the cover with the sensor name appended, for
example `sensor.living_room_living_drape_battery`. Installs that ran 0.11 keep their existing
`..._battery_voltage` entity id; the entity is migrated in place.

### Connection

Each blind also gets a **Connection** binary sensor (connectivity device class, under
**Diagnostic**): **on** while the hub has heard from the blind within the last **24 hours**,
**off** once it has been quiet longer, and *unknown* if the hub has never dated it. The
threshold is the Norman app's own: its code lists a blind under "Disconnect" once 86400
seconds have passed since it was last heard from. The sensor applies it to the hub's own
last-heard time, read fresh on every update. It re-evaluates on every hub update and on a
15-minute timer, since a blind going quiet produces no hub event.

The app's list does not always agree, because the app's copy of the last-heard times lags the
hub's. On 2026-10-12 the app on a phone listed all thirteen blinds on a hub as disconnected,
and on a computer only the three Den shades, while the hub had heard from the Den shades 21 hours
earlier and from every other blind within 2.

Off does **not** make the blind's other entities unavailable. A quiet blind is usually one
whose radio is asleep; a command still wakes it (see [availability](#availability)). Off is
the cue to press **Request status**, or to have an automation do so before commanding a blind
that has been quiet:

```yaml
automation:
  - alias: Wake a quiet blind before the evening close
    triggers:
      - trigger: time
        at: "20:55:00"
    conditions:
      - condition: state
        entity_id: binary_sensor.living_room_living_drape_connection
        state: "off"
    actions:
      - action: button.press
        target:
          entity_id: button.living_room_living_drape_request_status
```

### Hub sensors

<img src="../images/hub-device.png" alt="The hub's device page: the all-blinds sliders and stop under Controls; the all-blinds presets, jogs and Start pairing under Configuration; MAC address, pairing mode, push updates, Refresh blinds, Report battery levels, time zone and Wi-Fi network under Diagnostic; the sliders' recent moves under Activity; and the rooms and blinds under Connected devices." width="820">

*The hub's own device. Every room and blind is listed under **Connected devices** because each
one is linked to the hub with `via_device`, so removing the hub removes them together.*


The hub device has its own diagnostic sensors:

| Sensor | Source | Default | Notes |
|---|---|---|---|
| MAC address | the local network (ARP), not the hub | enabled | The hub never reports its MAC. It is looked up when the entry loads, which only works when Home Assistant is on the same network segment as the hub; otherwise the sensor is unknown. When found it is also attached to the device as a network connection. |
| Time zone | `TimeZone` in the device list | enabled | The IANA zone the hub uses for its own schedules. It comes with the hub's location, a single setting in the Norman app that cannot be changed once the hub is set up. Unknown while the hub reports none: a hub has been seen to lose it and regain it for a while, so the sensor's history shows when it had one. |
| Wi-Fi network | `WiFiSSID` in the registration reply | enabled | The network the hub is joined to. Diagnostics downloads still redact it. |
| Wi-Fi signal | `WiFiRSSI` in status | disabled | dBm. |

And two binary sensors:

| Binary sensor | Source | Notes |
|---|---|---|
| Pairing mode | `PairingMode` in status | **On** while the hub's pairing window is open (status reports `5`; it lasts ten minutes after **Start pairing** or the app opens it), **off** at `0`. |
| Push updates | the hub's notification stream | Connectivity. **On** while the stream is connected, so a move at a remote, in the Norman app or from Home Assistant shows at once; **off** from a failed connection until the hub answers again, when nothing arrives until it reconnects (every 15 seconds; [Data updates](#data-updates)). Unknown until the first connection has an answer. The stream is re-opened every five minutes on purpose, which leaves it on. Available while the hub is not answering, which is when it matters. |

## Removing a blind

Once the hub stops reporting a blind (it was unpaired or is not responding), its device can be
deleted from **Settings → Devices & services → Norman → the device → ⋮ → Delete**. Blinds the
hub still reports, and the hub device itself, refuse deletion because they would come straight
back on the next refresh. A room's device works the same way: its entities turn unavailable
once the room holds no blind, and it can then be deleted, unless a scene is still saved in it.
A blind or room deleted here returns, with its entities, if the hub reports it again. While the
hub is not set up (unreachable, or disabled) there is nothing to check against, so any of its
devices can be deleted; one the hub still has comes back when the hub is set up again.

## Not exposed (yet)

Seen in real hub payloads but not turned into entities, because their meaning or usefulness is
not established: `PacketReceiveRate`, `StallCurrent`, and the hub's `OTA` and `PairingMode`
flags.

Of the hub's control verbs, fine-tune, favorite, and the two Switch positions are
[buttons](#buttons), and stop is on the covers — and all of them, with position, also act on a
whole room or the whole house ([Rooms and the whole house](#rooms-and-the-whole-house)).
`Calibration` and `FindTop` are buttons on one blind only, as in the app. The ones still
without an entity are the limit-setting family (`SetTopLimit`, `CleanTopLimit`, and their
bottom and middle equivalents) and the unconfirmed `MotorSpeedAdjust`,
`ReverseMotorDirection`, `StopSensorSwitch`, `SmartDialSwitch`, and the `RailSpacing` group.
All can be sent with `norman.send_hub_command`; the limit ones change how a blind travels, so
read [Hub verbs](services.md#hub-verbs) first. See also
[docs/NORMAN_API.md](NORMAN_API.md#observed-fields).
