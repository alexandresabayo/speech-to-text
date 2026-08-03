import { describe, it, expect } from 'vitest'
import { useExporter } from './useExporter'

/**
 * Minimal SpeakerRegistry stand-in exposing only getDisplayName, which is
 * all useExporter's _displayName() calls through speakerRegistry.value for.
 */
function makeRegistry(names = {}) {
  return {
    value: {
      getDisplayName: (id) => names[id] ?? id,
    },
  }
}

describe('useExporter TXT export — speaker rename', () => {
  it('renames every paragraph line prefix', () => {
    const paragraphs = {
      value: [
        '[0.00] SPEAKER_00: Hello.',
        '[1.00] SPEAKER_01: Hi.',
        '[2.00] SPEAKER_00: Bye.',
      ].join('\n'),
    }
    const { exportContent } = useExporter({
      transcript: { value: null },
      speakerRegistry: makeRegistry({ SPEAKER_00: 'Alice', SPEAKER_01: 'Bob' }),
      metadata: { value: {} },
      paragraphs,
    })

    const txt = exportContent('TXT')

    expect(txt).toContain('Alice: Hello.')
    expect(txt).toContain('Bob: Hi.')
    expect(txt).toContain('Alice: Bye.')
  })

  it('does not rewrite an uppercase-word-followed-by-colon that appears inside the spoken text itself', () => {
    // Regression test for the corruption bug: a paragraph line whose
    // spoken content happens to quote another speaker's raw id mid-sentence
    // must not have that embedded token rewritten -- only the actual
    // "[timestamp] SPEAKER_ID:" prefix at the start of the line should be.
    const paragraphs = {
      value: [
        "[0.00] SPEAKER_00: Just to repeat, SPEAKER_01: said we're on track.",
        "[5.00] SPEAKER_01: That's right.",
      ].join('\n'),
    }
    const { exportContent } = useExporter({
      transcript: { value: null },
      speakerRegistry: makeRegistry({ SPEAKER_00: 'Alice', SPEAKER_01: 'Bob' }),
      metadata: { value: {} },
      paragraphs,
    })

    const txt = exportContent('TXT')

    // The real line-start prefixes are still renamed correctly.
    expect(txt).toContain("Alice: Just to repeat, SPEAKER_01: said we're on track.")
    expect(txt).toContain("Bob: That's right.")

    // The mid-sentence occurrence must survive untouched -- it is not a
    // paragraph-line speaker prefix, just text the speaker said.
    expect(txt).not.toContain("Bob: said we're on track")
  })

  it('leaves plain uppercase words followed by a colon inside speech alone', () => {
    const paragraphs = {
      value: "[0.00] SPEAKER_00: OK: let's move on to Q3.",
    }
    const { exportContent } = useExporter({
      transcript: { value: null },
      speakerRegistry: makeRegistry({ SPEAKER_00: 'Alice' }),
      metadata: { value: {} },
      paragraphs,
    })

    const txt = exportContent('TXT')

    expect(txt).toContain("Alice: OK: let's move on to Q3.")
  })
})
