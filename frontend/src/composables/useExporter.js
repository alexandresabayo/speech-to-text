/**
 * useExporter — composable for transcript export logic.
 *
 * TXT and SRT output must match backend/text_exporter.py and backend/srt_exporter.py
 * exactly (duration units, SRT millisecond rollover) — see inline notes.
 *
 * All inputs are Vue refs (or computed refs) for reactivity without
 * re-initialisation.
 */

const _SEPARATOR = '='.repeat(70)

/**
 * Format seconds as HH:MM:SS,mmm (SRT spec).
 *
 * Matches the rollover logic in backend/srt_exporter.py:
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
    // Raw speaker IDs only, no display-name substitution — must match
    // backend/json_exporter.py's canonical JSON contract.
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
    // Anchored to the start of each "[timestamp] SPEAKER_ID:" line (the
    // format produced by Paragraph.render_for_display in backend/models.py)
    // so this only ever rewrites the speaker-id prefix. The previous
    // unanchored /([A-Z0-9_]+):/g pattern matched anywhere in the string,
    // so any uppercase-word-followed-by-colon inside the transcribed
    // speech itself (e.g. "OK: let's move on", or a paragraph quoting
    // another speaker's raw id mid-sentence) was also treated as a
    // speaker id and silently rewritten.
    let content = paragraphs?.value ?? ''
    if (speakerRegistry?.value && content) {
      content = content.replace(
        /^(\[[\d.]+\]\s*)([A-Z0-9_]+):/gm,
        (_, prefix, speakerId) => `${prefix}${_displayName(speakerId)}:`,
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
    // Skip the placeholder defaults used when metadata.filename is missing,
    // so we don't save a file literally named "transcript.txt" or "unknown.txt".
    const name     = (base && base !== 'transcript' && base !== 'unknown') ? base : `transcript-${ts}`
    const ext      = { JSON: 'json', SRT: 'srt', TXT: 'txt' }[format] ?? 'txt'
    return `${name}.${ext}`
  }

  return { exportContent, filename }
}
