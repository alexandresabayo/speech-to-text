/**
 * useExporter — composable for transcript export logic.
 *
 * Extracts JSON, SRT, and TXT format encoding plus filename derivation from
 * Topbar.vue. The component now only manages UI state (format dropdown,
 * copy success flash) and delegates all content generation here.
 *
 * All inputs are expected to be Vue refs (or computed refs) so the composable
 * stays reactive without re-initialisation:
 *
 *   const { exportContent, filename } = useExporter({
 *     transcript:            computed(() => props.transcript),
 *     speakerDisplayMapping, // injected ref
 *     metadata:              computed(() => props.metadata),
 *     paragraphs:            computed(() => props.paragraphs),
 *   })
 *
 * Tests can import the composable directly and pass plain ref() wrappers —
 * no component mounting or DOM required:
 *
 *   const { exportContent } = useExporter({
 *     transcript: ref(fixtures.transcript),
 *     speakerDisplayMapping: ref(null),
 *     metadata: ref(fixtures.metadata),
 *     paragraphs: ref(fixtures.paragraphs),
 *   })
 *   expect(exportContent('SRT')).toContain('00:00:01,000 --> 00:00:04,500')
 */

const _SEPARATOR = '='.repeat(70)

/**
 * Format a timestamp in seconds as HH:MM:SS,mmm (SRT spec).
 *
 * @param {number|null} seconds
 * @returns {string}
 */
function _formatTimestamp(seconds) {
  if (seconds === null || seconds === undefined) return '--:--:--.---'
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  const s = seconds % 60
  const ms = Math.round((s % 1) * 1000)
  return [
    h.toString().padStart(2, '0'),
    m.toString().padStart(2, '0'),
    Math.floor(s).toString().padStart(2, '0'),
  ].join(':') + ',' + ms.toString().padStart(3, '0')
}

/**
 * @param {{ transcript: import('vue').Ref, speakerDisplayMapping: import('vue').Ref,
 *           metadata: import('vue').Ref, paragraphs: import('vue').Ref }} refs
 */
export function useExporter({ transcript, speakerDisplayMapping, metadata, paragraphs }) {
  // ── Internal helpers ───────────────────────────────────────────────────

  function _displayName(speakerId) {
    const mapping = speakerDisplayMapping?.value
    return mapping ? mapping.getDisplayName(speakerId) : speakerId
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
    const gpu = meta.gpu ?? {}
    const peakVram = gpu.peak_vram_gb != null
      ? gpu.peak_vram_gb.toFixed(2) + ' GB'
      : 'N/A'

    const header = [
      `Transcription: ${meta.filename ?? 'unknown'}`,
      `Model        : ${meta.model ?? 'unknown'}`,
      `Duration     : ${meta.duration != null ? (meta.duration / 60).toFixed(1) : '0.0'} min`,
      `Generated in : ${meta.processing_time != null ? meta.processing_time.toFixed(1) : '0.0'} seconds`,
      '',
      _SEPARATOR,
      '',
    ].join('\n')

    // Apply display names to the paragraph string produced by the backend
    let content = paragraphs?.value ?? ''
    if (speakerDisplayMapping?.value && content) {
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
    const meta = metadata?.value ?? {}
    const original = meta.filename ?? 'transcript'
    const base = original.replace(/\.[^.]+$/, '')
    const ts = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19)
    const name = (base && base !== 'transcript' && base !== 'unknown') ? base : `transcript-${ts}`
    const ext = { JSON: 'json', SRT: 'srt', TXT: 'txt' }[format] ?? 'txt'
    return `${name}.${ext}`
  }

  return { exportContent, filename }
}
