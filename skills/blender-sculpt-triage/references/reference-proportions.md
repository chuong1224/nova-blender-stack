# Measuring face proportions on a reference image

Read when: the user gives a reference image and wants the head blockout "at this level".

## How to measure

1. Save the reference image in the working folder (not in a git repository if it is someone else's commercial image).
2. Crop the face area, draw a pixel ruler with a mark every 50 px using Pillow, then look at the image.
3. Use the **distance between the two pupils** as the unit. If the face is slightly turned, take twice the distance from the nearer pupil to the nose midline.
4. Measure vertical landmarks relative to the pupils: eyebrows, base of the nose, upper lip edge, mouth line, lower lip edge, chin.
5. Measure horizontally: nose wing width, mouth width, eye width (inner corner → outer corner), inner corner → midline, face width at the cheekbones.
6. Convert to metres with an assumed pupil distance. Adults are usually 0.060–0.065 m; the original project used 0.063 m.

## Recording table template

| Landmark | Pixels | In pupil units | Metres (× 0.063) |
|---|---|---|---|
| Nose wing width | | | |
| Mouth width | | | |
| Pupil → base of nose | | | |
| Pupil → mouth line | | | |
| Upper lip → lower lip | | | |
| Eye width | | | |
| Pupil → chin | | | |

## Limits

- A front view alone **cannot measure depth**: how far the nose, lips and chin stick out in profile. Ask for a profile image, or state clearly that it is a guess.
- Eyelashes, hair and make-up make the eyes and lips look larger than the real forms. Note this when comparing.
