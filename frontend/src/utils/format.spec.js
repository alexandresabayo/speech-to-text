import { describe, it, expect } from 'vitest'
import { formatDuration, formatNumber, formatModelName } from './format'

describe('formatDuration', () => {
  it('formats seconds as m:ss', () => {
    expect(formatDuration(125)).toBe('2:05')
  })

  it('pads single-digit seconds', () => {
    expect(formatDuration(65)).toBe('1:05')
  })

  it('handles zero', () => {
    expect(formatDuration(0)).toBe('0:00')
  })

  it('truncates fractional seconds', () => {
    expect(formatDuration(59.9)).toBe('0:59')
  })

  it('returns N/A for null', () => {
    expect(formatDuration(null)).toBe('N/A')
  })

  it('returns N/A for undefined', () => {
    expect(formatDuration(undefined)).toBe('N/A')
  })
})

describe('formatNumber', () => {
  it('formats to one decimal place by default', () => {
    expect(formatNumber(12.345)).toBe('12.3')
  })

  it('respects a custom decimals argument', () => {
    expect(formatNumber(12.345, 2)).toBe('12.35')
  })

  it('formats whole numbers with trailing zero', () => {
    expect(formatNumber(10)).toBe('10.0')
  })

  it('returns N/A for null', () => {
    expect(formatNumber(null)).toBe('N/A')
  })

  it('returns N/A for undefined', () => {
    expect(formatNumber(undefined)).toBe('N/A')
  })
})

describe('formatModelName', () => {
  it('formats a namespaced model id as a title', () => {
    expect(formatModelName('openai/whisper-large-v3-turbo')).toBe('Whisper Large V3 Turbo')
  })

  it('formats a model id with no namespace', () => {
    expect(formatModelName('whisper-large-v3')).toBe('Whisper Large V3')
  })

  it('returns N/A for null', () => {
    expect(formatModelName(null)).toBe('N/A')
  })

  it('returns N/A for an empty string', () => {
    expect(formatModelName('')).toBe('N/A')
  })

  it('returns N/A for undefined', () => {
    expect(formatModelName(undefined)).toBe('N/A')
  })
})
