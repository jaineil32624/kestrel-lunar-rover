# Kestrel R2 lunar cargo rover

An editable student-project concept for short-haul lunar logistics in the NASA Moon Base Challenge Surface Mobility category.

[Explore the interactive Kestrel R2 website](https://jaineil32624.github.io/kestrel-lunar-rover/)

![Assembled rover](outputs/Kestrel-R2/Kestrel-R2-assembled.png)

- [Open the Blender 5.3 model](outputs/Kestrel-R2/Kestrel-R2.blend)
- [Download the solid CAD exchange assembly in millimetres](outputs/Kestrel-R2/Kestrel-R2.step)
- [Read the implementation brief, dimensioned drawings and beta results](outputs/Kestrel-R2/Kestrel-design-and-beta.pdf)
- [Inspect the cargo interface](outputs/Kestrel-R2/Kestrel-R2-interface.png) or [view the concept sketches](outputs/Kestrel-R2/Kestrel-sketches.png)
- [Read the independent design review of revision 1](review/Claude-design-review.md)

Open the timeline at frame 1 for the locked configuration, 22 for bolt retraction, 76 for the exploded cassette, 163 for reseating and 180 for relocking. Use the Port rocker pivot to pose the opposing rocker pair. The two bogies have separate pivots.

## Engineering status

The STEP round trip recovered 698 solids. Blender swept 25 combinations of rocker and bogie angles for a defined subset of possible collisions. The release sequence was sampled across 180 frames. The packet lists the exact scope. Payload capacity, traction, thermal survival, tolerances and energy budgets need physical or engineering validation. The STEP file uses ideal solids with simplified edge treatments and omits markings and wiring.

## Rebuilding

From the repository root, run Blender 5.3 in background mode with --python work/build_rover_v2.py. Run Blender on the resulting R2 file with --python work/beta.py to apply the rocker coupling, check the pose sequence and render the orthographic plates. Using Python 3.12 with cadquery-ocp-novtk 8.0.1.1.0 and reportlab installed, run work/solid.py for the STEP export and work/packet.py for the A3 packet. Generated intermediates are stored beside the scripts. Revision 1 and its renders are retained in outputs for comparison.

## Credits and project basis

Codex built the Blender geometry, CAD exchange, tests and drawings. Claude reviewed the first revision and its renders. ChatGPT image generation created the concept sketch sheet. The files are independent concept work for a student project.

[NASA Moon Base Challenge Surface Mobility brief](https://moonbasechallenge.org/surface-mobility/) · [Competition rules and AI disclosure](https://moonbasechallenge.org/rules/)
