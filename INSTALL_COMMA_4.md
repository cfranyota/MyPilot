# Put MyPilot on a comma 4

**This is for a parked test only.** MyPilot has never been built or run on a real comma 4. It changes how steering, gas and
braking are controlled, so passing these checks does not mean it is safe to drive with.

Don't use comma's setup screen (`cfranyota/mypilot-1.0`) for a first install. You only get there after a factory reset, which erases your
current software, drives and settings. The steps below keep your current software, so you can go back.

## Before you start

- [ ] Your comma 4 works now, with its current software.
- [ ] Park outside on level ground, near good Wi-Fi. Never do this in a closed garage: a Prius can start its engine by itself.
- [ ] Set the parking brake and turn the car off. Keep the comma 4 plugged in and powered the whole time.
- [ ] Have this Mac on the same Wi-Fi as the comma 4.
- [ ] Write down what's installed now, from the comma's software settings: version and branch.

## 1. Turn on SSH

On the comma 4, with its current software:

1. Open Settings, then Developer.
2. Turn on SSH.
3. Tap SSH keys and enter `cfranyota`.
4. Open Settings, then Network, and note the IP address, such as `192.168.1.50`.

On the Mac, in Terminal, with your own IP address:

```bash
ssh comma@192.168.1.50
```

Say `yes` if it asks about a new device. Run everything below in this window, on the comma.

**Stop here if SSH doesn't connect.** It is your easiest way back.

## 2. Download MyPilot next to your current software

This doesn't change what's running. First check the free space. The `Avail` column should say at least 5G:

```bash
df -h /data
```

Download the code:

```bash
cd /data && GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 --shallow-submodules --recurse-submodules -b mypilot-1.0 https://github.com/cfranyota/MyPilot.git mypilot-new
```

Download comma's large files, about 900 MB:

```bash
cd /data/mypilot-new && ./tools/lfs.sh pull
```

Check it. The driving model should be about 69M, not a few bytes:

```bash
git log -1 --oneline && ls -lh openpilot/selfdrive/modeld/models/driving_supercombo.onnx
```

If anything here fails, stop. Your current software is untouched. You can delete the download with `rm -rf /data/mypilot-new`.

## 3. Switch to MyPilot

The car must be off. This keeps your current software in `/data/openpilot-before`, then restarts:

```bash
[ ! -e /data/openpilot-before ] && [ -d /data/mypilot-new ] && cd /data && rm -f openpilot/.overlay_init && mv openpilot openpilot-before && mv mypilot-new openpilot && sudo reboot
```

The first start is slow, because the comma has to build MyPilot. It may also update its own system software and the safety chip. Wait for
it to finish and **don't unplug it**. Leave the car off until you see the home screen.

If it says "openpilot failed to build", take a photo of the message, then go back (next section).

## The way back

**Way 1: switch back over SSH.** This works even if the screen is stuck. Turn the car off first, connect as in step 1, then run:

```bash
[ -d /data/openpilot-before ] && [ ! -e /data/mypilot-tried ] && cd /data && mv openpilot mypilot-tried && mv openpilot-before openpilot && sudo reboot
```

Your drives and settings stay. It may update the system software and safety chip again, so keep it plugged in. Check that the
software settings show the version and branch you wrote down.

**Way 2: factory reset, if SSH doesn't work.** This erases everything on the comma, including drives that aren't uploaded. Restart it and
tap the screen while it starts, then choose to reset. In setup, pick openpilot, or enter `openpilot.comma.ai`.

**Way 3: if it doesn't start at all.** Follow the steps at <https://flash.comma.ai> on a computer. This also erases everything.

Don't use Uninstall in MyPilot to go back. It also leads to a factory reset.

## If it doesn't start

Leave the car off and keep the comma plugged in. Take a photo of the whole error, and scroll down if it's long. If SSH works, this shows the
last messages without changing anything (use your own IP address):

```bash
ssh comma@192.168.1.50 'cat /VERSION; cd /data/openpilot && git log -1 --oneline; ls -lh openpilot/selfdrive/modeld/models/driving_supercombo.onnx; tmux capture-pane -p -S -400 | tail -150'
```

Then go back with the steps above.

## 4. Checks with the car off

- [ ] The home screen shows your car. Swiping and tapping work, and nothing is cut off.
- [ ] Menu > Software shows branch `mypilot-1.0`.
- [ ] Every menu opens and goes back: Drive, Steer, Look, Alerts, Network, Software, Device and More.
- [ ] Menu > Device > Driver camera preview shows you clearly, and says "driver detected".
- [ ] The comma isn't unusually hot, and it hasn't restarted by itself.

Now set it up for the next checks:

- [ ] Menu > Drive > **Enable openpilot: off**
- [ ] Menu > Steer > **MADS: off**. It starts on, and can keep steering after you brake.
- [ ] Menu > Drive > **Smoother gas and brakes: off**. It's normal if it isn't listed until the car has been on once.
- [ ] Menu > Look > **Blind spot display: on**
- [ ] Menu > Look > **Screen sleep**: 5 minutes, or pick Off to keep the screen on

## 5. Checks with the car on, openpilot off

Stay in Park with the parking brake on and your foot on the brake.

- [ ] Turn the car on. The driving screen appears within about a minute, with 0 mph and P lit.
- [ ] It says it's in dashcam mode. That's expected with openpilot off.
- [ ] No message says the car isn't recognized, or that there's a camera, CAN or communication problem.
- [ ] The car's own dashboard has no new warning lights.
- [ ] Left and right turn signals show the correct arrow.
- [ ] The brake lights on the drawn car come on when you press the brake.
- [ ] Turn the steering wheel a little. The wheel icon turns the same way.
- [ ] With people and cars well clear and your foot firmly on the brake, shift through R, N and D, then back to P. The lit letter
      matches each time.
- [ ] Watch it for 10 minutes. The screen stays smooth, with no freeze, restart or heat warning.
- [ ] Turn the car off. The comma goes back to the home screen.

## 6. Checks with the car on, openpilot allowed

Only continue if everything above passed. With the car off, turn on Menu > Drive > **Enable openpilot**. Leave MADS off.
Then turn the car on and stay in Park, with the parking brake on and your foot on the brake.

- [ ] There are still no error messages or new dashboard lights.
- [ ] Press the cruise main button, then SET. openpilot must **not** turn on in Park.
- [ ] The steering wheel doesn't move or pull by itself.
- [ ] The car doesn't try to move, and the engine doesn't rev in a way you wouldn't expect.
- [ ] Press the cruise main button again to turn cruise off, then turn the car off.
- [ ] Menu > Drive > **Enable openpilot: off** again.

## Go back right away if

- the steering wheel, brakes or gas do anything you didn't ask for
- the dashboard shows a new warning light
- openpilot turns on while in Park
- the comma restarts, freezes, overheats or shows an error that comes back

Turn the car off, then use Way 1. If a dashboard warning stays on after going back, unplug the comma and have the car checked before driving.

## Use your own sounds

This is optional: Cabin already has engage and disengage sounds. Do it with the car off. Your own sound files stay on your Mac and your comma: they are never part of MyPilot on GitHub.

On the Mac, in Terminal, from the MyPilot folder, with your own IP address:

```bash
ssh comma@192.168.1.50 'mkdir -p /data/mypilot_sounds'
```

```bash
scp tools/mypilot_sim/local/my_sounds/*.wav comma@192.168.1.50:/data/mypilot_sounds/
```

Restart the comma, then open Menu > Alerts and pick "Cabin" on the Sounds card. Your sounds play instead of Cabin's. The files are `engage.wav`, `disengage.wav`, `refuse.wav` and `chime.wav`, each 48 kHz, 16 bit, mono and up to 4 seconds. Cabin's sound plays for any that are missing.

## After the checks

**Go back with Way 1 before you drive.** Then send Claude your list, with photos of anything that failed or looked wrong. A first drive
needs its own plan, starting with openpilot off.

If you stay on MyPilot, the comma can download whatever you push to `mypilot-1.0`. Push only what you want on the device.
