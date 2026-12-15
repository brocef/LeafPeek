# LeafPeek's icon and banner

| File | What it is | Where it is used |
|---|---|---|
| `leafpeek-icon.png` | The icon, 1024 × 1024 | App icons, the web app's large icon |
| `leafpeek-icon-256.png` | The icon, 256 × 256 | Smaller places, such as a README |
| `leafpeek-icon.svg` | A rough copy of the icon as a drawing that scales | Not used yet; the item that first shows the icon large tidies it |
| `leafpeek-banner.png` | The banner, 1280 × 640: "An Open Source Ecosystem. Play smarter." | The top of the README, and GitHub's social preview |

The icon is a leaf-corner shape (two large rounded corners, two small ones) with an eye under a leaf, in the redesign's
colours. The SVG is a simpler copy of the picture: flatter and darker, with the mushrooms and grass lost below about 64
pixels. The plain version, with only the leaf outline and the eye, is `leafpeek/look/mark.svg`: written from the look
(`docs/look.md`) so its colours follow it, and packaged for the overlay's dock and the web pages' favicon.

All of them were made with ChatGPT's image generation for this project. They show no game's art, logos or characters.

GitHub's social preview is set by hand in the repository's settings (Settings, General, Social preview): upload
`leafpeek-banner.png` there.
