/**
 * useExporter — composable for transcript export logic.
 *
 * Extracts JSON, SRT, and TXT format encoding plus filename derivation from
 * Topbar.vue.
 *
 * Candidate-5 fixes applied in this revision:
 *
 * 1. Duration unit divergence (silent bug):
 *    The old frontend rendered "X.X min" while text_exporter.py renders
 *    "X.X seconds".  Both now render seconds so TXT output is identical
 *    from either path.
 *
 *    Old:  `Duration     : ${(meta.duration / 60).toFixed(1)} min`
 *    New:  `Duration     : ${meta.duration.toFixed(1)} seconds`
 *
 * 2. SRT timestamp rollover (edge-case correctness):
 *    The Python SrtExporter handles millisecond overflow (e.g. 999.9995 s
 *    rounds ms to 1000, which must carry into seconds).  The JS version
 *    did not.  Both now use the same carry-propagation logic.
 *
 * All inputs are Vue refs (or computed refs) for reactivity without
 * re-initialisation:
 *
 *   const { exportContent, filename } = useExporter({
 *     transcript:            computed(() => props.transcript),
 *     speakerRegistry,       // injected ref — replaces speakerDisplayMapping
 *     metadata:              computed(() => props.metadata),
 *     paragraphs:            computed(() => props.paragraphs),
 *   })
 *
 * Tests can import the composable directly with plain ref() wrappers —
 * no component mounting required.
 */

const _SEPARATOR = '='.repeat(70)

/**
 * Format seconds as HH:MM:SS,mmm (SRT spec).
 *
 * Matches the rollover logic in api/srt_exporter.py:
 *   if ms >= 1000 → carry into seconds
 *   if seconds >= 60 → carry into minutes
 *   if minutes >= 60 → carry into hours
 *
 * @param {number|null|undefined} seconds
 * @returns {string}
 */
function _formatTimestamp(seconds) {
  if (seconds === null || seconds === undefined) return '--:--:--.---'

  let h  = Math.floor(seconds / 3600)
  let m  = Math.floor((seconds % 3600) / 60)
  let s  = Math.floor(seconds % 60)
  let ms = Math.round((seconds % 1) * 1000)

  // Carry-propagation — mirrors srt_exporter.py
  if (ms >= 1000) {
    ms = 0
    s += 1
    if (s >= 60) {
      s = 0
      m += 1
      if (m >= 60) {
        m = 0
        h += 1
      }
    }
  }

  return [
    h.toString().padStart(2, '0'),
    m.toString().padStart(2, '0'),
    s.toString().padStart(2, '0'),
  ].join(':') + ',' + ms.toString().padStart(3, '0')
}

/**
 * @param {{ transcript: import('vue').Ref, speakerRegistry: import('vue').Ref,
 *           metadata: import('vue').Ref, paragraphs: import('vue').Ref }} refs
 */
export function useExporter({ transcript, speakerRegistry, metadata, paragraphs }) {
  // ── Internal helpers ───────────────────────────────────────────────────

  function _displayName(speakerId) {
    return speakerRegistry?.value?.getDisplayName(speakerId) ?? speakerId
  }

  function _exportJson() {
    const segments = transcript?.value?.segments ?? []
    return JSON.stringify(segments, null, 2)
  }

  function _exportSrt() {
    const segments = transcript?.value?.segments ?? []
    const lines = []
    segments.forEach((seg, idx) => {
      lines.push(idx + 1)
      lines.push(`${_formatTimestamp(seg.start)} --> ${_formatTimestamp(seg.end)}`)
      lines.push(`${_displayName(seg.speaker)}: ${seg.text ?? ''}`)
      lines.push('')
    })
    return lines.join('\n').trimEnd()
  }

  function _exportText() {
    const meta = metadata?.value ?? {}
    const gpu  = meta.gpu ?? {}
    const peakVram = gpu.peak_vram_gb != null
      ? gpu.peak_vram_gb.toFixed(2) + ' GB'
      : 'N/A'

    // Duration in seconds — matches text_exporter.py exactly.
    // (Previously this used (duration / 60).toFixed(1) + " min", which diverged.)
    const durationStr = meta.duration != null
      ? meta.duration.toFixed(1) + ' seconds'
      : '0.0 seconds'

    const header = [
      `Transcription: ${meta.filename ?? 'unknown'}`,
      `Model        : ${meta.model ?? 'unknown'}`,
      `Duration     : ${durationStr}`,
      `Generated in : ${meta.processing_time != null ? meta.processing_time.toFixed(1) : '0.0'} seconds`,
      '',
      _SEPARATOR,
      '',
    ].join('\n')

    // Apply display names to the paragraph string produced by the backend.
    let content = paragraphs?.value ?? ''
    if (speakerRegistry?.value && content) {
      content = content.replace(
        /([A-Z0-9_]+):/g,
        (_, speakerId) => `${_displayName(speakerId)}:`,
      )
    }

    const footer = ['', _SEPARATOR, `Peak VRAM: ${peakVram}`, ''].join('\n')

    return header + content + footer
  }

  // ── Public API ─────────────────────────────────────────────────────────

  /**
   * Encode the transcript in the requested format.
   *
   * @param {'JSON'|'SRT'|'TXT'} format
   * @returns {string}
   */
  function exportContent(format) {
    switch (format) {
      case 'JSON': return _exportJson()
      case 'SRT':  return _exportSrt()
      case 'TXT':
      default:     return _exportText()
    }
  }

  /**
   * Derive the download filename for the requested format.
   *
   * @param {'JSON'|'SRT'|'TXT'} format
   * @returns {string}
   */
  function filename(format) {
    const meta     = metadata?.value ?? {}
    const original = meta.filename ?? 'transcript'
    const base     = original.replace(/\.[^.]+$/, '')
    const ts       = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19)
    const name     = (base && base !== 'transcript' && base !== 'unknown') ? base : `transcript-${ts}`
    const ext      = { JSON: 'json', SRT: 'srt', TXT: 'txt' }[format] ?? 'txt'
    return `${name}.${ext}`
  }

  return { exportContent, filename }
}
