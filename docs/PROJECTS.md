# Connect a project to the portal

The portal controls layout; the project repository owns its description, credits, image, links and optional interactive sketch. No submodules, GitHub API keys or duplicated application code are required at runtime.

## 1. Publish the presentation folder

Copy `templates/portal/` to the directory **actually published by the project's Pages configuration**. For a `/docs` publishing source use `docs/portal/`; when a workflow packages an artifact, explicitly copy `portal/` into it. Merely committing an excluded directory does not publish it.

```text
portal/
├── metadata.json
├── preview.svg
└── index.html
```

Replace the template's title, description, image, people and links. Adapt the self-contained visual starter, or remove it and omit `embed` for a thumbnail-only card.

## 2. Metadata contract

```json
{
  "version": 1,
  "title": "PianoRules",
  "description": "Rule-based interaction for MIDI pianos.",
  "category": "performance",
  "format": "Browser tool",
  "status": "active",
  "people": ["Adrián Artacho"],
  "tags": ["MIDI", "Disklavier"],
  "preview": "./preview.webp",
  "previewAlt": "Describe the image for screen-reader users.",
  "embed": "./index.html",
  "project": "../",
  "repository": "https://github.com/MUK-Labs/PianoRules",
  "documentation": "../docs/",
  "publication": null
}
```

Required: `title`, plus at least one of `project` or `repository`. Everything else is optional. Version 1 is supported; omit `version` for compatibility with the original proposal. `subtitle` is accepted for `description`, and `portal` as an alias for `embed`. An embed may also be an object with a `src` property. People and documentation links appear on cards when provided.

Use filters include `performance`, `learning`, `composition`, `analysis` and `movement`. The registry can supplement the manifest with a `uses` array and a plain-text `setup` note. Select All uses to see every project. Matching tags also qualify a card for a filter. The Learning collection contains Expressive Performance Lab and Tutor. Movement brings together VirtualFace and SALTA. Text is plain text, not HTML or Markdown. Relative URLs resolve beside the manifest, never beside the central portal. Links must use HTTPS (localhost HTTP is allowed for development). Thumbnail images may be SVG, WebP, PNG or JPEG.

## 3. Central registry and automatic publishing

Add to the `projects` array in `data/projects.json`:

```json
{
  "id": "my-project",
  "manifest": "https://my-org.github.io/my-project/portal/metadata.json"
}
```

Use a comma **between** entries, but no trailing comma after the final entry. IDs must be unique, begin with a letter/number and contain only letters, numbers, `_` and `-`. Array order is card order; `enabled: false` hides an entry. URLs can point to different accounts, organizations or custom domains.

Commit to `main`: **Publish portal** automatically validates the registry, builds `_site/`, checks public manifests and previews, and deploys to Pages. No manual compilation or committed build folder is needed. `npm test` and `npm run build` can also be run locally before committing. Tests derive count and order from the registry, so adding or reordering entries no longer requires editing a fixed four-project assertion. Known previews have additional interaction tests; new projects receive generic image, sandbox, sizing and ready-handshake checks.

The browser retrieves manifests on page load with a 6.5-second timeout and 64 KiB limit per manifest. Valid cards are rendered after requests settle. A failed project does not break the others; a notice supplies a direct project link. An optional `fallback` object can use the metadata contract, resolving relative paths against the central registry. The current collection deliberately has **no duplicate fallback descriptions**: its content lives in the project repositories.

The manifest server must permit public cross-origin reads, for example `Access-Control-Allow-Origin: *`. A `github.com/.../blob/...` URL is not a published Pages JSON endpoint. No proxy or authentication is attempted; never put secrets in metadata. Browser integration saves `project-endpoints.json` with HTTP/CORS diagnostics and fails when a registered manifest is not publicly available. Publishing the central portal cannot by itself publish another repository's files.

## 4. Interactive previews

Selecting a thumbnail, choosing **Interactive** or following a direct tool link replaces the thumbnail with the interactive view. Only one illustration is open at a time. Opening another, selecting **Interactive** again or clicking outside restores the thumbnail. Entering or leaving fullscreen preserves the open illustration.

The optional registry field `interactiveHint` replaces the card summary while the interactive view is open. Briefly describe what the tool does and illustrate its artistic, pedagogical or research potential with a concrete example. Keep control instructions in the embedded view. Keep the view compact, responsive and silent. **Open resource** links to the project’s own site. **Copy tool link** appears in **Setup, credits & research** alongside the project links.

For a video, set the optional `youtubeDemo` field in the central registry to the 11-character YouTube video ID. The ID is public, including for unlisted videos. **Watch demo** opens a separate dialog and creates a privacy-enhanced YouTube player only when selected. Closing the dialog removes the player. The illustration sandbox stays unchanged.

The iframe has `sandbox="allow-scripts"` only. It has an opaque origin even when the project and portal share a `muk-labs.github.io` host. Do not add `allow-same-origin`. Camera, microphone, MIDI, geolocation and autoplay are denied; popups, forms and top navigation are not enabled. Prefer inline CSS/classic JavaScript; module imports, storage and fetches that assume a normal origin may fail. The main portal's opt-in microphone is separate and never delegated to these frames.

The portal adds `prlToken`, `motion=on|off` and `embed=1` query parameters. A ready signal lets it distinguish an initialized sketch from a blank/blocked page:

```js
const token = new URLSearchParams(location.search).get('prlToken');
parent.postMessage({type: 'prl:ready', token}, '*');
parent.postMessage({
  type: 'prl:resize', token,
  height: document.body.scrollHeight
}, '*');
```

The initial height is 270 px; resizing is clamped to 180–520 px. The parent checks both the source iframe window and its random token. If the view takes more than ten seconds to signal readiness, the portal shows a notice and keeps the project link available. These messages contain no private information.

The parent sends `{type:'prl:visibility', token, active:boolean}` when visibility or global motion changes. A preview should verify `event.source === parent` and the token, and pause its animation when inactive. Also honor the initial `motion` query parameter and document visibility. Closing a preview or changing filters destroys the frame. A parent cannot force arbitrary third-party scripts to honor a pause message; review content before registering it.

A host's frame restrictions can block a preview, so always retain the full project link. Test the real iframe, not merely the standalone page, with keyboard controls and a narrow screen.

## Registered collection

Display order follows the registry.

1. **PianoRules** owns its metadata, SVG and silent phrase memory illustration in [PianoRules/portal](https://github.com/MUK-Labs/PianoRules/tree/main/portal). A virtual keyboard simulates MIDI input. The piano roll compares the performer’s phrase with the Disklavier’s response as the rule changes.
2. **Tesserakt 2.0** owns its metadata, thumbnail and interactive tesseract sketch in [TesserAkt/portal](https://github.com/AdrianArtacho/TesserAkt/tree/main/portal). Its Pages artifact publishes `portal/` and the full presentation at `site/`.
3. **Expressive Performance Lab** owns its metadata, thumbnail and interactive variation in [Klavier/portal](https://github.com/MUK-Labs/Klavier/tree/main/portal). The illustration opens with **Timing** selected. Visitors can also adjust MIDI velocity and key duration and inspect individual notes. Its `learning` category and `Performance` tag place it in both filters.
4. [**Stargaze**](https://github.com/MUK-Labs/Stargaze/tree/main/portal) uses three star fields for a silent, probabilistic study of gaze and musical gesture. Pointer dwell, touch and keyboard input generate phrases from stellar properties, spatial relationships and the preceding music. The separate performance application handles camera and MIDI access.
5. [**Tutor**](https://github.com/MUK-Labs/Tutor/tree/main/portal) synchronises a simulated performance with the score, keyboard, feedback cube and sliders. Visitors can compare the same phrase across six illustrative sessions. The full application keeps the pianist’s practice history in the browser.
6. [**sound2midi**](https://github.com/MUK-Labs/sound2midi/tree/main/portal) illustrates pitch detection with a silent piano roll and a sensitivity slider.
7. [**VirtualFace**](https://github.com/MUK-Labs/VirtualFace/tree/main/portal) opens with two imagined VR instruments. In **Tuning space** a virtual hand follows a vertical drag across three two-octave piano keyboards. Each pitch varies continuously in cents between just intonation, 12 EDO and 19 EDO. All three tunings share C4. Shift with the up or down arrow moves by 5% of the distance between tunings. **Intervals** applies signed steps within C major to the last pitch, following [Leon Gruenbaum’s Samchillian](https://www.leongruenbaum.com/mishasamchillian). The centre key repeats the note. **Design** traces C–G–E–A–D across eight movable keys and measures the path in key widths.

   When compression is available, this illustration sends a `prl:controller` message with the frame token and a gzip-compressed, base64url-encoded controller snapshot. PORTAL accepts only the active VirtualFace frame and adds the snapshot as a `#controller=` fragment to the registered resource URL. For **Tuning space**, `projected: true` labels the link **Play in 2D** and the snapshot contains 75 key faces with the three reference tunings on separate MIDI channels. **Intervals** sends `snapshot: null` to remove the link because the pitches depend on previous key presses. For screen layouts the link reads **Play this layout**. Both open the browser instrument in a new tab. Closing the illustration removes the link. The silent illustration simulates hand tracking without a camera, headset or MIDI access.
8. [**SALTA**](https://github.com/MUK-Labs/saltaR/tree/main/portal) follows a solo pianist through four segments of a simulated six-second phrase. Each annotation spans its duration above the synchronised video, audio, MIDI and acceleration tracks. Selecting a segment moves to its start. **Next segment** follows the pianist’s phrasing, including the release before the rising notes. **Documentation** opens the [SALTA user guide](https://salta.mdw.ac.at/docs/).

The central registry contains manifest URLs, IDs and optional editorial fields. For related studies, set `research` to an array of research article IDs, `role` to the person’s contribution and `collaborator` to the ID of their profile link in that article. Link back with `#tool-<id>` to reveal the tool even when filtered out. 440 Hz is not listed, and its repository was not changed. Update content in the project's folder, let that project's Pages deployment complete, then reload the portal. No central content copy or rebuild is required for a metadata change, subject to the source host's cache. Registry changes themselves are automatically built and deployed from this repository.
