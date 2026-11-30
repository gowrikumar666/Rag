const DISPLAY_ARTIFACTS = /[\p{Cc}\p{Cf}\p{Co}\p{Cs}\uFFFD]/gu

export function cleanDisplayText(value) {
  return String(value ?? '')
    .normalize('NFKC')
    .replace(DISPLAY_ARTIFACTS, (character) => character === '\n' ? '\n' : ' ')
    .replace(/[\t\f\v ]+/g, ' ')
    .replace(/ *\n */g, '\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
}

export function displayFilename(value) {
  const filename = String(value ?? '').split(/[\\/]/).filter(Boolean).at(-1)
  return String(filename ?? '')
    .normalize('NFKC')
    .replace(DISPLAY_ARTIFACTS, '')
    .replace(/\s+/g, ' ')
    .trim() || 'Untitled document'
}