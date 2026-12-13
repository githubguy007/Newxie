// Run from themes/freighter/base with swift cards.swift. Each 135-pixel row has one padding byte
// for displayio.Bitmap's 32-bit row alignment at 8 bits per pixel.
import AppKit
import CoreText

let font = CTFontCreateWithName("DINCondensed-Bold" as CFString, 200, nil)
var cards = Data()
for digit in 0...9 {
    var character = UniChar(48 + digit)
    var glyph: CGGlyph = 0
    precondition(CTFontGetGlyphsForCharacters(font, &character, &glyph, 1))
    let path = CTFontCreatePathForGlyph(font, glyph, nil)!
    let box = path.boundingBoxOfPath
    let ctx = CGContext(data: nil, width: 135, height: 240, bitsPerComponent: 8,
                        bytesPerRow: 136, space: CGColorSpaceCreateDeviceGray(),
                        bitmapInfo: CGImageAlphaInfo.none.rawValue)!
    ctx.setFillColor(gray: 0, alpha: 1)
    ctx.fill(CGRect(x: 0, y: 0, width: 135, height: 240))
    ctx.translateBy(x: 67.5, y: 120)
    ctx.scaleBy(x: (digit == 1 ? 55 : 94) / box.width, y: 184 / box.height)
    ctx.translateBy(x: -box.midX, y: -box.midY)
    ctx.addPath(path)
    ctx.setFillColor(gray: 1, alpha: 1)
    ctx.fillPath()
    let pixels = ctx.data!.assumingMemoryBound(to: UInt8.self)
    for y in 0..<240 {
        let row = y % 120
        for x in 0..<135 {
            let dx = max(0, abs(x - 67) - 56)
            let dy = max(0, max(11 - row, row - 108))
            let radius = dx*dx + dy*dy
            var level = 1
            if radius <= 81 {
                // Charcoal enamel, a narrow bevel, and warm screen-printed ink.
                let base = (y < 120 ? 11 : 8) - row / 25
                let ink = (y < 120 ? 62 : 60) - row / 40
                level = base + (ink - base) * Int(pixels[y * 136 + x]) / 255
                if radius > 64 { level = row < 60 ? 19 : 3 }
            }
            cards.append(UInt8(level))
        }
        cards.append(0)
    }
}
try cards.write(to: URL(fileURLWithPath: "cards.bin"))
