# MyPilot simulator

Runs the real comma 4 screen in a window on this Mac, with a pretend 2022 Prius on a pretend drive. No comma device or car needed.

**To start:** double-click `start.command`. **To stop:** close the window.

Click and drag with the mouse where you'd touch the screen. After you change the UI's code, close the simulator and start it again.

## Navigation

It's off for now and planned for a later release. To bring it back, set `NAVIGATION_RELEASED` to `True` in
`openpilot/selfdrive/navigation/__init__.py`.

## Your stats

It starts with a made-up week of driving. Each pretend drive is added when the car turns off, with one hard stop at the end.

## The drive

It's parked for the first 8 seconds, so you can see the home screen and open the menus. Then it drives for 104 seconds, and repeats:

| Seconds after the start | What happens |
| --- | --- |
| 0 | Parked |
| 13 | openpilot turns on and speeds up |
| 34 | Signals left with a car in the blind spot, then changes lanes |
| 46 | "Pay attention" |
| 50 | Follows a slower car to a stop, then drives off |
| 74 | Stops at a red light with no car ahead, so the edge of the screen swirls red, then drives off |
| 96 | Red "Take control immediately", then you brake to a stop |

To change it, edit `car.py`.

## Options

Run these in Terminal, from the project folder:

- `tools/mypilot_sim/start.command --size 3`: how big the window is, from 1 to 3 (normally 2)
- `--shots folder`: saves a picture every second
- `--stop-after 90`: closes by itself after 90 seconds
- `--mapbox` (only when navigation is on): asks for your own Mapbox token, then uses real streets and real address search. The token isn't saved. It stays parked for a
  minute first, and the drive and route are still pretend
- `--car HONDA_CIVIC_BOSCH`: pretend to be another car, by the name openpilot has for it. Its pictures come from `local/car_photos/pictures`
- `--hidden`: no window, for use with `--shots` and `--stop-after`

## What isn't real

- The route is made up and the same wherever you go. There's no sound.
- Address search gives made-up places and sends nothing. Search for "none" or "offline" to see those messages.
- comma's own pictures that aren't downloaded show as plain rings.
- It's less smooth than on a comma 4, and edges look rougher.
- Settings you change are forgotten when you close it.
- It only shows the screen. It doesn't test openpilot's driving, or that MyPilot runs on a comma 4.

## The `local` folder

`local` has the parts made for this Mac: Python packages, Cap'n Proto and fonts. Git ignores it, so it isn't backed up or shared,
and the simulator won't start without it. `build.sh` compiles the rest into git-ignored files, and only again when that code changes.
