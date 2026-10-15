# Ujwal Jain – Marriage Biodata Website

A single-page biodata website (HTML, CSS, JS) hosted on GitHub Pages.

## Adding, removing or reordering photos
1. Put photos in the `photos/` folder (JPG or PNG; iPhone users: export HEIC as JPG).
2. Name them to set the order:
   - `main.jpg` / `main.png` – the big photo at the top of the page
   - `01.jpg`, `02.jpg`, … – album order (`05a.jpg` goes between 05 and 06)
   - any other name – added at the end of the album
3. Double-click **`update-photos.bat`**. It removes hidden location data from the
   photos (quality is not changed), backs up the originals to `photos_original/`
   (never uploaded) and updates `js/photos.js`.
4. Commit and push to GitHub. The site updates in about a minute.

## Updating the PDF
Edit `tools/biodata-pdf.html`, then double-click **`make-pdf.bat`**
(uses Microsoft Edge) to rebuild `assets/Ujwal_Jain_Biodata.pdf`.

## Files
| Path | What it is |
|---|---|
| `index.html` | The website |
| `css/style.css` | Website styles |
| `css/pdf.css` | PDF styles |
| `js/main.js` | Menu, animations, age, album and photo viewer |
| `js/photos.js` | Photo list – auto-generated, don't edit |
| `js/pdf.js` | Keeps the age in the PDF current |
| `fonts/` | Glacial Indifference (SIL Open Font License – see `fonts/OFL.txt`) |
| `assets/` | Logo, icons, link-preview image and the PDF |
| `photos/` | Website photos |
| `tools/` | Photo script and PDF source page |
