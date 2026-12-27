import assert from 'node:assert/strict'

// Sample the composited background behind actual glyph positions. A solid token
// alone cannot represent the gradients and alpha-blended glass in both themes.
export async function checkDashboardContrast(page, selectors = [
    '.heading h1', '.heading p', '.heading .primary', 'nav a.active span',
    '.legend-label.ALLOW', '.legend-label.REVIEW', '.legend-label.BLOCK',
    '.legend b', '.bars small', 'tbody .badge', '.events .line a',
    '.coverage-meter b', '.latency strong', '.model-id .status',
  ], borders = []) {
  const pixels = await page.screenshot({style: '* { -webkit-text-fill-color: transparent !important }'})
  const results = await page.evaluate(async ({selectors, borders, encoded}) => {
    const raw = Uint8Array.from(atob(encoded), c => c.charCodeAt(0))
    const bitmap = await createImageBitmap(new Blob([raw], {type:'image/png'}))
    const context = new OffscreenCanvas(bitmap.width, bitmap.height).getContext('2d')
    context.drawImage(bitmap, 0, 0)
    const luminance = rgb => {
      const [r,g,b] = Array.from(rgb).slice(0,3).map(byte => {
        const x = byte / 255
        return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4
      })
      return .2126*r + .7152*g + .0722*b
    }
    const contrast = (a,b) => (Math.max(a,b)+.05)/(Math.min(a,b)+.05)
    const labels = selectors.map(selector => {
      const el = document.querySelector(selector)
      const text = [...el.childNodes].find(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim())
      const range = document.createRange()
      range.selectNodeContents(text)
      const rect = range.getBoundingClientRect()
      const x = Math.floor((rect.left + rect.width/2) * bitmap.width / innerWidth)
      const y = Math.floor((rect.top + rect.height/2) * bitmap.height / innerHeight)
      if (x < 0 || x >= bitmap.width || y < 0 || y >= bitmap.height) throw Error('Contrast sample outside viewport')
      const bg = luminance(context.getImageData(x,y,1,1).data)
      const fg = luminance(getComputedStyle(el).color.match(/[\d.]+/g).map(Number))
      return {selector, ratio: contrast(bg,fg)}
    })
    // Compare the painted left edge with the surrounding panel, outside any focus halo.
    const edges = borders.map(selector => {
      const rect = document.querySelector(selector).getBoundingClientRect()
      const x = Math.round(rect.left * bitmap.width / innerWidth)
      const y = Math.floor((rect.top + rect.height/2) * bitmap.height / innerHeight)
      if (x < 6 || x >= bitmap.width || y < 0 || y >= bitmap.height) throw Error('Border outside viewport')
      const pixel = left => luminance(context.getImageData(left,y,1,1).data)
      return {selector, ratio: contrast(pixel(x),pixel(x-6))}
    })
    return {labels,edges}
  }, {selectors, borders, encoded:pixels.toString('base64')})
  for (const {selector,ratio} of results.labels) assert.ok(ratio >= 4.5, selector + ' contrast ' + ratio.toFixed(2))
  for (const {selector,ratio} of results.edges) assert.ok(ratio >= 3, selector + ' border contrast ' + ratio.toFixed(2))
  return Math.min(...results.labels.map(r => r.ratio))
}
