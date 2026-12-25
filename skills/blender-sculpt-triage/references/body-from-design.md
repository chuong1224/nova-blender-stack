# Building a whole body against a design

Use this when the user wants a full body, or says the body does not look like the design. Ask who owns the design first, as for a head. The evidence is one adult character in one project, reviewed by AI agents, not by people. Build and review an unclothed body only for an adult character.

## Split the design into what it proves and what it hides

Bare skin and tight cloth prove the shape. A jacket, loose cloth or hair only gives an outer limit. List both before building, and say for every correction whether it rests on the design or on normal anatomy.

## An outline is not anatomy

In the project three revisions matched the outline of the waist, hips, seat and legs within about 3 to 12 mm. Under the jacket the shoulders were 42 to 62 mm thick where about 105 to 120 mm was wanted, a step ran across the upper back, and both breasts were one block. The matching outline hid all of it.

Cut the mesh and look at the sections: neck base, collar bones, just below them, armpit, bust, under the bust, waist, hips. `mesh_sections.draw` writes them as line drawings, `mesh_sections.compare` measures them against target points.

```python
import mesh_sections as ms
trunk = abs(points[:, 0]) < 200                       # leave the arms out
targets = {-200: {'front': {0: 40, 60: 30, 90: 45}, 'back': {0: 150, 60: 160, 90: 155}}}   # height: x: depth
rows, report = ms.compare(points, tri, targets, trunk)
ms.draw(new_file, points, tri, [-160, -200, -250, -300], [0, 60, 90], targets, trunk)
```

The numbers are invented, to show the form. They are in millimetres. Get your own from the design or from a reviewer, and say that values for hidden parts are estimates.

## Order of work

1. **Skeleton:** rib cage, shoulder girdle and neck as one continuous mass, built from sections that each have their own width, front, back and roundness.
2. **Muscles** that change the outline or the light: shoulder blade plate, trapezius, broad back muscle, chest muscle running into the arm, deltoid.
3. **Soft masses** last, each as its own form on the finished rib cage.
4. **Small forms** (collar bone, tendons, spine groove) as a soft offset along the normal that fades to zero at both ends. Carving them with solids left pits at every end: a blind reviewer lowered the surface score from 5.5 to 3.5.

A form added after the two halves are joined must be given for both sides. In the project the neck muscles stood on one side only until the mesh was measured.

If an implicit field makes the body, measure the field before meshing it. One reading took half a second, so a least-squares fit of 28 parameters to the target points was possible. The mean error of the field fell from 7.8 to 1.5 mm, before smoothing. Keep a penalty that holds the parameters near your starting anatomy, then draw the sections again: a fit can meet every point and leave a step between them.

## A stance is modelled, not bent

- **On heels:** build the lower leg and foot from sections read off the design. Bending a flat foot broke the ankle and pushed the heel out behind the leg, and the user called it a serious fault.
- **Arms at the side:** turn the arm by a growing angle around the shoulder, then the elbow, then the wrist. Mark the arm with a line that follows it. A single upright plane also caught the hips and tore the skirt. Count the hip points that moved; the answer must be zero.

## Review

- Use a fresh reviewer who gets the design, the sections, the mesh and the scale, and not what earlier reviewers said.
- **Clothes hide faults.** A reviewer who saw the body only in underwear cleared it for garments. Another one, shown the bare form, scored the shoulders 2 and the back 2.5 out of 10.
- Keep the review body plain: one grey material, neutral stance, no intimate detail.
- A safety check may refuse pictures of an unclothed body to an agent. Do not look for a way around it. Work from section drawings, measurements and dressed pictures, let the user look at the plain form, and say which of these a verdict rests on.
- Agree on a number that stops the work, for example "shoulders below 6 out of 10 after two rounds", and name the next route in the same sentence.

## What was reached

On a scale where 7 is a sold indie base mesh, one AI reviewer gave overall anatomy 4 and shoulders 2, looking at the bare form. After a rebuild the same reviewer gave 6 and 5.5, but from section drawings, measurements and pictures in underwear, so the two scores do not rest on the same evidence. The next revision was not scored, and the user has not approved the body. Hands, ankles and face stayed weaker than the trunk. There is no retopology, rig or expression test.
