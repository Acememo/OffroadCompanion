# Offroad Companion changelog

Newest first. Release-by-release notes start with 1.5.5. Before that, per-release notes weren't kept, so 1.0 to 1.5.4
are summarised by what came in, roughly in order.

## 1.7.41 (2026-12-24)

- **One track the whole way: ground version 27.** Where the course runs along a mapped dirt road, the painter used
  that road as the course and laid no track of its own there. BeamNG.Earth 1.11 draws those roads as faint, pale
  sandy tracks, shaped differently from the course's dark, rutted track, so every hand-off showed a straight seam
  and a step, and where the road wandered a few metres off the course line the two overlapped side by side. On the
  user's stretch at km 653 to 658 that was 215 of 500 course samples. Ground version 27 lays the course's own track
  along those dirt roads too: on the dirt road's middle (still one track, not a second one beside the road), at the
  course's own width, easing on and off that line over up to 50 m where the course joins or leaves the road, with
  the course's bumps and ruts along it. Paved roads still carry the course on their own asphalt. Ground versions 1 to
  26 are unchanged; a course pinned to an older ground version in the app's settings stays on it.
- Everyone on a BeamMP server needs 1.7.41 (the default ground version is now 27).

## 1.7.40 (2026-12-24)

- **The course's ground shaped again, in seconds instead of minutes.** Ahead of the car you only got the track's
  texture on BeamNG.Earth's provisional ground: no cut track, no relief, nothing to drive on but flat ground. Graded
  blocks came minutes late or not at all. BeamNG.Earth 1.11 draws its roads with a point every 3 m, so a map cell
  holds about 10,000 dirt road segments. Where the course crosses a dirt road, the painter carries the track's
  relief into it, and to find which dirt road each sample of the ground is on, it checked every sample against
  every segment: billions of checks for one block. In the user's log, blocks waited 30 s to over 4 minutes, and
  BeamNG.Earth stopped two stuck block processes. The painter now checks each sample only against the dirt roads
  within reach of it: one strip of a block takes 0.01 s instead of about 36 s on the user's roads. The answer is
  the same to the last bit, so the ground itself doesn't change (no new terrain version, BeamMP stays in step).
- 1.7.39's diagnosis was wrong: putting the saved ground back didn't help, because the time went into this search.
  That change stays (it was still right to keep the saved ground).

## 1.7.39 (2026-12-24)

- **Graded ground near the car again, as fast as 1.7.37.** 1.7.38 also renamed the folder of the course's saved ground
  so that blocks saved without their sand and gravel masks would not be read again. That wasn't needed: a saved
  block keeps its ground materials and BeamNG.Earth writes its masks again every time it loads one, through the hook
  1.7.38 fixed. But the rename also dropped BeamNG.Earth's road plans along the course, so every block had to plan
  its roads again while you drove: graded blocks came 20 s to over 3 minutes late (0.1 to 1.3 s on 1.7.37 on the same
  stretch). Until each one came, only BeamNG.Earth's provisional ground showed: the course's texture, but no cut
  track and no shaped ground under it. 1.7.39 reads the ground saved before 1.7.38 again. Stretches driven only on
  1.7.38 are planned once more.
- The sand and gravel fix of 1.7.38 is kept.

## 1.7.38 (2026-12-24)

- **No more "Next ground is still building: paused until it is ready" for ever.** With 1.7.37 the ground loaded
  further, then the game stayed paused on a block that never came. BeamNG.Earth 1.11.4 added New Zealand's bush as
  its last ground material and leaves a block's material masks off from the bush on when the block has none. The
  course's sand and gravel come after the bush, so their masks were left off too: the block was built, but its
  message to the game failed (an "index out of range" error in the server log) and the game waited for it. Blocks
  with the course's sand or gravel now get every mask. Ground blocks kept with the old cut are not read again, so
  the first drive near a course rebuilds them once.

## 1.7.37 (2026-12-24)

- **Terrain loads again with a course.** With a course loaded, the ground near the course could stay ungraded or not
  load at all: far scenery, road tiles and the graded ground failed one after another. The course painter marks the
  track's road descriptions with a type of its own, so BeamNG.Earth's grading can tell the track from mapped dirt
  roads. BeamNG.Earth 1.11 saves road descriptions to disk through its native code, which only accepts its own type,
  and it refused every one with the track in it: 44,467 failures in 15 minutes in the user's log of 2026-12-24.
  Descriptions BeamNG.Earth saves now go as its own type, and the painter marks them again whenever they are read.
  The same failure was possible with 1.7.35 on BeamNG.Earth 1.11.3.

## 1.7.36 (2026-12-21)

- **Made for BeamNG.Earth 1.11.6.** The .exe has BeamNG.Earth 1.11.6 inside (with 1.11.4's and 1.11.5's changes: road
  plans made only on your computer, BeamMP plan sharing restarted, New Zealand's look, interface languages, young
  trees you can drive through and many fixes), and a source install downloads 1.11.6. Every hook the course painter
  puts into BeamNG.Earth was checked against 1.11.6; the tests pass on 1.11.6, 1.11.4 and 1.10.1.
- **Roads with the course rebuilt when their map data comes in.** From 1.11.4 BeamNG.Earth builds a place's roads
  again when the map data it first had was incomplete: a stand-in while a download failed, or road tags joined
  later. The roads layer with the course's track (and the buildings layer without the buildings on the track) did
  not say it was made from incomplete data, and the course painter kept serving its first copy after BeamNG.Earth
  had the real data. Now each says what the layer it was made from says, and is made again from the new one, so
  those places get their real roads with a course loaded too.
- **No track pieces of a course you just left.** The painter remembered each stretch of the track by its number only.
  Right after you changed course, a build still running for the old one could leave a stretch of the old course's
  track in the new one's place. Each stretch is now remembered with its course.
- The course's ground is unchanged (version 26), but BeamNG.Earth 1.11.4 to 1.11.6 build roads again from scratch
  and restart BeamMP plan sharing, so everyone on a BeamMP server should update together (server hosts: replace the
  server files too). The first drive after updating is slower, once.

## 1.7.35 (2026-12-10)

- **Made for BeamNG.Earth 1.11.3.** The .exe has BeamNG.Earth 1.11.3 inside, and a source install downloads 1.11.3.
  Every hook the course painter puts into BeamNG.Earth was checked against 1.11.3, and the tests pass on 1.11.3 and
  1.10.1.
- **Trees by the course kept per course again.** BeamNG.Earth 1.11.3 now names its saved tree cells by what they were
  built from, and its new way of reading them broke the course painter's: with a course loaded, the trees could fail to
  load. The course's ground code now goes into that name, so trees cleared off one course's track never come back on
  another course or with none, in memory, on disk and in the far trees alike.
- **The track in BeamNG.Earth 1.11's generated ground.** 1.11 makes the ground's colours itself by default instead of
  downloading aerial photos, and reads the roads for them without waiting. If a stretch of the track was not planned yet
  at that moment, that ground was kept without it on every later visit. Now such ground is made again once the track is
  there.
- BeamNG.Earth 1.11 dropped compute sharing (another computer building far tiles for you), so the course painter's hook
  for it is no longer used. BeamMP plan sharing is kept per course as before.
- The ground version is still 26 and the course's ground is the same, but BeamNG.Earth 1.11 grades roads differently
  from 1.10, so everyone on a BeamMP server should update together (server hosts: replace the server files too).

## 1.7.34 (2026-11-18)

- **Ground version 26: no more cliffs where the course meets a paved road far below it.** A spot report at RM 5.6 out
  of Ensenada showed the track ending at a 6 to 7 m cliff over the motorway link's hairpin, on both sides of the
  crossing. BeamNG.Earth digs a paved road down to its own smooth profile, there 7 m into the elevation data. It takes
  a side road's end to the height of the road it joins only up to 6 m off, and only within 3 m of its carriageway, so
  the track kept the ground's height right to the asphalt's edge. From ground version 26 a track run that ends at a
  paved road 3 to 15 m off its height is brought to the road's height along the track: a ramp, 10 % steep on average,
  that BeamNG.Earth cuts or fills with its own banks. Replayed on the report, the track now runs down to the hairpin
  at 28 % at most where it stood 6 to 7 m over it. Smaller steps are left to BeamNG.Earth as before, and no paved road
  is changed by it (replayed on six reports). Older ground versions are unchanged.
- 1.7.34 lays ground version 26, so everyone on a BeamMP server should update together (server hosts: replace the
  server files too).

## 1.7.33 (2026-11-18)

- **Ground version 25: the course painter no longer changes the paved roads.** A spot report at RM 5.8 out of Ensenada
  showed a paved road about a metre higher for 20 m behind the car. Replayed on the report's data, the road came out at
  its own height without the course and a metre higher with it, though none of the painter's own steps touched it. The
  cause was BeamNG.Earth's blend of the track's ground into the road's, where a run of track bent onto the road's edge
  or ran beside it. From ground version 25 the track handed to BeamNG.Earth stops 2 m short of every paved road's
  asphalt, ending exactly there so that BeamNG.Earth still takes it to the road's height. Where the course follows a
  paved road you drive the road, and where it crosses one the road is the crossing. On the four reports replayed, the
  asphalt now differs from BeamNG.Earth's own by 0.4 m at most (1.4 m before). Older ground versions are unchanged.
- **Fewer ground swaps under the car.** In the same report, BeamNG.Earth had sent eight blocks of ground as ungraded
  stand-ins (its "provisional" blocks, sent when the graded block is not ready about 9 s after the game asks). It then
  swapped in the graded block 0.3 to 6 s later, under the car: on the course the two differ by the track's cuts and
  fills, metres in places. That was the ground changing under you and the bumps. While a course is loaded, the graded
  block now gets 7 s more before a stand-in is sent. The setting EARTHGPS_PROVISIONAL_EXTRA_S changes that wait (0 for
  BeamNG.Earth's own).
- **The course's ground is kept across updates.** Until now every update of Offroad Companion, whatever it changed, made
  the server build every place along the course again: all the first drive's blocks were new, and so were its stand-ins.
  Now the course's ground is kept until an update actually changes it. 1.7.33 lays version 25, so this first drive
  still builds again.
- A cell's roads built while its relief window was still missing are no longer kept for the next visit.
- 1.7.33 lays ground version 25, so everyone on a BeamMP server should update together (server hosts: replace the
  server files too).

## 1.7.32 (2026-11-18)

- **BeamNG.Earth 1.10.1-beta** is the version inside the .exe: fewer server pauses and freezes in BeamMP, cars slowed
  before bridges that have not loaded yet, a Restart world server button, an Experimental settings page and more (its
  own changelog has the list). A source install downloads 1.10.1-beta, and 1.10.0 and older still work. The Restart
  world server button works with the .exe: the course painter starts again with the server. On the Experimental page,
  "bumpy and rough dirt roads" changes nothing with a course loaded (the painter keeps that wear on); the other switches
  change BeamNG.Earth's ground, so on a BeamMP server keep them the same on every computer.
- **The track no longer changes shape two or three times as you drive up to it.** A spot report's log (RM 5.2 out of
  Ensenada) showed the cause: a place's roads reached BeamNG.Earth's first builds without the stretches of the track
  drawn as rock, which come from the track's relief windows, and with them a few seconds later. BeamNG.Earth planned
  the place again each time, and what was built first (the track's strip, road pieces) kept the old ground: the
  deforming and the phantom textures. Now a build that needs a place's roads waits up to 20 s for its relief window
  while another process plans it (or plans it itself when none does), so the roads come complete the first time. The
  ground itself is unchanged (version 24).

## 1.7.31 (2026-11-18)

- **Ground version 24: no more blocks, spikes or dug paved road edges where the course meets a paved road.** Four
  spot reports from RM 5.3 to 5.8 out of Ensenada traced every one to the ramps the course painter built where the
  course joins or leaves a paved road. Each was a straight slope from the road's level to the ground's, with side
  slopes reaching up to 60 m from the track. Beside a road those side slopes filled 5 m into the next road's cutting
  (the block by the bridge, its walls where the fill was cut off at that road's asphalt), left 4 m fills cut off along
  the asphalt (the spikes) and dug a 3.6 m trench along a paved road's edge. Replayed on the reports' own data, keeping
  the ramps narrow or small still left a 4 m fill. From ground version 24 there are no such ramps: the track meets a
  paved road as BeamNG.Earth grades it, and the painter changes the ground beside a paved road by half a metre at
  most and never on the asphalt. The cut banks beside the track also stay 8 m clear of paved roads. The dips under
  bridges and the crossings in cuttings are unchanged. Older ground versions are unchanged.
- **The ground drawn and the ground driven agree.** The four reports' measurements in the game matched the server's
  ground everywhere but under bridge decks, and the server's log showed no place planned twice. The phantoms of
  earlier sessions came from ground kept from before 1.7.29.
- Still BeamNG.Earth's own: the stepped cut banks along some paved roads (its grading on a 1 m grid).
- 1.7.31 lays ground version 24, so everyone on a BeamMP server should update together.

## 1.7.30 (2026-11-18)

- **Finding why the ground changes as you catch up to it.** A spot report at RM 5.6 (driving fast) showed one place
  built from three different road plans in one session: the road pieces (a retaining wall left standing as a block,
  the track's strip floating where the ground used to be), the ground block under the car (up to 4 m lower by a
  bridge) and the plan the server holds now. The server's log now says when that happens and why: when a place's
  roads change for BeamNG.Earth's builds after it was built (the course's windows arriving late, a bridge decided
  differently, a stretch of rock split off late) and when BeamNG.Earth plans a place short of a download not in yet.
- **Report this spot includes the server's log** (1.7.29 looked in the wrong place for it).
- The ground is unchanged (version 23).

## 1.7.29 (2026-11-18)

- **Report this spot shows ground that is drawn but not solid.** In BeamNG.Earth's usual mode the solid ground is
  invisible and the ground you see near the car is drawn by separate tiles. Two spot reports from Ensenada showed the
  solid ground smooth where the screenshots showed ledges and trenches the car sinks into. A report now also holds the
  game's own solid ground around the car (measured in the game), the drawn tiles there with when each arrived and on
  which ground, and the end of the server's log, so the next report shows where the two come apart.
- The RM 5.7 crossing out of Ensenada is the same as before 1.7.28: its ground has not changed since ground version
  18. BeamNG.Earth plans the course's track there on its own, 8 m beside a paved road on a hillside, up to 5-6 m over
  it with a stepped bank between, then down 5 m in 15 m to cross it. Not changed yet: the one rule that fixes it here
  could raise or lower the track metres elsewhere.
- The ground is unchanged (version 23): players on 1.7.28 and 1.7.29 drive the same ground on a BeamMP server.

## 1.7.28 (2026-11-18)

- **Ground version 23: no more dirt walls where the course runs under a row of street bridges.** A spot report from
  the start of the Baja 1000 course in Ensenada showed why the track dropped off a street into walls of dirt. The course
  runs down the arroyo under a row of street bridges, and the elevation data there has no channel. The course painter
  made some of those bridges crossings at grade but kept others, where a long enough deck could have stood 2.5 m over
  the course by climbing from its ends. BeamNG.Earth then dug the track 3.5 m down for 250 m under each kept bridge,
  starting right at the street crossed at grade before it, and ramped the streets beside it 6 m up to the deck.
  From ground version 23, a bridge the course passes under off the roads is kept only where the ground at its ends
  itself stands 2 m or more over the course (a real gully or cutting). Otherwise it is a crossing at grade too, and
  the track meets every street there at the street's height. Older ground versions are unchanged.
- 1.7.28 lays ground version 23, so everyone on a BeamMP server should update together.

## 1.7.27 (2026-11-18)

- **BeamNG.Earth's dirt road wear is back.** BeamNG.Earth 1.10 turned off its potholes, broken patches, deep pits and
  leans on dirt roads. Offroad Companion turns them back on at BeamNG.Earth 1.9.1's strength, so the track terrain
  settings work as before 1.7.25: on **Baja**, **Mild**, **Rough** and **Extra** the course's track is the painter's
  own and the other dirt roads are worn; on **Default** every dirt road, the track included, is worn. **Flat** is
  unchanged. A player's own `BNE_DIRT_BUMP` or `BNE_DIRT_BANK` setting still wins.
- **The nav map shows the track as it is on the ground.** Where the course painter has laid the track, the map draws
  the track's own middle (the line it was laid along, with its bends and the mapped roads it follows), not the course
  file's straight lines between its points, as one smooth curve; zoomed in far enough, as wide as the track.
- **The nav map moves smoothly.** It follows the car every frame between its updates (five a second), so it no
  longer moves in jumps.
- **Ground version 22: dirt roads the course crosses meet the track smoothly.** The track's terrain (whoops, ruts,
  washes, its edge berms) used to stop within 4 m of its edge, also across a mapped dirt road it crosses: a lip across
  that road. Now, along a dirt road the course crosses, the track's height at its edge carries on into the dirt road
  and eases out over 16 m of it; the track itself keeps the course's terrain. Older ground versions are unchanged.
- **Report this spot.** A button under the course's buttons saves the ground around the car in a zip (the map data,
  the course's planned ground and the heights at each step the course painter made them) in the Offroad Companion
  folder's `spots` folder. Send the newest one with a screenshot when a spot looks wrong.
- 1.7.27 lays ground version 22 and brings BeamNG.Earth's dirt road wear back, so everyone on a BeamMP server should
  update together.

## 1.7.26 (2026-11-16)

- **The course's dirt track is drawn again on BeamNG.Earth 1.10.** 1.10 reads the road tiles' map cells several at a
  time, a new way the course painter did not hook: the road tiles had no track, so the track had no dirt strip (its
  ruts and tire-track texture) and only the bare ground showed. The road tiles, the distant buildings, the gas and
  bus stations and the AI road graph now get the course's track and its cleared buildings as before.
- Everything built with 1.7.25 for a course (road tiles, ground blocks) is built again once.

## 1.7.25 (2026-11-15)

- **BeamNG.Earth 1.10.0-beta** is the version inside the .exe. A source install downloads 1.10.0-beta, and 1.9.1, 1.9.0,
  1.8.x, 1.7.x, 1.6.x and 1.5.x still work. 1.10 brings much faster first visits and revisits, category search on the
  map, a station finder, smoother road bends, better tunnels and buildings, and more (its own changelog has the list).
- **The course's ground is never mixed with BeamNG.Earth's own.** 1.10 keeps the graded ground blocks on disk and can
  download road plans made on the BeamNG.Earth project's computer. Both were keyed without the course: a place graded
  with one course's track could have come back under another course or none, and plans without the track could have
  been used under a course. Now the kept blocks (and the trees, road tiles and photos 1.10 keeps on that ground) are
  kept per ground code, and no downloaded plans are used while a course is loaded.
- **Dirt road wear is off by default in BeamNG.Earth 1.10**, so the **Default** track terrain has no potholes now, and
  neither do the other dirt roads on Baja, Mild, Rough and Extra. The course's own relief is unchanged.
- 1.10's Low and Medium quality presets use a 2 m physics ground (**Ground grid**). The track works on it, but its
  banks and dips are coarser: choose Ground grid 1 m for the sharpest track, and the same setting on every computer on
  a BeamMP server.
- The course's ground (version 21) is unchanged. BeamNG.Earth 1.10 grades the roads differently, so everyone on a
  BeamMP server should update together.

## 1.7.24 (2026-11-14)

- **Ground version 21: back to 1.7.21's ground, plus two fixes.** 1.7.22 and 1.7.23 reworked every paved crossing
  and how every ramp meets the asphalt, and made other places worse: blocks of ground filled across streets in town,
  rows of pyramids along a highway's edge, ground you could see but sink through. Ground version 21 is 1.7.21's
  ground (version 18) again, with only these two changes:
  - the bridge fix from 1.7.22: a bridge the course passes under more than 12 m from its ends is always dug under;
  - where the course crosses a paved road in a cutting (the track's ground 2.5 m or more above the road right beside
    the asphalt), the track is cut down to the road's level in one piece: ramp down, across the asphalt under the
    track, ramp up. Nothing is ever filled, no other crossing is touched, and a crossing is left alone unless the
    road's level can be read on both sides of it.
- The ramps off paved roads are 1.7.21's again. The extra reading of the ground beside every road that 1.7.23 added
  is gone; it made the ground slow to build, which is the likeliest cause of the ground you could sink through.
- 1.7.24 lays ground version 21, so everyone on a BeamMP server should update together. Older ground versions are
  unchanged.

## 1.7.23 (2026-11-14)

- **Ground version 20: no dirt walls beside the road.** Where the track leaves a paved road at a shallow angle it
  ramped down right beside the asphalt, and the ground was cut up to the asphalt's edge: a wall along the road. Now a
  ramp's change beside a paved road slopes away from the asphalt's edge at 1:1 at most. It goes further only to bring
  the ground to the road's own level (so the road's bank is still cut where the track meets the road).
- **Ground version 20: street crossings in town left alone.** 1.7.22 worked every paved crossing where the track
  stood half a metre off the road. BeamNG.Earth already joins the two itself when they are within about 1.5 m, and
  the two fought: the street raised as a table at the crossing, with dirt walls round it. Now a crossing is worked
  only where the track stands more than 1 m off the road's level, and the asphalt is only touched under the track
  itself, not 14 m along the road.
- **Ground version 20: the crossing in the cutting, both sides.** The ramp down, the road's level across the asphalt
  and the ramp up are now one piece of work with the same sloping sides. Before, the ramps and the asphalt were
  worked apart and faded into each other at the asphalt's edge, where neither was whole: the spikes left on one side.
- 1.7.23 lays ground version 20, so everyone on a BeamMP server should update together. Older ground versions are
  unchanged.

## 1.7.22 (2026-11-14)

- **Hide map.** A **Hide map** button on top of the map folds it to a slim bar with its buttons, so the data under
  it gets the room (for when you use another map app). **Show map** brings it back; the app remembers it.
- **Ground version 19: down to the road and up again.** Where the course crosses a paved road in a cutting,
  the track stood as a block of ground right up to the asphalt, with spiked edges: BeamNG.Earth grades two roads that
  cross at different heights each to its own. Now the track ramps down to the road's own level at the asphalt's edge
  on both sides, no steeper than 10% where it can (over at most 120 m), and the track's ground left on the asphalt is
  taken down to the road's level.
- **Ground version 19: the last low bridge.** A bridge cut by the edge of a map cell has a part that ends in mid air,
  and 1.7.21 read the ground under that end as the bridge's height: the deck looked like it was at the track's height,
  so nothing was dug. Now a bridge the course passes under more than 12 m from its ends is always dug under.
- 1.7.22 lays ground version 19, so everyone on a BeamMP server should update together. Older ground versions are
  unchanged.

## 1.7.21 (2026-11-13)

- **Ground version 18: no pits by bridges you don't go under.** 1.7.20 dug under every bridge deck the course came
  near. Where the course only passed a bridge's end, or crossed the road right at it, the deck was at the course's own
  height, so there was nothing to go under. It still dug a pit metres deep there, and in a parking lot it left the
  aisles standing between the pits. Now the ground is dug only where the deck stands at least 2.5 m over the track,
  so the course really goes under it. A short bridge the course crosses with its deck less than 2.5 m over the
  course's ground is a crossing at ground level again, as before 1.7.20. Bridges you drive under keep their dug floor.
- **Ground version 18: road entrances cut right up to the road again.** 1.7.20 held the ground to a 1:1 slope from
  the asphalt's edge. Where the course leaves or crosses a road in a cutting, that left the road's bank standing where
  the track meets the road: the steep entrance again, with the track drawn over it as a torn pile. The ramp now cuts
  right up to the asphalt, as in 1.7.14 to 1.7.19, but keeps 1.7.20's smooth shaping at hairpins. Only a dip under a
  bridge keeps the 1:1 slope, from 2 m past the asphalt so it never undercuts a kerb or sidewalk.
- 1.7.21 lays ground version 18, so everyone on a BeamMP server should update together. Older ground versions
  (including 1.7.20's 17) are unchanged.

## 1.7.20 (2026-11-13)

- **Ground version 17: the bridge on top, the track below.** Where the course went under a short bridge off the roads
  or along a dirt road, the clear course turned that bridge into a ground road, and its embankment stood across the
  dip dug for the course: a block of ground in the way. Now those bridges stay bridges and the ground under them is
  dug down, 5 m under the girders. Only a bridge too low over a paved road the course follows is still made a crossing
  at ground level. The windows that list the dips also agree now on which bridges were made ground roads (one cell
  of the map could say a bridge was, the next that it wasn't).
- **Ground version 17: no walls at hairpins.** The dips under bridges and the ramps off paved roads took each point's
  place along the course from the nearest bit of course. At a hairpin or a tight bend, two points a metre apart could
  each pick a different leg: one dug down metres, the next untouched, a wall or a sheet of ground between them. Now
  each dip and ramp is shaped along the track's own line, piece by piece, so the ground between the two legs is one
  smooth surface.
- **Ground version 17: no wall at the road's edge.** Near a paved road a dip or a ramp now slopes up to the asphalt's
  edge at 1:1 at most. Before, it stopped within a metre of the edge, a wall the dip's depth high.
- **Ground version 17: cut banks fade out.** The cut banks beside the track are only built where the ground you see
  matches the measured ground. Where the two drift apart the bank now fades out over a metre instead of stopping at
  once (a spike).
- 1.7.20 lays ground version 17, so everyone on a BeamMP server should update together. Older ground versions are
  unchanged.

## 1.7.19 (2026-11-13)

- **Ground version 16: a dip under every low deck the track passes.** Before, the ground was lowered only where a
  bridge's line crossed the course at 20 degrees or more, and never where the course came within 4 m of a paved road,
  so in town (every street paved) a low overpass sat right over the track. Now every stretch of the course a deck
  reaches over (crossing it or running beside it, within its width plus 8 m) gets a floor 5 m under the deck's girders
  all along that stretch and 6 m past it, easing in and out at 10% at most. The one exception is where the course is
  on a paved road itself, because BeamNG.Earth lifts its decks over roads.
- **No more spikes beside the track's cut banks.** The natural cut banks beside the track (ground version 2 on) had
  the same mismatch 1.7.18 fixed for the dips and ramps: worked out on one version of the ground and set against
  another, they stood as spikes in the far ground you see. They're now worked out on the measured ground, and only the
  change is added.
- **BeamNG.drive closes in BeamMP.** As the game closed, BeamMP left the server, and BeamNG.Earth and this app each
  switched their own mod back on, loading scripts into a game that was shutting down. Your log ended right there.
  Neither mod is switched back on while the game is closing now; leaving a server during play is unchanged.
- **The ground code is always in Settings**, with its Copy button and the box to paste a friend's code. Before, it only
  showed while the track was being laid.
- **Courses opens on My files (tracks folder).**
- 1.7.19 lays ground version 16, so everyone on a BeamMP server should update together. Older ground versions are
  unchanged.

## 1.7.18 (2026-11-12)

- **No more spikes and pits beside the road.** The dips under bridges and the ramps off paved roads (ground versions
  13 to 15) aimed at heights measured on one version of the ground (BeamNG.Earth's road grading on its detailed
  elevation), then set them against whatever ground the part of the game asking had. The ground you drive on, the
  near ground you see and the far ground you see are each built from their own elevation (coarser far away, roughened
  off the roads). In hills those differ by metres, so the same shape came out as a row of tall spikes in one and a pit
  in another. Now each change is worked out entirely on the measured ground and only the change is added, so every part
  of the game gets the same dip or ramp.
- The same ground versions as 1.7.17 (up to 15), now as they were meant to be. 1.7.14 to 1.7.17 could build them
  differently from place to place, so everyone on a BeamMP server should update to 1.7.18.

## 1.7.17 (2026-11-12)

- **Ground version 15: road entrances and bridge dips done as earthworks.** In 1.7.14 a ramp off a paved road could
  dig a deep trench into the bank beside it: every point near the track was moved by whatever its own height asked
  for, so a hillside or a road's cut bank next to the ramp was dug out too. Now the ramp is a surface along the track
  (no steeper than 10%), flat 2 m past the track's edges, with 1:3 side slopes cut back to wherever they meet the
  ground (or filled, where the road stands on a fill). The ground is never dug below the ramp, and the road itself is
  left alone.
- **More room under bridges, at the edges too.** The dip under a bridge now keeps its full depth 6 m past the track's
  edges and 8 m past the deck's edges along the course, before its 1:3 sides climb back to the ground. Before, the
  room was only in the middle.
- **The track's shade follows the land.** 1.7.16 made the whole course one shade of dirt. Now each half-kilometre of
  track takes the shade that fits the land around it: light dirt in bare dry desert, darker in green or rocky
  country. The shade only changes between stretches, never every few metres, and the ruts run on unbroken. Sand traps
  still show as sand.
- **Props distance setting** (Settings, with the spectators): Near (crowds from 900 m, signs from 1.2 km, 1.7.16's),
  Far (the new default, twice that), or Farthest.
- 1.7.17 lays ground version 15, so everyone on a BeamMP server should update together. Older ground versions are
  unchanged.

## 1.7.16 (2026-11-12)

- **The track is one dirt road, not a patchwork.** BeamNG.Earth 1.8 draws a dirt road as a rutted strip in one of
  four shades, picked per road, and starts its texture over at each road's start. The course's track is many short
  pieces (a new one wherever its width steps), so it came out as blocks of light and dark dirt a few metres long,
  their ruts starting over at each. Now the whole track has one shade and one texture length, and its ruts run on
  from piece to piece.
- **Ground version 14: natural boundaries.** Where the ground changes along the course (packed and loose dirt, sand,
  gravel, mud, grass), the boundaries were ruler-straight: straight across the track where a fact about the place
  crossed its threshold, and parallel to the track at a fixed distance from its edge. Now:
  - the place's facts (dry land, plants, rock, canyon, the grade, washes nearby) are averaged along the course over
    about 100 m, so the ground no longer flips from sample to sample;
  - each boundary wanders with a noise of the place, as ragged tongues of one ground into the other, and the track's
    edge, its loose sides, a wash's sand and a bank's mud wander by a metre or so;
  - no stretch of sand trap or drawn dirt inside the track is shorter than 40 m.
  Older ground versions (ground codes) are unchanged. 1.7.16 lays ground version 14, so everyone on a BeamMP server
  should update together.
- **Closing the game.** When BeamNG.drive closes, the app now removes everything it made first: the crowds' sounds, the
  spectators, signs and their lights, the puddles, the track's pieces, and its connection to the companion. Before,
  quitting straight from a level skipped that cleanup.

## 1.7.15 (2026-11-12)

- **The dips under bridges and the ramps off paved roads are solid now.** In 1.7.14 their shape near the edge of a
  1 km stretch of the course depended on which stretches each part of the game had at hand when it built the ground.
  The ground you see (built in several pieces) and the ground the car drives on (built separately) could then get
  different dips and ramps: shapes you drove through, and jagged slivers where pieces of ground met. Every part now
  reads the neighbouring stretches too, so they all build the same shape.
- Still ground version 13, the shape 1.7.14 meant to lay. 1.7.14 could lay it differently from place to place, so
  everyone on a BeamMP server should update to 1.7.15.

## 1.7.14 (2026-11-12)

- **Ground version 13: room under bridges.** Where the course's track passes under a road bridge, the ground goes down
  into a wide, smooth dip, so there are 5 m between the track and the bridge's girders. That's enough for a trophy
  truck coming in bouncing. The floor is flat under the deck and 5 m past it each way, the banks down and back up
  are no steeper than 10%, and the sides slope back to the ground (at most 8 m deep). A bridge the course passes
  under on a paved road is left to BeamNG.Earth, which lifts its decks over roads.
- **Ground version 13: no more steep road entrances.** Where the course leaves or joins a paved road that BeamNG.Earth
  cut into a hillside (or raised on a fill), the track met the road at the foot of a bank metres high. Now it ramps
  between the road and its own ground at 12% at most, cutting a notch through the bank. The asphalt itself is never
  touched.
- 1.7.14 lays ground version 13, so everyone on a BeamMP server should update together. Older ground versions (ground
  codes) are unchanged.

## 1.7.13 (2026-11-12)

- **A gap in the guard rail where the course goes through it.** Where the course leaves a paved road through a guard
  rail (onto a dirt road beside it, say), the rail now has an opening there: about 13 m where the course crosses
  straight, longer where it leaves at a shallow angle (up to about 60 m). Rails along the road the course follows, and the rail on the
  road's other side, stay.
- **Every country's flag.** The spectators' flags are the flag of the country you're driving in (the one in
  BeamNG.Earth's status bar), for all 250 countries and territories, no longer only Mexico's. Flags from flag-icons,
  country names from i18n-iso-countries (both MIT).
- **Wheel ruts are off by default.** The track's dirt textures are good enough on their own. Turn them on in the app's
  settings if you like them. If yours was on Auto (the old default), it's switched to Off once.
- **Spectators, canopies, trucks and course signs appear much sooner.** Crowds are put up from 900 m away (was 450 m)
  and course signs from 1200 m (was 600 m), and the app makes them twice as often and more at a time.
- **Less of everything vanishing for a second and coming back.** One cause: setting a GPS destination made the app ask for
  all the roads and trees around the car again, and with a course loaded that also happened on the way to each
  waypoint or when the route was lost for a moment. Now it only happens for a new destination with no course loaded,
  at most every 2 minutes.
- No ground changes: the same ground as 1.7.12 (ground version 12). The guard rail gaps are new, so everyone on a
  BeamMP server should update together.

## 1.7.12 (2026-11-12)

- **Spectators, canopies, parked trucks and course signs stay on the ground.** They were set on the first solid thing a
  ray from high above met, and sometimes that isn't the ground. For example, after BeamNG.Earth moves the world under
  you (every 15 km), the old place's collision stays where it was for a while, above the new ground. 1.7.10's re-measuring then lifted
  props that stood right into the air, and every one placed after them too. Now they stand on the terrain the car
  drives on wherever it's there, checked with a short ray onto it.
- **Ground version 12: no track relief on paved roads.** The track's whoops, berms and broken ground could reach onto a
  paved road running close beside the dirt track and make it lumpy to drive. Now nothing of it is on the asphalt or its
  shoulder (1.5 m past its edge), easing back in over the next 3 m. Older ground versions (ground codes) are unchanged.

## 1.7.11 (2026-11-10)

- **Road tiles up to 5 times faster to plan near the course.** Working out which mapped dirt roads the course follows
  (so BeamNG.Earth's wear stays off them, 1.7.7) was slow, and it was worked out again for every read of a cell's
  roads. In the 1.7.9 log, road tiles waited up to two minutes on it, so the ground's textured roads and the dirt track
  came late and the quick stand-in ground stayed longer. It now gives the same answer much faster, once per road.
- No ground changes: the same ground as 1.7.10 (ground version 11).

## 1.7.10 (2026-11-10)

- **The ground is built with the course's track in it, not before it.** When a piece of ground near the car was built
  before its stretch of the course was planned (driving fast, after a teleport, with downloads slow), it was built
  without the track and kept that way for the session. Where it met ground built later with the track, that showed as
  steps and walls in the ground, floating slivers and a wall the car could drive inside, and the track's texture came
  late. Now:
  - a build that needs a stretch waits for it (up to 45 s), and tries again when its data was still downloading;
  - one process plans each stretch while the others wait for its result, instead of all planning it at once, so
    the ground comes faster;
  - the track is planned 10 km ahead along the course (round its bends, not in a straight line from the car), the
    first 4 km with the same download priority as the ground itself;
  - the server's log says how far ahead the track is planned, and when a build had to wait or went without it.
- **Spectators, canopies and parked trucks no longer hang in the air.** Within 300 m of the car the ground under each
  one is measured again every few seconds and they are put back on it when it changed.
- **Ground version 11:**
  - no boulder lies on a road (paved or dirt, and clear of a paved road's shoulder);
  - where the course leaves or joins a paved road, its dirt track meets the asphalt at the edge instead of running onto
    the middle of the road. Crossings are unchanged.
  - Older ground versions (ground codes) are unchanged.

## 1.7.9 (2026-11-09)

- **BeamNG.Earth 1.9.1-beta** is the version inside the .exe. A source install downloads 1.9.1-beta, and 1.9.0, 1.8.2,
  1.8.1, 1.8.0, 1.7.x, 1.6.x and 1.5.x still work. 1.9.1 fixes world generation hanging while GitHub is down, distant
  scenery that failed to load after a crash, short freezes in towns and stalls after teleports. Nothing it changed
  touches the ground, so courses and ground codes make the same ground as 1.7.8.
- **The .exe updates itself.** At each start it asks GitHub whether a newer Offroad Companion is out and, if so, asks
  whether to install it now. Yes downloads the new .exe next to this one, checks it against GitHub's SHA-256 checksum
  and starts it. No starts this version. The old .exe stays, and starting it starts the new one, so shortcuts keep
  working. `--no-update-check` skips the question. The BeamMP server zip is still updated by hand.
- Includes 1.7.8's fix for spectators, canopies and parked trucks standing on the track.

## 1.7.8 (2026-11-09)

- **Spectators, canopies and parked trucks no longer stand on the track.** Three causes are fixed:
  - When the track's real place came in together with new crowd spots, the ones already standing kept their old place
    (worked out from the course's line with a guessed width). On a track that rounds a bend inside the line, or follows
    a road beside it, that could be on the track. They are now put up again past its edge.
  - Nothing is put up on a stretch until the companion has said where the track runs there.
  - A truck or canopy moved a few metres along its line to find level ground could end up nearer the track on the
    inside of a bend, or on another pass of the course. It now only moves where it is still clear of the track.
- No ground changes: courses and ground codes make the same ground as 1.7.7.

## 1.7.7 (2026-11-08)

- **BeamNG.Earth 1.9.0-beta** is the version inside the .exe. A source install downloads 1.9.0-beta, and 1.8.2, 1.8.1,
  1.8.0, 1.7.x, 1.6.x and 1.5.x still work. 1.9.0 changed how BeamNG.Earth works out a dirt road's smoothing, which
  stopped the course painter from grading the roads (fixed). Its first visit to each place plans the roads again.
- **The course no longer picks up BeamNG.Earth's dirt road wear where it follows a mapped dirt road.** On Baja, Mild,
  Rough and Extra, a mapped dirt road the course runs along (within 25 m of it, in its direction, for 40 m or more) is
  now treated as the course's own track: no potholes, pits or leans from BeamNG.Earth there either. Other dirt roads
  keep BeamNG.Earth's wear. Default and Flat are unchanged.
- **Ground version 10**: with that wear gone, ground version 9's softening of Baja's rough sections on mapped dirt roads
  is gone too, so they are as rough as the course's own track again. Version 9's section shares stay. Only Baja
  changes, and older ground versions (ground codes) are unchanged.
- **Turn notes** choices are now in the order Top, Left, Right, Bottom.
- The .exe carries BeamNG.Earth 1.9's new launcher module (the 3D map's sky from orbit).

## 1.7.6 (2026-11-06)

- **Every setting fits.** A Settings row too narrow for its choices (Track terrain's six, or any row at a bigger app
  size) now puts them under its name, on more lines if needed. Before this, Extra and Flat could be cut off.
- **App size setting** (top of Settings): − and + scale the whole app, its text, buttons, turn notes and map labels,
  from 70 % to 250 % in 10 % steps. It used to follow the app's width; now resizing the app only changes its room.
- **Ground version 9: Baja tuned for BeamNG.Earth 1.8.2.**
  - Rough sections are rarer, and the rougher the rarer: about 20 % of a course is fast, 40 % mild, 28 % rough and
    12 % extra rough (before: 10 %, 25 %, 40 %, 25 %).
  - Where the course follows a mapped dirt road, which BeamNG.Earth 1.8.2 already wears with its own potholes, the rough
    and extra rough sections are softer (their part over Mild at 65 %), so the two no longer pile up. Around the DANGER
    waypoints, and on the course's own track, they are as rough as before.
  - Only Baja changes. Mild, Rough, Extra, Default and Flat make the same ground as version 8, and older ground versions
    (ground codes) are unchanged.

## 1.7.5 (2026-11-06)

- **Track terrain: Auto is now called Baja**, the same ground as before (and still the default).
- **New Track terrain: Default**, BeamNG.Earth 1.8.2's own dirt track. The course's track is worn like any forest
  track: potholes, broken patches, deep pits and leans, with none of Offroad Companion's relief.
- **Flat smooths every dirt road**, as BeamNG.Earth was before 1.8.2: no potholes or leans on the course's track or
  on the dirt roads around it.
- **Leans are rare on Baja, Mild, Rough and Extra.** The other dirt roads keep BeamNG.Earth 1.8.2's potholes, but only
  about 1 road part in 20 leans to one side. The course's track itself stays as in 1.7.4: its own relief, no wear.
- A change of Track terrain now plans the roads again in BeamNG.Earth 1.8's server, so the new setting reaches every
  dirt road and not only the ones planned after the change.
- Without a course loaded, BeamNG.Earth's dirt roads are as BeamNG.Earth makes them. The course's track on Baja, Mild,
  Rough, Extra and Flat is the same as in 1.7.4 (ground version 8). Ground codes made on BeamNG.Earth 1.8.2 change,
  since the dirt roads around the course do.

## 1.7.4 (2026-11-06)

- **BeamNG.Earth 1.8.2-beta** is the version inside the .exe. A source install downloads 1.8.2-beta, and 1.8.1, 1.8.0,
  1.7.x, 1.6.x and 1.5.x still work.
- **The course's track stays the course's.** BeamNG.Earth 1.8.2 wears its dirt roads: potholes, broken patches, the odd
  deep pit and a lean to one side, and forest tracks the worst of all. The course's track is a track too, so on 1.8.2
  it would have had holes nearly 1 m deep. It now keeps its own ground (its relief, by its ground version), the same
  as on 1.8.1. The mapped dirt roads around the course keep BeamNG.Earth's wear.
- **No BeamNG.Earth update prompt.** BeamNG.Earth 1.8.2's launcher asks at every start whether to install a newer
  BeamNG.Earth, and would download BeamNG.Earth's own .exe beside Offroad Companion's. Offroad Companion's .exe never
  asks: the BeamNG.Earth inside it comes with Offroad Companion's releases.
- **BeamNG.Earth's data folder in the .exe.** 1.8.2 reads its billboards, direction signs and place search data from
  a data folder of its own; the .exe now carries it (the mapped billboards were missing from 1.8.0 and 1.8.1 .exes).
- The ground is the same as 1.7.3's (ground version 8). Players on 1.7.3 and 1.7.4 run different BeamNG.Earth
  versions, so their servers don't share built ground.

## 1.7.3 (2026-11-05)

- **Orange dirt roads on BeamMP, explained and prevented.** BeamNG.Earth 1.8 draws dirt roads, the course's track
  included, as rutted strips with materials that only its 1.8 game mod defines. An older BeamNG.Earth game mod (1.7)
  still works with a 1.8 server but lacks them, so the game shows its orange missing-material texture. On a BeamMP
  server every player gets the server's `Resources/Client/beamng_earth.zip`, so an old copy there does it to everyone
  running the Offroad Companion .exe 1.7.1 or newer.
  - The BeamMP server zip now also carries BeamNG.Earth's own BeamMP files (`Resources/Client/beamng_earth.zip` and its
    plugin) for the BeamNG.Earth version inside the .exe. Unzipping it on the server keeps both mods matched.
  - The app shows a red line under the map when the game's BeamNG.Earth mod is older than its server, saying what to
    replace (on BeamMP: the server's `beamng_earth.zip`; in single player: the old copy in your mods folder).
- The ground is the same as 1.7.2's (ground version 8).

## 1.7.2 (2026-11-04)

- **Ground version 8: wider tracks.** A track gets its full width (now 10 m) with much less room around it: open
  desert with a little relief or a few bushes within 10 m is enough. A wash or canyon floor about 10 m wide now gets
  about 6 m instead of 4-5 m, and the narrowest shelf on a hillside 4-5 m instead of 3-4 m. **Track size** still
  scales them all.
- **Rounded turns.** Course files' points are often hundreds of metres apart, and the track turned on the spot at each
  one: straight lines from point to point. Each corner is now an arc, as wide as the corner allows (up to a 250 m
  radius) while staying within 12 m of the course's corner. A sharp hairpin keeps its point. Courses recorded with
  close points stay as they are. The signs, crowds and turn notes are told where the track went, so they stay beside
  it.
- Ground versions 1-7 are unchanged; replays keep their own ground.

## 1.7.1 (2026-11-04)

- **BeamNG.Earth 1.8.1** is the version inside the .exe. A source install downloads 1.8.1-beta; 1.8.0, 1.7.x, 1.6.x
  and 1.5.x still work.
- **Road plans with the track stay with their course.** 1.8 keeps a place's road plans across updates and shares them
  between the players of a BeamMP server and in baked packs. Plans that carry a course's track are now kept and
  shared only for the same ground code, so a player with another course, or none, never gets them. BeamNG.Earth's own
  plans are never used for a course either. 1.8's experimental world bundles are not used while a course is loaded.
- **Roads beside the course come out as BeamNG.Earth makes them.** The cells the track runs through now take a road's
  lanes and bridges from its home cell, as 1.8 does elsewhere, so they agree with the cells around them (1.8 fixed
  bridges drawn twice at two heights this way). Their road details are kept under an id of their own.
- **No fences or props across the course.** 1.8 places mapped chain-link fences, noise walls, containers, barns,
  billboards, towers, picnic tables and bus shelters. Where the course crosses a fence or noise wall there is now a
  gap, like a ranch gate, and the other props within 6 m of the course line (plus their size) are left out.
- **The track's ruts follow 1.8's dirt strip.** 1.8 draws dirt roads as rutted strips again, the course's track
  included. The wheel ruts now follow that strip, and sand traps, rock sections and crawls still show the ground
  itself.
- **No texture rebuilds from the mod's dates.** The mod's files are now dated in the past in every time zone, as
  BeamNG.Earth 1.8.1 does with its own. Dated in the future west of UTC, the game could rebuild the ground's textures
  at every new block. Server owners: replace `Resources/Client/offroad_companion.zip` with this release's.
- The ground is the same as 1.7.0's (ground version 7).

## 1.7.0 (2026-11-01)

- **Ground version 7: more variety along the track, only where the place has it.**
  - **Sand traps**: deep soft sand where a dry wash crosses or runs along the course (most of them), on desert canyon
    floors and by the sea (some), now and then on open flat desert. The track sinks into the sand about 25 cm, its
    floor churned, the sand thrown up beside it. Never on lakes, rarely on mapped dirt roads.
  - **Rock sections** in canyons and on rocky hillsides: rock underfoot, stronger ledges and lumps, lower whoops,
    loose gravel at the edges and more boulders beside the track.
  - **Gravel** on alluvial fans (a desert track on a steady 2.5-12 % grade), in green-country creek beds, on broken
    ground on the way into the rocks and on dirt roads in the hills: gravel underfoot, a little smoother, a low
    windrow of gravel along the edges.
  - **Rock crawls** (Auto): about 7 in 10 DANGER waypoints that sit in a canyon become a 70-160 m staircase of
    tilted rock shelves, with 30-70 cm boulders in the track, a clear line weaving between them and bigger boulders
    beside it. The waypoint's ditch or kicker gives way to it.
  - Sand traps, rock sections and crawls show the ground itself: the dirt track is not painted over them.
  - Each stretch decides from its place on the Earth, so everyone on the same course gets the same sections. Ground
    versions 1-6 are unchanged; replays keep their own ground.
- **The Big map button shows without a course too.** With no course, the turn notes and the street stay, and the
  route's buttons are hidden.
- **Hide the app.** A **▾** at the end of the tabs folds the app into a small "Offroad Companion" button in its top
  right corner, the way the Race Control app does; click it to bring the app back. A key can be bound to it under
  Options, Controls, "Offroad Companion: hide or show the app" (none by default). While it is hidden, the game sends
  it no updates, and it stays hidden until you show it.

## 1.6.13 (2026-10-31)

- **No more walls across the course from a motorway bridge.** Where the course runs off the roads under a motorway
  bridge (the Libramiento de Ensenada near 31.909° N, 116.547° W), BeamNG.Earth could build the bridge's deck a metre
  or two over the course's ground, a slab ending in a tall wall that the course ran into. Motorway bridges were left
  alone, since only the short off-road bridges were flattened.
  - Now a motorway bridge over the course is judged by its headroom, the same way as the low overpasses: one whose
    deck would stand less than 6.5 m over the course becomes a crossing at ground level, and one high enough (over a
    canyon) stays. Only bridges on the course are touched, and it is checked once when the roads are built.
- **Parked trucks and canopies stand on the ground.** Before one is placed, the game's ground is checked under its
  middle and four sides. If a roof or a wall is under it, or the ground drops more than about half a metre across it, it
  moves a few metres along the line, or is left out. So none sits on a building or floats off a hillside. People,
  fences and flags are placed as before.
- The ground is the same as 1.6.9's (ground version 6).

## 1.6.12 (2026-10-31)

- **No more trees hanging in the sky.** Since 1.6.8, loading a course near the car had BeamNG.Earth send its trees
  and far buildings again while the game still kept the old ones (BeamNG.Earth 1.7.2+ keeps them across rebases and
  teleports). The new trees went into the old tiles, placed from where those were first made, and the old tiles away
  from the car were never dropped, so far-off trees could hang in the air.
  - Now the game itself drops its roads, buildings and trees round the car first, then asks for them again, built
    for the new course.
- The ground is the same as 1.6.9's (ground version 6).

## 1.6.11 (2026-10-30)

- **BeamNG.Earth 1.7.3** is the version inside the .exe. A source install downloads 1.7.3-beta, and 1.7.2, 1.7.1,
  1.7.0, 1.6.x and 1.5.x still work. BeamNG.Earth's development builds (1.7.2-beta.dev.37 and the like) count as the
  release they come before.
- Its faster world building and its fix for roads that never loaded on Windows (a lock file left behind) come with it.
  Nothing in the companion needed changing for them.
- The ground is the same as 1.6.9's (ground version 6).

## 1.6.10 (2026-10-30)

- **New crowd sound.** The spectators now cheer and clap with mglennsound's "AF Crowd Cheer Clapping LOOP" from
  Freesound. It is a seamless 22 s loop, and each crowd starts it at one of three points, so crowds side by side are
  never in step. It is public domain (CC0), so the sound files can be shared with the project. The Mixkit recording
  used since 1.4 is gone.
- **Offroad Companion is open source under the MIT License** (`LICENSE`).
- The ground is the same as 1.6.9's (ground version 6).

## 1.6.9 (2026-10-30)

- **Smoother, more natural track terrain.** The game's ground is a grid of triangles 2 m apart. Many of the
  track's shapes were narrower than that: the windrows along the edges, the sand on the outside of the turns, the
  small bumps, the rut chop, the rock ledges' steps and the edge of a banked corner. On the grid they came out as saw
  teeth and lone spikes that looked like polygons and felt like them under the tyres.
  - Now no shape is narrower than about 6 m, and nothing changes over less than about 3 m.
  - Whoops are a little longer.
  - Broken ground rolls in long swells, and rock ledges step softly.
  - The windrows and the sand on the outside of the turns are wide, soft mounds.
  - A banked corner is a smooth bowl with its lip just past the edge.
  - The tallest spots ease into their limit instead of flattening off.
  - Kickers keep their place and height, with a softer back.
- The terrain is as rough and as tall as before, only rounder. The sharpest change between neighbouring points of the
  grid is about a third of what it was.
- **Ground version 6.** Everyone racing together needs 1.6.9. Replays keep the ground they were recorded on.

## 1.6.8 (2026-10-29)

- **BeamNG.Earth 1.7.2** is the version inside the .exe. A source install downloads 1.7.2-beta, and 1.7.1, 1.7.0,
  1.6.x and 1.5.x still work.
- **A new course clears the place it loads in.** BeamNG.Earth 1.7.2 builds buildings, street furniture, trees and
  far buildings once per map tile and keeps them in the game across rebases and teleports near. A course loaded
  where you already were (or a change of track size or terrain) would have kept buildings and trees standing on the
  new track. Now BeamNG.Earth sends the tiles round the car again, built for the new course.
- **The in-game track works with BeamNG.Earth 1.7.2's map tiles** (only used with BeamNG.Earth's own .exe, without
  the course painter). It is drawn on the new tiles and drawn again after each rebase.
- The ground is the same as 1.6.4's (ground version 5).

## 1.6.7 (2026-10-29)

- **Roads and buildings no longer get stuck at 0 with a course loaded.** This was a deadlock between the course's
  track and BeamNG.Earth 1.7's bridge finder (grade separation). Laying the track needs the area's road details,
  and the bridge finder looks at the neighbouring map areas to work those out. Those neighbours then needed the track
  laid first, so each side waited on the other forever. It happened where the map has short tunnels nearby, as in
  Ensenada.
  - The bridge finder now reads the map's roads without the track. The track takes no part in where bridges go.
- The ground is the same as 1.6.4's (ground version 5).

## 1.6.6 (2026-10-29)

- **The ground, roads and buildings load again with a course loaded.** In the .exe, every one of BeamNG.Earth's
  worker processes (about ten) started its own planner of the track ahead of the car, all fetching map data and
  planning at once. The ground, roads and buildings waited behind them ("Loading ... roads & buildings 0/32"), and the
  server log filled with "no track prefetch: daemonic processes are not allowed to have children". Now only the
  server's own process plans ahead, as in a source install.

## 1.6.5 (2026-10-29)

- **Roads and buildings load again.** In 1.6.4 the loading could stall at "roads & buildings 0/32": BeamNG.Earth's
  road builders waited on the ground to find the rutted sections, while the ground waited on the roads. The roads
  now only use the ground already planned (the track is planned ahead of the car), and never wait.
- The ground is the same as 1.6.4's (ground version 5).

## 1.6.4 (2026-10-29)

- **Banked corners on rough ground.** Some tight corners tilt into the turn like a Baja bowl: the outside is pushed
  up into a lip of dirt that eases back into the ground, and the inside is dug a little.
  - The tighter the corner and the rougher the ground, the likelier it is banked. On Rough about a third of the
    tightest corners are, on Extra most of them, never every one. None on Flat or Mild, on straights or in rock.
  - The bank eases in and out with the corner itself, so there is no step.
- **Rutted sections on Mild or rougher ground.** Some stretches are worn by the tyres: the floor lower, windrows of
  dirt thrown to the edges, the ground chopped up, and braided wheel ruts that wander and split.
  - More of them where the track is narrow and the ground rough, fewer on graded roads, none on Flat.
  - The game's ground is a 2 m grid, so the narrow grooves are drawn on the track. The ground itself takes the worn
    floor, the windrows and the chop.
- **Ground version 5** for both. Everyone racing together needs 1.6.4. Replays keep the ground they were recorded on.

## 1.6.3 (2026-10-28)

- **BeamNG.Earth 1.7.1** is the version inside the .exe. A source install downloads 1.7.1-beta, and 1.7.0, 1.6.x and
  1.5.x still work.
- **Power line towers don't collide anymore.** BeamNG.Earth 1.7's high-voltage lattice towers no longer block the
  car (it drives through them), so a tower on or beside a course can't stop a race. Substation equipment behind its fences stays solid.
- **Sand and gravel layers follow BeamNG.Earth 1.7.1's ground photo setting.** Their names now start with bngEarth,
  so they always match the other ground layers' size (1024, 2048 or 4096).
- **Lane details kept where the course runs:** the map areas the course passes through keep BeamNG.Earth 1.7.1's
  OpenStreetMap lane tags.
- **The .exe includes BeamNG.Earth 1.7.1's new data files:** British Columbia's lidar and photo indexes, and the
  highway signs' lettering and state outlines.

## 1.6.2 (2026-10-28)

- **Spectators stay off the road.** They stand a clear 3 m past the track's edge, with canopies and parked trucks
  further back. They also keep off every road and dirt track OpenStreetMap has around them, not only the ones in the
  game's road map.
- **Round the trees.** Where the course runs into trees, the track bends round them to the nearest level free ground.
  Where there's no room, the trees, bushes and rocks on the track or on a road the course follows are taken out.
  BeamNG.Earth's tree cache is now kept per ground code, so trees from another course never come back.
- **No more grass strip on a bare desert track.** Grass and scrub grow on the track only where the land beside it has
  them, over its edges and (on wide tracks, some stretches) down the middle between the wheel paths, which stay bare.
- **Gentler, rarer washes.** A wash is now a dry streambed: an eased bank down, a flat floor 6-18 m long, an eased
  bank up. Most are 15-45 cm deep, now and then 70 cm, about one per km. The DANGER ditches have the same shape.
- **Wet ground looks wet.** The ground and roads go darker and glossier with the wetness.
- **Puddles show from about 450 m ahead.** Their look depends on the rain:
    - brown water while it rains or just rained;
    - muddier later that day;
    - mud holes a day or more after.
- **Ground version 4** for all of the ground changes. Replays keep the ground they were recorded on.

## 1.6.1 (2026-10-28)

- **Track terrain defaults to Auto.** Settings saved with Rough (the old default) switch to Auto once. If you pick
  Rough again after that, it stays.
- **Choose where the data goes.** The first start of the .exe asks where to keep the data that grows: BeamNG.Earth's
  map downloads (up to 20 GB) and Offroad Companion's planned tracks, replays' ground and your tracks.
  - **Enter** keeps it on the system drive. **F** lets you choose a folder, for example on another drive.
  - What is already there can be moved over, or you can start empty.
  - `--pick-data-dir` asks again.
- **Each release now comes with a source code zip,** and this changelog.

## 1.6.0 (2026-10-28)

- **BeamNG.Earth 1.7.0** is the version inside the .exe. A source install downloads 1.7.0-beta, and 1.6.x and 1.5.x
  still work.
- **Railway crossings where the course runs:** the map areas the course passes through keep BeamNG.Earth 1.7's
  level crossing details (gates, lights, crossbucks).
- **The .exe includes BeamNG.Earth 1.7's new data files:** the climate map, oil wells, refineries, the map data index
  and the Windows certificate store support.
- **BeamNG.Earth 1.7's new Rocks setting** also hides the boulders beside the track. For racing together, everyone
  should use the same setting.

## 1.5.9 (2026-10-28)

- **The ground under the course matches the real place.** This is ground version 3: older replays keep their own
  ground.
  - Sand in dry washes, desert canyon floors and beaches.
  - Mud on the banks of rivers and lakes that hold water all year, and in wetlands.
  - Gravel in green country's creek beds and over rocky ground.
  - Packed dirt on graded roads, dry lake beds and tracks through grassland.
  - Loose dirt on a desert track's sides and the outside of turns.
- **Wet ground after rain** (Settings, on by default). The ground is as wet as the real rain of the last 3 days left
  it at that place, and at least damp while the game's own rain falls.
  - It grips less, gradually: a shower barely shows, a soaked track slides. Sand and mud stay as they are.
  - When the ground is soaked, water stands in the track's closed dips, like the troughs between whoops.
- **Share a ground code.** Settings shows the full code with a **Copy** button. A friend with the same course loaded
  pastes it and presses **Use**, and gets exactly the same ground.

## 1.5.8 (2026-10-28)

- **Everything closes neatly.** About 10 seconds after the game closes, the world server and BeamMP stop and the
  window closes.
- **Closing the window first** stops them too.
- **A leftover BeamMP launcher is closed at start.** One left running by an earlier start broke the next BeamMP
  session ("No players... something is wrong", ping "?").

## 1.5.7 (2026-10-27)

- **SCORE courses that stopped loading** ("mismatched tag") load again. SCORE's site started returning a web page
  instead of the course file, and the course is now found from that page.

## 1.5.6 (2026-10-26)

- **Everything in one program:** `OffroadCompanion-<version>.exe`, with BeamNG.Earth, its server and Python inside.
  There is no Python to install and no setup step.
- **It finds the game's user folder** (also one moved out of AppData), installs both mods and starts the game.

## 1.5.5 (2026-10-26)

- **BeamNG.Earth 1.6.3 support.**
- **Natural cut banks.** Where BeamNG.Earth cut a bare cliff into a hillside beside the dirt track, there is now a
  sloping bank, as a grader leaves it (ground version 2).

## 1.5.0 to 1.5.4 (2026-10-25 to 26)

- **BeamNG.Earth 1.6 support:**
  - The dirt track is painted into the ground's photo.
  - **Teleport to start** plans the track before the ground is built.
  - Plan and revisit caches are kept per ground code.
- **Replays follow the recording.** BeamNG.Earth's world moves to where each moment was recorded.
- **Replays get their recorded ground back.** That is the course, its settings and its ground code.
- **Long recordings are split before 2 GB**, which BeamNG can't play back after a restart.
- **BeamMP fixes:**
  - Your car is held still while the ground loads.
  - BeamNG.Earth's big map draws again with no other players.
  - The mod is switched back on after leaving a server.
- **Spectators:**
  - **Lots** lines the course like a Baja race crowd, bigger near towns.
  - Crowds light up at night with campfires, lanterns and light towers.
  - Crowd sound is a seamless loop near each crowd.
- **The source setup only downloads a BeamNG.Earth version the companion was made for.**

## 1.3 to 1.4 (2026-10-22 to 25)

- **Track terrain:**
  - Whoops, washes, kickers, berms, broken ground and rock ledges along the course (**Mild**, **Rough**, **Extra**,
    **Flat**).
  - **Auto** mixes fast, mild, rough and extra rough sections, with hazards at the course's DANGER markers and boulder
    fields.
- **The same ground for everyone:**
  - Ground versions and a golden test.
  - Missing data is never frozen into the ground.
  - The ground code names exactly one ground.
  - Ground snapshots for replays.
- **The track is planned ahead of the car,** so the ground comes in with its track.
- **Spectators** at the start, finish, checkpoints, jumps and hazards (**Some** / **Lots** / **Off**), with cheers.
- **Make track:** record a drive or tap points on the map, then save and race it.

## 1.2 (2026-10-23)

- **Renamed** from BeamNG.Earth GPS to **Offroad Companion**. Settings, replays, tracks and planned ground move over
  by themselves.
- **Course markers** as desert races use them: VCP boards, CHECKPOINT stop signs, START and FINISH banners, course
  stakes, and (on **Full**) arrows, DANGER AHEAD and speed zone boards.
- **Wheel ruts** where the dirt track blends into the ground.
- **The whole course on the map,** north up, with checkpoints and your progress.

## 1.0 to 1.1 (2026-10-21 to 22)

- **Road navigation:**
  - Search addresses and places.
  - Turn-by-turn directions in English or Spanish, with reroute.
  - BeamNG.Earth's route arrows and Autodrive.
  - A street map that turns with the car.
- **Race courses:**
  - Sources: SCORE, race.mx, OpenStreetMap raceways, GPX / KML / KMZ files, links.
  - Course guidance: the course line on the ground, rally-style corner calls, race mile, VCPs and checkpoints hit or
    missed, speed zones, off-course and wrong-way warnings, lap and course times.
- **A dirt track** painted along the course where no road runs.
- **A clear course** without buildings, walls or low bridges in the way. The route you follow is cleared too.
