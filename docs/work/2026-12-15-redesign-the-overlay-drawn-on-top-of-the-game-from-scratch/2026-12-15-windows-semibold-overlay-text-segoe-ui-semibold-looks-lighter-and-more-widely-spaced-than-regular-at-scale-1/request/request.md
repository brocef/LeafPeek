## What was seen

The Windows agent, drawing the canvases' sample sheet on 2026-12-15: at scale 1 (13 px), "system 600" (GDI's "Segoe UI Semibold") looks lighter and more widely spaced than "system 400" and "system 500" in the weights row. At scale 1.5 it looks as heavy as it should. Probably how GDI hints that face at small sizes. Cosmetic.

## What is asked

On Windows, check how the label, chip and title steps (600 and 650) draw at scale 1. If semibold reads lighter than regular there, choose a fix (for example Segoe UI at 700 below a size, or other font quality settings) and say why. Windows only; a Windows session checks it with the sample sheet, kept out of the repository.
