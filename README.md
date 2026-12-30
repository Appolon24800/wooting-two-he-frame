# Wooting Two HE high-bezel frame

A 3D-printed frame that clips onto a Wooting Two HE with the ISO layout. It raises the bezel and puts a wall around each key group. Nothing on the keyboard is modified.

![Render of the frame on the keyboard](images/render.png)

## Made by Opus 5.6

This was a sort of benchmark for Claude Opus 5.6. It was not a one-shot: it took several rounds of feedback, test prints and caliper measurements, and the first full frame rubbed on the keys. The reprint fits.

## Print

| File | Time | Filament |
| --- | --- | --- |
| [left.stl](stl/left.stl) | 1 h 04 | 42 g |
| [middle-and-joint-keys.stl](stl/middle-and-joint-keys.stl) | 59 min | 34 g |
| [right.stl](stl/right.stl) | 1 h 28 | 60 g |

Bambu Lab A1 mini, matte PLA, 0.4 mm nozzle, 0.20 mm layers, 4 walls, 20% infill, no supports.

The left and right files are 0.3% longer along X, because my printer prints that much short. Set `GROW_X = {}` in `frame.py` and rebuild if yours is accurate.

## Assemble

1. Cut the thin posts under the four spring arms.
2. Lay the parts top down.
3. Put four 15 mm pieces of 1.75 mm filament in the small holes as alignment pins.
4. Press the four joint keys into the pockets.
5. Hook one side onto the keyboard, then press the other side down.

## Edit

The model is a CadQuery script. Sizes are at the top of `frame.py`.

```sh
pip install cadquery==2.8.0
python frame.py
```

[stl/frame-one-piece.step](stl/frame-one-piece.step) has the whole frame for other CAD programs.

## License

The measurements come from [Wooting's design files](https://github.com/WootingKb/wooting-design). This project is under the same licence, [CERN-OHL-S v2](LICENSE).
