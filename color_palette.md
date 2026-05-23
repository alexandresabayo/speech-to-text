# Color Palette

```css
:root {

  /* --- BASE BACKGROUNDS & CONTEXTS (Slate) --- */
  --bg-dark:   #191919;  /* Deepest layer — hover states on cards, subtle borders */
  --bg-medium: #262625;  /* Main application background */
  --bg-light:  #40403e;  /* Card background, code blocks */

  /* --- NEUTRAL UTILITIES (Cloud) --- */
  --cloud-dark:   #666663;  /* Muted borders, disabled states */
  --cloud-medium: #91918d;  /* Secondary text, icon fills */
  --cloud-light:  #bfbfba;  /* Tertiary text, placeholders */

  /* --- TYPOGRAPHY (Ivory) --- */
  --text-primary: #fafaf7;  /* Main readable text — high contrast */
  --text-medium:  #f0f0eb;  /* Supporting body text, labels */
  --text-dark:    #e5e4df;  /* Dimmed / meta text */

  /* --- BRAND ACCENTS (New Green) --- */
  --brand-primary:   #39503b;  /* Forest Textile — primary actions, buttons */
  --brand-secondary: #8ba48f;  /* Sage Fiber — active states, badges, accents */
  --brand-tertiary:  #e1e8de;  /* Celadon Paper — highlight text, subtle pills */

  /* --- SYSTEM UTILITIES --- */
  --system-black: #000000;
  --system-white: #ffffff;
  --system-focus: #61aaf2;  /* Focus rings — accessibility */
  --system-error: #bf4d43;  /* Error states, destructive actions */

}
```

---

## Usage Notes

**Backgrounds** are ordered by depth, not lightness — `--bg-medium` is the ground, `--bg-dark` goes *below* it (borders, hover sinks), `--bg-light` lifts *above* it (cards, blocks).

**Cloud** neutrals bridge backgrounds and text. Use them for anything that should recede : borders, icons, secondary labels. Never use them for primary text.

**Ivory** text tokens are very close in value — use `--text-primary` for anything that needs to be read, reserve `--text-dark` for timestamps, metadata, captions.

**Brand greens** follow a dark-to-light progression : Forest → Sage → Celadon. In practice : Forest for interactive elements, Sage for states and feedback, Celadon for subtle surface tints.

**System utilities** are functional only — never use them decoratively.
