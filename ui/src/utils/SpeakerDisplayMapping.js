/**
 * SpeakerDisplayMapping - Frontend utility for mapping raw speaker IDs to display names.
 * 
 * This is a presentation-only concern. The canonical Transcript always retains
 * raw speaker IDs (SPEAKER_00, etc.). Display names are applied in the UI and
 * in human-readable exports (TXT, SRT, clipboard) but never in JSON exports.
 */

class SpeakerDisplayMapping {
  constructor() {
    this._mappings = {}
  }

  /**
   * Initialize mapping from segments, auto-generating 'Speaker N' names.
   * Names are assigned in order of first appearance of each unique speaker ID.
   * 
   * @param {Array} segments - List of segment objects with speaker IDs
   */
  initFromSegments(segments) {
    const seen = {}
    let i = 1
    for (const seg of segments) {
      const speakerId = seg.speaker
      if (!seen[speakerId]) {
        seen[speakerId] = `Speaker ${i}`
        i += 1
      }
    }
    this._mappings = seen
  }

  /**
   * Get display name for a speaker ID.
   * 
   * @param {string} speakerId - Raw speaker ID (e.g., "SPEAKER_00")
   * @returns {string} Display name (e.g., "Speaker 1") or raw ID if not mapped
   */
  getDisplayName(speakerId) {
    return this._mappings[speakerId] || speakerId
  }

  /**
   * Rename a speaker.
   * 
   * @param {string} speakerId - Raw speaker ID to rename
   * @param {string} newName - New display name
   */
  renameSpeaker(speakerId, newName) {
    if (newName && newName.trim()) {
      this._mappings[speakerId] = newName
    } else {
      // Empty/whitespace - revert to raw ID
      if (this._mappings[speakerId]) {
        delete this._mappings[speakerId]
      }
    }
  }

  /**
   * Get all current mappings.
   * 
   * @returns {Object} Dictionary mapping raw speaker IDs to display names
   */
  getAllMappings() {
    return { ...this._mappings }
  }

  /**
   * Add a speaker with a specific display name (for streaming updates).
   * 
   * @param {string} speakerId - Raw speaker ID
   * @param {string} displayName - Display name to use
   */
  addSpeaker(speakerId, displayName) {
    if (!this._mappings[speakerId]) {
      this._mappings[speakerId] = displayName
    }
  }

  /**
   * Get the count of unique speakers.
   * 
   * @returns {number} Count of unique speakers
   */
  getSpeakerCount() {
    return Object.keys(this._mappings).length
  }

  /**
   * Get all speaker IDs in first-appearance order.
   * Note: This assumes initFromSegments was called with segments in order.
   * 
   * @returns {Array} Array of speaker IDs
   */
  getSpeakerIds() {
    return Object.keys(this._mappings)
  }
}

export default SpeakerDisplayMapping
