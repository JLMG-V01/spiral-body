# Isa Screen

An interactive 3D atlas of the human body with a quiz. It runs in the browser on laptops, tablets and phones, needs no server and stores progress only on the device.

## Put it online with GitHub Pages

1. Create a new repository and upload **everything in this folder** (keep the folder structure). In the browser, drag the files in several rounds: first the files on the top level together with `fonts`, then `data/lite`, then `data/full` in two or three portions. GitHub accepts at most 25 MB per file and 100 files per upload in the browser; the largest file here is below 20 MB.
2. Open **Settings > Pages**, choose **Deploy from a branch**, branch **main**, folder **/ (root)**, and save.
3. After a few minutes the atlas is at `https://<your name>.github.io/<repository>/`.

The empty file `.nojekyll` lets GitHub publish the files as they are. If your computer hides it, the atlas works without it.

## What is inside

| Path | Content |
|---|---|
| `index.html`, `style.css`, `app.js`, `sw.js`, `manifest.json` | the finished app |
| `data/full/` | 3D data in full detail, one file per body system, loaded only when a system is switched on |
| `data/lite/` | reduced 3D data, used only if "Lighter" is chosen in the settings |
| `data/atlas.json` | names, regions, attachments, landmarks |
| `source/` | readable source of the app and the scripts that made the data |

## Change something

```
cd source/app
npm install
node build.mjs
```

This writes `index.html`, `style.css`, `app.js` and `sw.js` two levels up. Interface texts are in `i18n.js`, colours in `style.css`. Names of structures are in `data/atlas.json`; the scripts that produced them are in `source/data`. Those scripts are kept as a record: they contain the folder paths of the computer they ran on and need the original Z-Anatomy, BodyParts3D and HuBMAP files.

## Limits

* A learning tool. Not for diagnosis or treatment decisions.
* One adult male base body. The female view replaces the pelvis bones and pelvic organs and adds the mammary glands; muscles, vessels and nerves remain those of the base body.
* Structures marked "Simplified model" in the details were built for this atlas; their position and shape are approximate.
* The names were matched to Terminologia Anatomica 2 by script and corrected by hand. They have not been reviewed by an anatomist.

Licences: see `LICENSES.md`.
