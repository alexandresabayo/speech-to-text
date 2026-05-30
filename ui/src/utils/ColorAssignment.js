/**
 * ColorAssignment - Frontend utility for assigning consistent, distinct colors to speakers.
 * 
 * Colors are assigned by first appearance order and tied to raw speaker IDs,
 * not display names. Renaming a speaker does not change its color.
 */

// Predefined palette of 6 muted, desaturated colors optimized for dark backgrounds
const COLOR_PALETTE = [
  '#B07A6E',  // muted terracotta
  '#6A9BAF',  // muted steel blue
  '#7A9E82',  // muted sage
  '#B09A6A',  // muted amber
  '#9A7AAF',  // muted violet
  '#6A9A9A',  // muted teal
]

class ColorAssignment {
  constructor() {
    this._speakerColors = {}
    this._speakerOrder = []
  }

  /**
   * Build color index from segments based on first appearance order.
   * 
   * @param {Array} segments - List of segment objects with speaker IDs
   */
  buildIndexFromSegments(segments) {
    const seen = {}
    for (const seg of segments) {
      const speakerId = seg.speaker
      if (!seen[speakerId]) {
        seen[speakerId] = true
        this._speakerOrder.push(speakerId)
      }
    }

    // Assign colors in order of first appearance
    for (let i = 0; i < this._speakerOrder.length; i++) {
      const speakerId = this._speakerOrder[i]
      const colorIndex = i % COLOR_PALETTE.length
      this._speakerColors[speakerId] = COLOR_PALETTE[colorIndex]
    }
  }

  /**
   * Get color for a speaker ID.
   * 
   * @param {string} speakerId - Raw speaker ID (e.g., "SPEAKER_00")
   * @returns {string} Color hex code (e.g., "#E3746C")
   */
  getColor(speakerId) {
    return this._speakerColors[speakerId] || COLOR_PALETTE[0]
  }

  /**
   * Get the color palette.
   * 
   * @returns {Array} Color palette array
   */
  getPalette() {
    return [...COLOR_PALETTE]
  }

  /**
   * Get speaker IDs in first-appearance order.
   * 
   * @returns {Array} Array of speaker IDs
   */
  getSpeakerOrder() {
    return [...this._speakerOrder]
  }

  /**
   * Add a speaker and assign a color (for streaming updates).
   * 
   * @param {string} speakerId - Raw speaker ID to add
   */
  addSpeaker(speakerId) {
    if (!this._speakerColors[speakerId]) {
      this._speakerOrder.push(speakerId)
      const colorIndex = this._speakerOrder.length - 1
      this._speakerColors[speakerId] = COLOR_PALETTE[colorIndex % COLOR_PALETTE.length]
    }
  }
}

export { ColorAssignment, COLOR_PALETTE }
