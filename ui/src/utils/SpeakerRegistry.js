/**
 * SpeakerRegistry - Single source of truth for speaker display state.
 *
 * Merges SpeakerDisplayMapping and ColorAssignment, which were always
 * initialised together, always injected together, and always called
 * in tandem.  No consumer ever needed one without the other.
 *
 * What changed vs the two-class approach:
 *   - One initFromSegments() call replaces two.
 *   - One inject('speakerRegistry') replaces two inject() calls.
 *   - The COLOR_PALETTE, color index arithmetic, and the invariant that
 *     color is tied to first-appearance order and never changes on rename
 *     are all encapsulated here — no consumer needs to know any of that.
 *
 * Streaming: addSpeaker() still exists for incremental updates; it assigns
 * both name and color in one call.
 *
 * Testability: construct one SpeakerRegistry, call initFromSegments(),
 * assert on getDisplayName / getColor / rename in a single test.
 * Previously testing the color-after-rename invariant required constructing
 * and coordinating two objects.
 */

// Predefined palette of 6 muted, desaturated colors optimised for dark backgrounds.
const COLOR_PALETTE = [
  '#9A7AAF', // muted violet
  '#B07A6E', // muted terracotta
  '#6A9BAF', // muted steel blue
  '#7A9E82', // muted sage
  '#B09A6A', // muted amber
  '#6A9A9A', // muted teal
]

class SpeakerRegistry {
  constructor() {
    /** @type {string[]} Speaker IDs in first-appearance order. */
    this._order = []
    /** @type {Object.<string, string>} Raw ID → display name. */
    this._names = {}
    /** @type {Object.<string, string>} Raw ID → hex color (never changes after assignment). */
    this._colors = {}
  }

  /**
   * Initialise registry from a list of segments, auto-generating
   * 'Speaker N' names and assigning colors in first-appearance order.
   * Replaces the two separate initFromSegments / buildIndexFromSegments calls.
   *
   * @param {Array<{speaker: string}>} segments
   */
  initFromSegments(segments) {
    this._order = []
    this._names = {}
    this._colors = {}

    let nameIdx = 1
    for (const seg of segments) {
      const id = seg.speaker
      if (!Object.prototype.hasOwnProperty.call(this._names, id)) {
        this._order.push(id)
        this._names[id] = `Speaker ${nameIdx++}`
        this._colors[id] = COLOR_PALETTE[(this._order.length - 1) % COLOR_PALETTE.length]
      }
    }
  }

  /**
   * Get the display name for a speaker.
   *
   * @param {string} speakerId - Raw speaker ID (e.g. "SPEAKER_00")
   * @returns {string} Display name (e.g. "Speaker 1"), or raw ID if not registered.
   */
  getDisplayName(speakerId) {
    return this._names[speakerId] ?? speakerId
  }

  /**
   * Get the assigned color for a speaker.
   * Color is fixed at first-appearance time and never changes on rename.
   *
   * @param {string} speakerId - Raw speaker ID
   * @returns {string} Hex color string (e.g. "#B07A6E")
   */
  getColor(speakerId) {
    return this._colors[speakerId] ?? COLOR_PALETTE[0]
  }

  /**
   * Rename a speaker.  Color is unaffected.
   *
   * @param {string} speakerId - Raw speaker ID
   * @param {string} newName   - New display name; empty/whitespace reverts to raw ID
   */
  rename(speakerId, newName) {
    if (newName && newName.trim()) {
      this._names[speakerId] = newName
    } else {
      delete this._names[speakerId]
    }
  }

  /**
   * Register a new speaker with an auto-generated name and color.
   * No-op if the speaker is already registered.
   * Used for incremental streaming updates.
   *
   * @param {string} speakerId - Raw speaker ID
   */
  addSpeaker(speakerId) {
    if (!Object.prototype.hasOwnProperty.call(this._colors, speakerId)) {
      this._order.push(speakerId)
      this._names[speakerId] = `Speaker ${this._order.length}`
      this._colors[speakerId] = COLOR_PALETTE[(this._order.length - 1) % COLOR_PALETTE.length]
    }
  }

  /**
   * Get all speaker IDs in first-appearance order.
   *
   * @returns {string[]}
   */
  getSpeakerIds() {
    return [...this._order]
  }

  /**
   * Get the number of registered speakers.
   *
   * @returns {number}
   */
  getSpeakerCount() {
    return this._order.length
  }

  /**
   * Get all current display-name mappings (raw ID → display name).
   * Useful for passing to export functions.
   *
   * @returns {Object.<string, string>}
   */
  getAllMappings() {
    return { ...this._names }
  }

  /**
   * Return the full color palette (for palette pickers / tests).
   *
   * @returns {string[]}
   */
  getPalette() {
    return [...COLOR_PALETTE]
  }
}

export { SpeakerRegistry, COLOR_PALETTE }
