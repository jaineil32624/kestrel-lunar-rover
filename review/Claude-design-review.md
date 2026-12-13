# Kestrel / 01 review: ranked revisions

All numbers below come from the script's coordinates (metres, X forward, Z up) and were computed by hand. Load figures assume static, rigid, flat ground with body weight applied at the rocker pivots. None of this verifies lunar performance.

## 1. The cassette interface doesn't mate or retain

**Visible in image 2:** The retainers sit beside the rails but nothing on the cassette engages them. The label "LIFT TO RELEASE" contradicts having retainers at all.

**Geometric faults (hidden in image 1):**
- **Floating cassette:** The base bottom is at z 0.997 and the rail wear-face top is at 0.9855, so the cassette hovers 11.5 mm above the rails.
- **Pins pass through solid material:** The pin tops are at z 1.024, so they penetrate 27 mm into the solid base. There are no receptacles.
- **Retainers don't capture anything:** The retainer inner face is at y ±0.370 and the base half-width is 0.354–0.367, so the retainer clears the base. Its top (1.0075) is only 10 mm above the base bottom, so there is no overhang.
- **Misaligned features:** The corner guards and latch handles are at x −0.608 / 0.085, but the pins are at −0.63 / 0.101. The 16–22 mm offset reads as misalignment in the exploded view.

**Changes:**
- **Wear pads:** Parent pads to `cassette` under each rail: box at (−0.262, ±0.329, 0.9915), size (1.0, 0.06, 0.012).
- **Pin bushings:** Add graphite bushing rings on the base at (−0.63 / 0.101, ±0.329). Use radius 0.034 and span z 0.995–1.045, with a dark bore so each pin reads as inserted.
- **Retainers become side latches:** Move them to y ±0.400 and z 1.02. Add a horizontal bolt (axis Y) at z 1.03 that enters a socket in the base side. z 1.03 is within the base (0.997–1.073) and below the enclosure start (1.052).
- **Alignment:** Move the guards and handles to x −0.63 / 0.101.
- **Stencil:** Change it to "UNLATCH, THEN LIFT".

**Check:** At frame 1:
- pad bottom equals the wear-face top (0.9855);
- each pin top is inside its bushing bore;
- each latch bolt overlaps its base socket in Y;
- latch inner face clearance to the base is at least 8 mm.

**Unverified:** Passive pin-and-gravity retention under 1/6 g with traverse vibration is untested.

## 2. The rocker forward spine collides with the shell flare almost immediately

**Geometric fault:**
- The spine's inner face is at y 0.518 and its top edge at z ≈ 0.655.
- The ceramic shell widens from half-width 0.515 at z 0.66 to 0.54 at z 0.81, so it reaches y 0.518 at about z 0.678.
- The knee is 0.391 m forward of the pivot. The unbevelled parts therefore touch at about **3.5° of front-wheel-up rotation**. Bevels buy only a few degrees, which is far below typical rocker travel.

**Change (recommended):** Set the spine and fork link width from 0.108/0.110 to 0.070, and set `inside` to 0.590. This puts the links at y 0.555–0.625, which:
- clears the shell's maximum half-width (0.54) plus its bevel (0.012);
- stays 11 mm inside the tyre's inner face (0.636).

Move the trunnion inboard so it bears on the tub (y 0.50). Today it already floats 8.5 mm off the tub.

**Related limit:** The amber rocker-pivot cover (y 0.626–0.658) overlaps the middle tyre in Y. It limits bogie rotation to about **22° middle-wheel-up**. Moving the cover inboard of y 0.636 removes that limit.

**Check:** Keyframe the rocker empty to ±20° and the bogie empty to ±25°. Run a BVH overlap test of the links, wheels and covers against `Chamfered thermal shell` and `Sealed avionics tub`. It should find zero intersections.

## 3. There's no differential, and wheel loads are uneven

**Visible absence:** Both rocker empties are free children of `root`, so the body pitch is undefined. Any rocker-bogie needs a body-averaging differential.

**Change:**
- Add an internal cross-shaft from (0.245, −0.50, 0.594) to (0.245, 0.50, 0.594) with a gearbox box (0.16, 0.20, 0.16) at (0.245, 0, 0.594). It fits inside the tub (z 0.48–0.78).
- An over-deck bar would clash with the cassette (its x-max is 0.248).
- For posing, add a driver so the right rocker's Y rotation equals the negative of the left rocker's.
- Show the shaft and gearbox through the inspection camera with the shell hidden, or as a cutaway inset.

**Unverified load concern:** With the pivot at x 0.245 and the bogie pivot at −0.49, the static split per side is:

| Wheel | Share |
|---|---|
| Front | 51.6 % |
| Middle | 27.9 % |
| Rear | 20.5 % |

Centring the bogie pivot (x −0.549) and moving the rocker pivot aft would even this out. A pivot aft of about x 0.15 also needs the pivot cover moved inboard to clear the middle tyre: the centre distance drops below 0.401 m.

**Check:** Recompute the shares from the lever arms after any pivot move, then repeat check 2.

## 4. Steering is undefined

**Visible:** All six wheels are on fixed spindles, so this is implicitly skid-steer. The notes say steering "requires engineering" but the model doesn't commit to an approach.

**Unverified:** The wheelbase (1.866 m) to track (1.502 m) ratio is 1.24, which implies heavy lateral scrub and high power draw when turning skid-steer in regolith.

**Change:** Add corner steering on the front and rear wheels.
- Use a vertical axis through each wheel centre (±0.935 / −0.931, ±0.751).
- Put the actuator housing above the tyre at z ≥ 0.64. It sits outside the shell (half-width 0.54).
- Rework the fork into a knuckle, because it currently enters the wheel at y 0.572.

**Check:** At z 0.48, where the tub half-width is 0.45, the tyre's inner reach is 0.751 − (0.259 sin θ + 0.115 cos θ). This leaves 17 mm of clearance at ±45°. At ±30° the steered tyre corner is at y ≈ 0.573, which clears the impact shoes (y ≤ 0.50). Confirm this with a steer sweep in Blender.

If you keep skid-steer, say so explicitly in the design notes.

## 5. Visual clarity

**Visible intersections:**
- The mast foot (x 0.735–0.985) overlaps the front solar panel (to x 0.809) by **74 mm**. This shows in both renders. Fix it by setting the panel to x 0.56, width 0.30, which leaves 25 mm of clearance.
- Both antenna bases (radius 0.038 at y ±0.442) cut into the rear panel and its rails. Fix it by setting the rear panel's Y extent to 0.80, which puts the rails at ±0.39 and leaves 5 mm of clearance.

**Camera:** The cargo camera's elevation is about 24°, so image 2 can never show the cassette underside, which is where the mating features are. Add a third, low interface camera with the cassette lifted, or a callout inset.

**Colour:** Amber is used for the hubs, pivot covers, bumpers, retainers and cassette. Reserve it for the cassette and its interface parts. Making the pins and latches a distinct accent (bright metal or cyan) helps the exploded view read as a mating interface.

**Check:** Re-render both views and confirm:
- no visible geometry intersections;
- the pins, bushings and latches are distinguishable at 100 % resolution.

I can apply any of these edits to the script if you want.
