// Draws the car ahead and the light on MyPilot's drawn road. Your car, car_rear.png and car_braking.png, is cut out of a photo.
// On a Mac, run from this folder: swift build_car.swift
import AppKit

let SIZE = 240  // px, drawn on a 120 x 120 grid

func rgb(_ v: Int, _ a: Double = 1) -> CGColor {
  CGColor(srgbRed: Double(v >> 16) / 255, green: Double(v >> 8 & 255) / 255, blue: Double(v & 255) / 255, alpha: a)
}

func image(_ name: String, _ draw: (CGContext) -> Void) {
  let ctx = CGContext(data: nil, width: SIZE, height: SIZE, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                      bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
  ctx.translateBy(x: 0, y: CGFloat(SIZE))
  ctx.scaleBy(x: CGFloat(SIZE) / 120, y: -CGFloat(SIZE) / 120)
  draw(ctx)
  let png = NSBitmapImageRep(cgImage: ctx.makeImage()!).representation(using: .png, properties: [:])!
  try! png.write(to: URL(fileURLWithPath: name + ".png"))
}

// the right half of an outline, mirrored around x = 60: a start point, then curves of (control, control, end)
func body(_ start: (Double, Double), _ curves: [(Double, Double, Double, Double, Double, Double)]) -> CGPath {
  let p = CGMutablePath()
  p.move(to: CGPoint(x: 60 + start.0, y: start.1))
  for c in curves { p.addCurve(to: CGPoint(x: 60 + c.4, y: c.5), control1: CGPoint(x: 60 + c.0, y: c.1), control2: CGPoint(x: 60 + c.2, y: c.3)) }
  var end = (curves.last!.4, curves.last!.5)
  p.addLine(to: CGPoint(x: 60 - end.0, y: end.1))
  for i in stride(from: curves.count - 1, through: 0, by: -1) {
    let c = curves[i], to = i == 0 ? start : (curves[i - 1].4, curves[i - 1].5)
    p.addCurve(to: CGPoint(x: 60 - to.0, y: to.1), control1: CGPoint(x: 60 - c.2, y: c.3), control2: CGPoint(x: 60 - c.0, y: c.1))
    end = to
  }
  p.closeSubpath()
  return p
}

func fill(_ ctx: CGContext, _ path: CGPath, _ colors: [CGColor], _ y0: Double, _ y1: Double) {
  ctx.saveGState()
  ctx.addPath(path)
  ctx.clip()
  let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB)!, colors: colors as CFArray, locations: nil)!
  ctx.drawLinearGradient(g, start: CGPoint(x: 0, y: y0), end: CGPoint(x: 0, y: y1), options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
  ctx.restoreGState()
}

func stroke(_ ctx: CGContext, _ path: CGPath, _ color: CGColor, _ width: Double) {
  ctx.addPath(path)
  ctx.setStrokeColor(color)
  ctx.setLineWidth(width)
  ctx.setLineCap(.round)
  ctx.strokePath()
}

func line(_ points: [(Double, Double)]) -> CGPath {
  let p = CGMutablePath()
  p.addLines(between: points.map { CGPoint(x: $0.0, y: $0.1) })
  return p
}

func rounded(_ x: Double, _ y: Double, _ w: Double, _ h: Double, _ r: Double) -> CGPath {
  CGPath(roundedRect: CGRect(x: x, y: y, width: w, height: h), cornerWidth: r, cornerHeight: r, transform: nil)
}

// a hatchback seen from behind and above
func car(_ ctx: CGContext, _ paint: [Int], _ edge: Int) {
  let shell = body((0, 9), [(16, 9, 27, 11, 31, 17), (36, 28, 40, 42, 44, 54), (48, 62, 50, 72, 50, 84), (50, 96, 49, 106, 44, 110)])
  for side in [-1.0, 1.0] {  // tires and mirrors
    let x = 60 + side * 39
    fill(ctx, rounded(x - 8, 88, 16, 28, 4), [rgb(0x050506), rgb(0x101113)], 88, 116)
    let m = CGMutablePath()
    m.move(to: CGPoint(x: 60 + side * 38, y: 40))
    m.addLine(to: CGPoint(x: 60 + side * 50, y: 34))
    m.addQuadCurve(to: CGPoint(x: 60 + side * 56, y: 42), control: CGPoint(x: 60 + side * 57, y: 35))
    m.addQuadCurve(to: CGPoint(x: 60 + side * 41, y: 47), control: CGPoint(x: 60 + side * 52, y: 47))
    m.closeSubpath()
    fill(ctx, m, [rgb(edge), rgb(paint[2])], 34, 47)
  }
  fill(ctx, shell, paint.map { rgb($0) }, 9, 110)
  stroke(ctx, shell, rgb(edge, 0.55), 1)
  // glass: roof, then the hatch window
  let roof = body((0, 13), [(15, 13, 24, 15, 27, 20), (29, 25, 30, 28, 31, 32), (20, 30, 10, 29.5, 0, 29.5)])
  fill(ctx, roof, [rgb(0x3C4147), rgb(0x16181B)], 13, 32)
  let window = body((0, 33), [(12, 33, 23, 34, 32, 36), (35, 44, 37, 50, 39, 57), (26, 60, 12, 61, 0, 61)])
  fill(ctx, window, [rgb(0x0A0B0D), rgb(0x23272C), rgb(0x0E1012)], 33, 61)
  stroke(ctx, window, rgb(0x000000, 0.6), 1)
  // light catching the shoulders and the spoiler edge
  for side in [-1.0, 1.0] {
    stroke(ctx, line([(60 + side * 33, 22), (60 + side * 38, 38), (60 + side * 45, 58)]), rgb(0xFFFFFF, 0.35), 1.2)
  }
  let lip = CGMutablePath()
  lip.move(to: CGPoint(x: 18, y: 64))
  lip.addQuadCurve(to: CGPoint(x: 102, y: 64), control: CGPoint(x: 60, y: 69))
  stroke(ctx, lip, rgb(0xFFFFFF, 0.3), 1.2)
  // tail lights
  for side in [-1.0, 1.0] {
    let l = CGMutablePath()
    l.move(to: CGPoint(x: 60 + side * 47.5, y: 67))
    l.addQuadCurve(to: CGPoint(x: 60 + side * 49, y: 82), control: CGPoint(x: 60 + side * 50, y: 74))
    l.addLine(to: CGPoint(x: 60 + side * 38, y: 80))
    l.addLine(to: CGPoint(x: 60 + side * 24, y: 75))
    l.addLine(to: CGPoint(x: 60 + side * 24, y: 72))
    l.closeSubpath()
    ctx.saveGState()
    ctx.setShadow(offset: .zero, blur: 12, color: rgb(0xFF2A2A, 0.9))
    ctx.addPath(l)
    ctx.setFillColor(rgb(0xD81E22))
    ctx.fillPath()
    ctx.restoreGState()
    stroke(ctx, line([(60 + side * 27, 73.5), (60 + side * 46, 73.5)]), rgb(0xFF9C90), 1.6)
  }
  // license plate and bumper
  fill(ctx, rounded(47, 80, 26, 11, 1.5), [rgb(0xB9BEC3), rgb(0x8E9499)], 80, 91)
  fill(ctx, body((0, 97), [(20, 97, 34, 97, 41, 95), (42, 102, 40, 107, 37, 109)]), [rgb(0x08090A), rgb(0x1A1C1F)], 95, 110)
  stroke(ctx, line([(16, 92), (44, 94), (76, 94), (104, 92)]), rgb(0xFFFFFF, 0.16), 1)
}

image("car_lead") { car($0, [0xB4BABF, 0x7C838A, 0x4C5258], 0xE6EAED) }
image("car_glow") { ctx in  // light on the road around your car
  let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB)!, colors: [rgb(0xFFFFFF, 0.75), rgb(0xFFFFFF, 0.22), rgb(0xFFFFFF, 0)] as CFArray,
                     locations: [0, 0.45, 1])!
  ctx.drawRadialGradient(g, startCenter: CGPoint(x: 60, y: 60), startRadius: 0, endCenter: CGPoint(x: 60, y: 60), endRadius: 60, options: [])
}
