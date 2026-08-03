/**
 * format.js — shared display-formatting helpers for job/transcript metadata.
 *
 * formatDuration, formatNumber, and formatModelName were previously
 * implemented independently in Sidebar.vue, ProcessingState.vue, and the
 * (now removed) MetadataTab.vue, each annotated "Duplicated in X — keep in
 * sync" rather than actually being shared. Extracted here so there is
 * exactly one implementation of each.
 */

/**
 * Format a duration in seconds as "m:ss".
 *
 * @param {number|null|undefined} seconds
 * @returns {string} e.g. "2:05", or "N/A" if seconds is null/undefined
 */
export function formatDuration(seconds) {
  if (seconds === null || seconds === undefined) return 'N/A'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

/**
 * Format a number to a fixed number of decimal places.
 *
 * @param {number|null|undefined} value
 * @param {number} [decimals=1]
 * @returns {string} e.g. "12.35", or "N/A" if value is null/undefined
 */
export function formatNumber(value, decimals = 1) {
  if (value === null || value === undefined) return 'N/A'
  return value.toFixed(decimals)
}

/**
 * Format a HuggingFace model id as a human-readable title, e.g.
 * "openai/whisper-large-v3-turbo" -> "Whisper Large V3 Turbo".
 *
 * @param {string|null|undefined} model
 * @returns {string}
 */
export function formatModelName(model) {
  if (!model) return 'N/A'
  const base = model.split('/').pop()
  const spaced = base.replace(/-/g, ' ')
  return spaced.split(' ').map(word =>
    word.charAt(0).toUpperCase() + word.slice(1).toLowerCase()
  ).join(' ')
}
