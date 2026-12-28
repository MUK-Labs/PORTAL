# [Bösendorfer Performance Lab · MUK@OWA](https://muk-labs.github.io/PORTAL/)

A responsive, dependency-free portal around the Bösendorfer Performance Lab. Dark editorial typography, a full-bleed interactive RGB ribbon field and the supplied event artwork. No framework, external fonts, analytics or runtime API keys.

## Present the collection

Select **Fullscreen** in the header or use the fullscreen icon beside the collection tabs to present the whole site. The current illustration keeps its settings. Use the same control or press Escape to exit. The controls appear when the browser supports fullscreen for the page.

## Play the light field

The graphic occupies the full width of the opening section rather than a small panel. Move the pointer to bend and rotate the ribbons; click/tap or use **Send a pulse** to disturb them; **Remix** changes their configuration. The button controls also work by keyboard. Touch scrolling remains available.

**Enable microphone** is optional and off by default. After permission, Web Audio analyses transient audio buffers locally: level drives expansion/speed, low-frequency energy broadens the field and higher-frequency energy adds detail. The mapping is an artistic response, not a calibrated measurement or pitch detector. Nothing is recorded, uploaded, stored or routed to the speakers. The input level meter and live status show when it is active.

**Disable microphone**, **Pause motion**, scrolling the field fully offscreen, hiding the tab or leaving the page stops the audio tracks and closes the context. Microphone access never restarts automatically. A late permission grant after cancellation/timeout is immediately released. Pointer mode remains available after a denied permission or missing device. No permission is requested merely by opening the portal.

Reduced motion is respected by default. Motion preference (`prl:motion`) is saved locally when possible. A paused field disables microphone activation until motion is enabled; rendering stops in background tabs and offscreen. Canvas resolution/frame rate are capped. See [the privacy notice](privacy.html).

## Project ownership — registered collection

**Each project owns its portal content in its own repository.** The list below follows the display order in `data/projects.json`. Each presentation layer uses:

```text
portal/
├── metadata.json
├── preview.svg
└── index.html
```

A project may also include a `portal/README.md` for maintenance notes. The central `data/projects.json` contains filter and setup notes alongside an id and a published `manifest` URL for each project. A platform with a separately maintained illustration may provide its own editorial description. The browser fetches metadata on page load; all relative assets and links resolve beside the project's manifest. After a project's Pages deployment/cache updates, reload the portal to see its new content without editing this repository.

- [PianoRules](https://github.com/MUK-Labs/PianoRules/tree/main/portal) pairs a performer’s phrase with the Disklavier’s reply. Play the on-screen piano and vary the rule that determines when and how the instrument answers.
- [Tesserakt 2.0 presentation layer](https://github.com/AdrianArtacho/TesserAkt/tree/main/portal): explore operators, bridges, morphisms and agents through a silent tesseract projection. Its full presentation lives in `site/`.
- [Expressive Performance Lab](https://github.com/MUK-Labs/Klavier/tree/main/portal) lets visitors vary a simulated MIDI take. The dropdown selects timing, MIDI velocity or key duration. Each parameter retains its own gain. The full application supports recording, comparison and listening tests.
- [Stargaze](https://github.com/MUK-Labs/Stargaze/tree/main/portal) explores how simulated gaze and stellar properties can shape a Disklavier phrase. The silent study shows the selected star, its neighbour, the probability of the gesture, a piano roll and a keyboard.
- [Tutor](https://github.com/MUK-Labs/Tutor/tree/main/portal) follows a C-major phrase on the score, keyboard, feedback cube and three sliders. The history chart compares six simulated practice sessions. Tutor is based on an idea by Jura Margulis.
- [sound2midi](https://github.com/MUK-Labs/sound2midi/tree/main/portal) shows how sensitivity affects the notes detected in a simulated phrase.
- [LightKeys](https://github.com/MUK-Labs/LightKeys/tree/main/portal) opens in Wander mode. The velocity of each MIDI attack shapes the speed and width of a beam moving across eight lamps. Beat chase brings in a second lamp on accents, and Full stage isolates the chord colours.
- [VirtualFace](https://github.com/MUK-Labs/VirtualFace/tree/main/portal) explores two imagined VR keyboards. A virtual hand explores a continuum of tunings across three piano keyboards. **Play in 2D** opens the three reference tunings in the browser instrument. **Intervals** traces a melody from signed scale steps. **Design** restores the movable screen layouts. VirtualFace appears under Performance, Composition and Movement.
- [SALTA](https://salta.mdw.ac.at/) is the mdw platform for multimodal capture, analysis and documentation. Its illustration traces four named segments in a solo piano phrase. The [recorder repository](https://github.com/MUK-Labs/saltaR/tree/main/portal) supplies the illustration and card assets. The registry’s `platform` object provides the application URL, project description and mdw profile.

Select a thumbnail, choose **Interactive** or follow a direct tool link to open an illustration in place. Opening another tool restores the previous thumbnail. Select **Interactive** again or click outside the illustration to close it. The fullscreen control keeps the illustration open. **Open resource** leads to the project’s own site. **Setup, credits & research** includes **Copy tool link** alongside the repository and documentation links where available.

On the PianoRules card, **Watch demo** opens a video over the page. The portal loads the YouTube player only on request and removes it when the dialog closes. Use the close button, Escape or the surrounding backdrop to return to the collection.

Illustrations use an opaque-origin `sandbox="allow-scripts"` iframe. No hardware permission, same-origin access, automatic audio, top navigation or popups are granted. The parent validates resize/ready messages against the iframe window and random token, and reports previews that do not signal readiness.

**440 Hz is not listed. Its repository is untouched.** Old local illustration assets may remain unused; they are not the source of the connected project cards.

Failed metadata requests leave the available projects usable and show direct project links plus a notice. The loader still supports optional curated fallbacks for future registry entries, but the registered entries do not use them. Cross-origin project hosts must serve public JSON with suitable CORS headers. Registration alone does not publish a project's `portal/` folder: its manifest URL must already be publicly reachable.

[Project contract and onboarding](docs/PROJECTS.md) · [Reusable starter](templates/portal/)

## Institutional links and collection filters

The header links to MUK’s event schedule. Update this link when a dedicated lab page is available. Use the original transparent black web logo from the [MUK press centre](https://muk.ac.at/en/themuk/press/download-center/muk-logos.html) with a CSS inversion on dark backgrounds.

Use `interactiveHint` for a short paragraph describing what the tool does and how artists or researchers might use it. Other optional registry fields are `research` (an array of linked article IDs), `uses` (composition, analysis, performance, learning, movement) and `setup` (full application requirements). Uses also match project categories and tags. Illustrations run without equipment.

## Publish and test

In **Settings → Pages → Source**, select **GitHub Actions**. The included **Publish portal** workflow validates, builds `_site/`, runs browser checks on push/manual runs, deploys and verifies the public commit. Use Actions to avoid duplicate deployments. Existing source/reference material is preserved, and repository visibility is not changed.

**Registry edits do not require manual compilation.** Commit valid JSON to `main`; the workflow runs the build and deployment. `_site/` is generated and uploaded, not committed. Project counts, numbering and browser-test expectations follow the registry order rather than a fixed four-project list. The build validates IDs, duplicates, manifest URLs and JSON syntax before packaging. Browser checks fail with an endpoint report when a registered public manifest is unavailable.

Node 22+; no npm dependencies:

```bash
npm test
npm run build
python3 -m http.server 8000 --directory _site
```

Use HTTP(S), not `file://`. For browser tests:

```bash
python -m pip install playwright==1.55.0
python -m playwright install chromium
python tests/browser.py
# CHROME_BIN=/usr/bin/chromium python tests/browser.py
```

The data tests cover metadata, registry validation, safe URLs, CSV parsing, events/timezones and microphone lifecycle/energy with simulated inputs. Browser tests cover desktop/mobile, subpath assets, filters, motion persistence, denied permissions, simulated microphone start/stop, pause/offscreen cleanup, text sanitisation and sandboxing. An end-to-end section loads all enabled projects' actual public manifests, images and optional interactive previews (requires network), including Stargaze’s pointer and keyboard input and parent-controlled motion pause. Screenshots, endpoint diagnostics and the result summary are stored as the `portal-browser-checks` Actions artifact. These checks are not a physical-microphone, eye-tracker or all-browser compatibility certification.

## Sources and credits

The venue, opening and instrument description derive from the original PDFs in `Reference/`. The programme credits the photograph to **Angelika Maier**. The artwork, institutional marks and documents retain their respective rights; this repository does not grant reuse rights over them. Project descriptions derive from their own documentation; the hero and thumbnail graphics are illustrative artwork. MUK should review institutional branding and legal requirements before official promotion.

Technical references: [getUserMedia](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia), [stopping input tracks](https://developer.mozilla.org/en-US/docs/Web/API/MediaStreamTrack/stop), [GitHub Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages), [publishing a Google Sheet](https://support.google.com/docs/answer/183965).

Developed by [Adrián Artacho](https://muk.ac.at/studienangebot/lehrende/details/adrian-artacho.html), researcher at the Music and Arts University of the City of Vienna (MUK).


### Preview an unpublished project locally

Run `npm run build -- --preview lightkeys ../../Labware/LightKeys/portal` and serve `_site` on localhost. This copies only the three presentation files into the local build. Use `npm run build` to restore public URLs. Publish the LightKeys portal folder before deploying its registry entry.

Each tool’s Copy tool link button creates a URL such as `#tool-virtualface`. Opening it selects Tools & resources and opens the available preview.
