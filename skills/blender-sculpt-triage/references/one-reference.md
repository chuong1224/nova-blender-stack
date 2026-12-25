# Matching one chosen reference

Use this when the user has a character design and says the head does not look like it yet. It covers static heads with a front view and a side view of the same design.

## Choose one design

Ask who owns the design. Follow it closely only if the user made it or has the right to use it. A portrait or character by someone else stays a quality bar; never copy the face.

Ask the user to pick **one** character. An average of several designs has no identity: in the project the user rejected it and asked for one character to follow. If it was made from a photo of a real person, tell the user to settle the rights before selling anything. You cannot judge that for them.

## Put both on one grid

1. Scale both views so that one distance you trust matches, for example the pupil distance in the front view and the pupil to chin height in the side view.
2. Align the pupils. Draw the same millimetre grid over the design and over the render.
3. Read the coordinates of the contour **by eye** at fixed heights: forehead, bridge at eye level, nose tip, both lips, visible mouth corner, fold under the lip, chin. State the reading error, usually about 1 mm.
4. Write a table with the design, the previous revision and the new one. Correct the largest difference first, but leave the chin for last.

Do not trust a face landmark detector for the verdict. It pulls a stylized face toward an average face. In the project its ratios reported a near match while the grid showed clear differences, and the agent told the user something wrong.

A better score is not a better look. In the project hair rebuilt to overlap the design more closely scored higher in every view, and the user rejected it because it looked like a box from the front. The earlier hair came back. When a number improves and the whole shape changes, show both versions.

A drawing often sets the eye deeper than a real head. Keep the eyes fixed and take only part of the difference for the forehead and the bridge. Say how much you took.

## Read the mouth in profile

"The mouth sticks out" has more than one cause. Check in this order:

1. **Corners.** Compare how far the visible corner sits behind the upper lip. Corners too far forward make a short, pursed mouth even when the lips are in the right place.
2. **Midface.** A nose and forehead that sit too far back make normal lips look prominent.
3. **Lip section.** Each lip is a rounded form on a curved arch. A flat front or a ledge under the upper lip reads as a beak.
4. **Chin.** Change it last, and only if the grid shows it is off.

Moving points one by one does not remove a groove beside the mouth. Place both lips and the corners first. Then rebuild the whole skin patch between lips and cheek as one smooth surface, with the lips and the cheek held still. `skin_sheet.sheet` does this. Read [mouth-and-cheek.md](mouth-and-cheek.md) for the order of work, and for a lower lip that sticks out or a mouth that looks pointed in a three-quarter view.

After every profile change, check the front and three-quarter views. Corners moved down for the profile can remove the smile.

## Blind review

Work in blocks of at most 3 rounds, then show the user and ask whether to go on. Your own eye adapts after a few rounds. Give a new reviewer, for example a subagent that has not seen the work, only the images: the design, version A and version B, without saying which is new. Tell the user that these reviewers are AI, not people. Ask for scores, for the ranked remaining differences with place, direction and size, and for what became worse. Use a new reviewer each round and swap A and B at times. Scores vary by about one point between reviewers, so compare A with B inside one review, not across reviews. If you change anything after the last review, tell the user that the final version was not scored.
