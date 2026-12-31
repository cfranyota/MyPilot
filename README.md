<div align="center">

<img src="docs/assets/vibepilot/logo.webp" alt="Vibepilot logo: the letters V and P over a road at sunrise" width="420">

<h1>Vibepilot</h1>

<p><b>A vibe-coded openpilot fork for the comma four, with sunnypilot as its base.</b></p>

<p>
  <a href="#built-on-sunnypilot">Built on sunnypilot</a> ·
  <a href="#the-driving-screen">Driving screen</a> ·
  <a href="#every-setting">Settings</a> ·
  <a href="#jetlink">Jetlink</a> ·
  <a href="#install">Install</a>
</p>

<img src="docs/assets/vibepilot/driving.webp" alt="The driving screen while openpilot controls steering, gas and brakes" width="100%">

</div>

> [!WARNING]
> **Vibepilot is a driver assistance system. It does not make your car autonomous.** Keep your eyes on the road and be ready to take over at any time.
> It's a personal, experimental project, driven so far by its maker in one 2022 Toyota Prius. Not every option has been tested on the road.

## Built on sunnypilot

**Vibepilot uses [sunnypilot](https://github.com/sunnypilot/sunnypilot) as its base**, together with comma's [openpilot](https://github.com/commaai/openpilot) 1.0. Here's what comes from where:

| From | What Vibepilot uses |
| --- | --- |
| **sunnypilot** | MADS (steering separate from cruise), its [car support](https://github.com/sunnypilot/opendbc) and safety code, pausing with the turn signal, blocking lane changes at a road edge, blind spot support, quiet mode, and the green light and lead car chimes |
| **openpilot 1.0** | The main driving software, driving models, driver monitoring and device software |
| **[Jetlink](https://github.com/zoompilot/jetlink)** | Running the large driving model on an iPhone |
| **Vibepilot** | The driving screen, home screen, driving stats, card menus, icons, color themes and sounds, plus MADMAX, acceleration profiles, faster takeoff, lane centering and automatic lane changes |

> This project uses software from Haibin Wen and SUNNYPILOT LLC and is licensed under a custom license requiring permission for use.

Vibepilot is not made or endorsed by sunnypilot or comma.ai. "Vibe-coded" means it was built by describing ideas to AI coding tools. StarPilot and FrogPilot inspired some of the features and menus.

## Highlights

- **Steering that stays on:** MADS keeps steering when you brake or cancel cruise.
- **A new driving screen:** your own car on a night road, with the cars your radar sees.
- **MADMAX:** follows closer in slow traffic, switched from the lane keeping button.
- **Lane changes your way:** automatic after a wait, one lane per signal, or openpilot's normal nudge.
- **The large model on your iPhone:** Jetlink runs it over a USB cable.
- **Your car in the pictures:** it picks your car automatically, with pictures for 146 cars and a Prius for the rest.
- **Big card menus:** two cards at a time, made for the comma four's small screen.

*The pictures on this page come from Vibepilot's [simulator](tools/mypilot_sim/README.md), with a pretend drive and a simplified driver monitoring icon.*

## The driving screen

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/driving.webp" alt="openpilot driving" width="100%"><br><sub><b>openpilot is driving.</b> Blue glow along the lane lines, ripples around your car and a green border mean it controls the gas and brakes too.</sub></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/mads.webp" alt="Only steering" width="100%"><br><sub><b>Steering only (MADS).</b> Lane lines turn plain white and the border turns blue. You control the gas and brakes.</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/car-ahead.webp" alt="Following a car" width="100%"><br><sub><b>Car ahead.</b> Shows its distance and speed. The path turns yellow, orange, then red as the car plans to slow down.</sub></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/stopping.webp" alt="Stopping with no car ahead" width="100%"><br><sub><b>Planning a stop.</b> The border swirls red when the model plans to stop with no car ahead, such as at a light or stop sign.</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/blind-spot.webp" alt="Car in the blind spot" width="100%"><br><sub><b>Blind spot.</b> The next lane turns red and that side of the border pulses orange.</sub></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/lane-change.webp" alt="Lane change message" width="100%"><br><sub><b>Lane change.</b> Small messages sit in a box in the middle.</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/madmax.webp" alt="MADMAX turned on" width="100%"><br><sub><b>MADMAX.</b> The border swirls red the whole time it&#39;s on.</sub></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/take-control.webp" alt="Take control immediately" width="100%"><br><sub><b>Take control.</b> Serious warnings fill the screen in every theme.</sub></td>
  </tr>
</table>

**Down the left side:** the confidence ball, your set speed, the lanes with 1 to 3 distance bars, and driver monitoring. The lanes turn green while the car steers. The small car and its bars only appear when there's a car ahead.

**On the right:** a power gauge in kW. It's an estimate based on a Prius, so treat it as a rough guide in other cars.

**The speed limit sign** appears when your car reports a speed limit.

## Home and driving stats

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/home.webp" alt="Home screen" width="100%"><br><sub><b>Home.</b> Your car, connection and alerts.</sub></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/stats.webp" alt="Driving stats" width="100%"><br><sub><b>Stats.</b> Your last drive with hard braking in red, the last 7 days, time on openpilot, the gap you keep and look-away alerts.</sub></td>
  </tr>
</table>

## Every setting

Tap the menu button on the home screen. Swipe sideways for more cards and swipe down to go back. On a card with choices, tap anywhere to move to the next one. A lock means the setting isn't available right now, and tapping the card tells you why.

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/menu-1.webp" alt="Main menu page 1" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/menu-2.webp" alt="Main menu page 2" width="100%"></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/menu-3.webp" alt="Main menu page 3" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/menu-4.webp" alt="Main menu page 4" width="100%"></td>
  </tr>
</table>

Some cards only appear on cars that support them. Options that change how the car drives start **off**, except MADS.

### Drive

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/drive-1.webp" alt="Drive menu page 1" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/drive-2.webp" alt="Drive menu page 2" width="100%"></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/drive-3.webp" alt="Drive menu page 3" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/drive-4.webp" alt="Drive menu page 4" width="100%"></td>
  </tr>
</table>

| Setting | What it does | Starts as |
| --- | --- | --- |
| **Driving personality** | **Aggressive** follows closer, with firmer gas and braking. **Standard** is recommended. **Relaxed** keeps Standard's distance with gentler acceleration. The distance button on the wheel changes it on supported cars. | Standard |
| **Acceleration** | **Eco** speeds up gently, so give it gas yourself when you merge. **Standard** is openpilot's normal acceleration. **Sport** speeds up quicker when the road is clear. Braking stays the same. | Standard |
| **Faster takeoff** | Speeds up quicker after a stop when the car ahead pulls away. It never goes before the driving model wants to. | Off |
| **MADMAX** | Follows about 1 second behind the car ahead in slow traffic, fading out between 25 and 40 mph. See [MADMAX](#madmax). | Off |
| **Smoother gas and brakes** | Changes how gas and braking corrections are tuned, on newer Toyotas (Safety Sense 2.0 and similar). Experimental, and the difference may be small. Changes only while the car is off. | Off |
| **Jetlink** | Runs the large driving model on your iPhone. See [Jetlink](#jetlink). | Off |
| **Initial max speed** | The max speed when you engage. If you're already faster, it uses your current speed. Only on cars where openpilot sets the cruise speed. | openpilot's normal |
| **Always-on driver monitor** | Watches that you're paying attention even when openpilot isn't engaged. | Off |
| **Lane departure warnings** | Warns when you drift over a lane line above 31 mph with no turn signal. | Off |
| **Enable openpilot** | Turn it off to use your car's own driver assistance. | On |

#### MADMAX

MADMAX works with any driving personality. Once it's on in the menu, the **lane keeping button** on the wheel switches between MADMAX and normal driving, and a red banner shows which one you're in. While the MADMAX setting is on, that button no longer turns MADS steering on or off.

### Steer

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/steer-1.webp" alt="Steer menu page 1" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/steer-2.webp" alt="Steer menu page 2" width="100%"></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/steer-3.webp" alt="Steer menu page 3" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/steer-4.webp" alt="Steer menu page 4" width="100%"></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/steer-5.webp" alt="Steer menu page 5" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/steer-6.webp" alt="Steer menu page 6" width="100%"></td>
  </tr>
</table>

| Setting | What it does | Starts as |
| --- | --- | --- |
| **MADS** | Steering that works separately from cruise control. It starts when you turn cruise main on. Turn MADS off for openpilot's standard behavior. Changes only while the car is off. | **On** |
| **When you brake** | **Keep steering** stays on, **Pause** stops until you release the brake, and **Turn off** ends steering. Some cars only support Turn off. | Keep steering |
| **Pause with turn signal** | Pauses steering while a turn signal is on at low speed. | Off |
| **Pause below** | The speed for that pause: 10, 20, 30 or 40 mph. | 20 mph |
| **Resume after** | How long to wait after the signal goes off: 0 to 3 seconds. | 0 seconds |
| **Lane centering** | Gently steers closer to the middle of the painted lines. It fades in between 25 and 35 mph, and lets go when the lines aren't clear. | Off |
| **Lane position** | Aims for the middle, or 4 or 8 inches to either side. Needs Lane centering. | Middle |
| **Auto lane change** | Your turn signal starts the lane change, with no nudge. It waits while a car is in your blind spot, and only works while the car's blind spot monitor is working. | Off |
| **Wait before change** | How long the way must stay clear first: 1, 2 or 3 seconds. Steering or braking starts the wait over. | 3 seconds |
| **One lane per signal** | Stops after one lane until you signal again. Recommended with Auto lane change. | Off |
| **Lane change speed** | The lowest speed for lane changes: 20, 30 or 40 mph. | 20 mph |
| **Block at road edge** | Blocks a lane change toward a detected road edge. It can miss edges. | Off |

> [!CAUTION]
> Auto lane change can't see fast cars far behind you, or tell if the next lane is for oncoming traffic. **Always check before you signal.**

### Look

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/look-1.webp" alt="Look menu page 1" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/look-2.webp" alt="Look menu page 2" width="100%"></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/look-3.webp" alt="Look menu page 3" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/look-4.webp" alt="Look menu page 4" width="100%"></td>
  </tr>
</table>

| Setting | What it does | Starts as |
| --- | --- | --- |
| **Color theme** | **Glacier** (blue), **Volt** (lime) or **Orchid** (purple). Warnings stay orange and red in all of them. | Glacier |
| **My car** | The car in the pictures. Automatic shows the one openpilot finds. This doesn't change how it drives. | Automatic |
| **Blind spot display** | Turns the next lane red and pulses that side of the screen orange. Needs a car with blind spot monitoring. | Off |
| **Model border** | Green edge while openpilot drives, red when it plans to stop for a light or sign. It can miss them. | On |
| **Screen sleep** | Turns the screen off after 1, 5 or 10 minutes of driving. Alerts, turn signals and a tap turn it back on. | 5 minutes |
| **Car ahead** | Shows the distance and speed of the car ahead. | On |
| **Next lane cars** | Shows moving cars ahead of you in the next lanes. The radar only sees ahead, not your blind spots. | On |
| **Compass** | Shows which way you're heading. | On |
| **Metric units** | Shows speeds in km/h. | Off |
| **Time zone** | Sets the clock on the driving screen and the days in your stats. | Not set |

### Alerts

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/alerts-1.webp" alt="Alerts menu page 1" width="100%"></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/alerts-2.webp" alt="Alerts menu page 2" width="100%"></td>
  </tr>
</table>

| Setting | What it does | Starts as |
| --- | --- | --- |
| **Sounds** | **Stock** or **Gong** chimes for everyday sounds. Warnings and driver monitoring always sound like comma's. | Stock |
| **Green light chime** | Chimes when the way ahead looks clear after a stop, with no car ahead and cruise off. It can be wrong, so check the light yourself. | Off |
| **Lead car departure** | Chimes when the car ahead pulls away after a stop, with cruise off. | Off |
| **Quiet mode** | Silences routine sounds. Warnings and driver monitoring still play. | Off |

### Network, Software, Device and More

<details>
<summary>Show these settings</summary>

| Menu | Setting | What it does |
| --- | --- | --- |
| Network | **Wi-Fi**, **eSIM** | Connect to a network or manage cellular profiles. |
| Network | **Wi-Fi data** | Whether this Wi-Fi counts as metered. Metered prevents large uploads. |
| Network | **Tethering**, **Tethering password** | Share the comma's connection as a hotspot. |
| Network | **Roaming**, **APN settings**, **Metered cellular** | Cellular options. |
| Software | **Check for update**, **Install now** | Download and install updates. |
| Software | **Version**, **Branch**, **Target branch** | What's installed, and which branch to download next. |
| Software | **Uninstall** | Removes the software from the comma. This leads to a factory reset. |
| Device | **Pair to connect** | Pair with comma connect. |
| Device | **Always offroad** | Keeps openpilot off, even with the car running. |
| Device | **Record & upload cabin camera**, **mic audio** | Both are off until you choose them. |
| Device | **Driver camera preview** | Check that the camera sees you clearly. The car must be off. |
| Device | **Reset calibration**, **Restart**, **Power off** | Device controls. |
| More | **Training guide**, **Firehose**, **Terms & conditions**, **Regulatory info** | comma's own pages. |
| More | **Device ID**, **Serial** | Your comma's details. |
| More > Developer | **ADB**, **SSH**, **SSH keys** | Remote access. ADB can't be used with Jetlink, because they share the USB port. |
| More > Developer | **Joystick debug**, **Longitudinal** and **Lateral maneuver** modes | For testing only. |
| More > Developer | **Alpha longitudinal** | openpilot gas and brakes instead of the car's own cruise, on some cars. **It may disable Automatic Emergency Braking.** |
| More > Developer | **UI debug mode** | Shows touches and the frame rate. |

</details>

## Jetlink

The comma four runs openpilot's small driving model. [Jetlink](https://github.com/zoompilot/jetlink), by Zeph Leggett, runs the **large** one on an iPhone plugged into the comma. The comma still does everything else, and its own model takes over if the phone drops out.

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/jetlink-off.webp" alt="Jetlink page, off" width="100%"><br><sub><b>1.</b> Open Drive &gt; Jetlink.</sub></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/jetlink-caution.webp" alt="Jetlink caution page" width="100%"><br><sub><b>2.</b> Read the caution, then slide to enable.</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/jetlink-preparing.webp" alt="Jetlink preparing the model" width="100%"><br><sub><b>3.</b> Wait while the phone prepares the model.</sub></td>
    <td width="50%" valign="top"><img src="docs/assets/vibepilot/jetlink-ready.webp" alt="Jetlink ready" width="100%"><br><sub><b>4.</b> The phone is ready.</sub></td>
  </tr>
</table>

**What you need**

- An iPhone 15 Pro or newer Pro with iOS 26.1 or later, and about 7 GB free
- A **USB 3** USB-C cable. The one in the iPhone box is too slow. Jetlink recommends a powered USB 3 hub, which also keeps the phone charged.
- The [Jetlink app](https://testflight.apple.com/join/DAsYk5sP) from TestFlight

**Set it up while parked**

1. With the car off, turn on **Drive > Jetlink > Drive with your iPhone**.
2. Plug in the phone, open Jetlink and allow Local Network access.
3. Wait for **Ready**. The first time takes a few minutes. You pick the model in the app.
4. Run the app's **10 Minutes** benchmark in your car mount to see whether the phone keeps up when it's warm.

**While you drive**

- Keep Jetlink on the screen. Leaving the app or locking the phone disconnects it. Never use the phone while driving.
- The large model only takes over while nothing is engaged. If you're already engaged when it's ready, turn cruise main off, wait for the chime, then turn it back on.
- If the phone disconnects or falls behind, the comma says **TAKE CONTROL** and its own model drives on.

> [!IMPORTANT]
> **Heat is the main limit.** On longer drives an iPhone can get hot, slow down and drop out. Use the app's Driving Mode, take the case off, and keep the phone near an AC vent and out of the sun.

Jetlink also supports computers, but Vibepilot only offers the iPhone option for now.

## Install

**You need** a comma four, a [supported car](docs/CARS.md) and a [car harness](https://comma.ai/shop/car-harness). Vibepilot's screens are made for the comma four, and only the 2022 Prius has been tried.

On a comma that's being set up fresh, choose custom software and enter:

```
installer.comma.ai/cfranyota/mypilot-1.0
```

The first start is slow, because the comma builds the software itself. The branch still has the project's old name, MyPilot.

**Already using other software?** Follow the [step-by-step guide](INSTALL_COMMA_4.md) instead. It keeps your current software so you can go back, and has checks to do while parked.

New versions download by themselves when the car is off and the comma is online, then install at the next restart.

## Try it on a Mac

The [simulator](tools/mypilot_sim/README.md) runs the real comma four screen in a window, with a pretend Prius on a pretend drive. It needs some local parts that aren't in this repository, so it won't start from a fresh download yet.

## Credits

- [sunnypilot](https://github.com/sunnypilot/sunnypilot), by Haibin Wen and contributors
- [openpilot](https://github.com/commaai/openpilot), by comma.ai and contributors
- [Jetlink](https://github.com/zoompilot/jetlink), by Zeph Leggett
- [StarPilot](https://github.com/StarPilotHQ/StarPilot) and [FrogPilot](https://github.com/FrogAi/FrogPilot), for inspiration

## Licenses

openpilot is under the [MIT license](LICENSE). The sunnypilot parts are under [sunnypilot's license](LICENSE.sunnypilot.md), which requires written permission for commercial, for-profit or closed source use. Jetlink is under its own [MIT license](jetlink_repo/LICENSE).

<details>
<summary>MIT Licensed</summary>

openpilot is released under the MIT license. Some parts of the software are released under other licenses as specified.

Any user of this software shall indemnify and hold harmless Comma.ai, Inc. and its directors, officers, employees, agents, stockholders, affiliates, subcontractors and customers from and against all allegations, claims, actions, suits, demands, damages, liabilities, obligations, losses, settlements, judgments, costs and expenses (including without limitation attorneys’ fees and costs) which arise out of, relate to or result from any use of this software by user.

**THIS IS ALPHA QUALITY SOFTWARE FOR RESEARCH PURPOSES ONLY. THIS IS NOT A PRODUCT.
YOU ARE RESPONSIBLE FOR COMPLYING WITH LOCAL LAWS AND REGULATIONS.
NO WARRANTY EXPRESSED OR IMPLIED.**
</details>

<details>
<summary>User data and comma account</summary>

By default, openpilot uploads driving data to comma's servers. The text below is comma's own notice, where "we" means comma.

> By default, openpilot uploads driving data to our servers. You can also access your data through [comma connect](https://connect.comma.ai/). We use your data to train better models and improve openpilot for everyone.
>
> openpilot is open source software, and users can disable data collection if they wish.
>
> openpilot logs the road-facing cameras, CAN, GPS, IMU, magnetometer, thermal sensors, crashes, and operating system logs.
> The driver-facing camera and microphone are only logged if you explicitly opt-in in settings.
>
> By using openpilot, you agree to [our Privacy Policy](https://comma.ai/privacy). You understand that use of this software or its related services will generate certain types of user data, which may be logged and stored at the sole discretion of comma. By accepting this agreement, you grant an irrevocable, perpetual, worldwide right to comma for the use of this data.
</details>
