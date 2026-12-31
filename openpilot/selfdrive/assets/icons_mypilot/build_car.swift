// Draws the light on Vibepilot's drawn road. Your car, car_rear.png, is cut out of a photo. build_brake_lights.py lights its brake lights.
// build_road.py makes the rest.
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

image("car_glow") { ctx in  // light on the road around your car
  let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB)!, colors: [rgb(0xFFFFFF, 0.75), rgb(0xFFFFFF, 0.22), rgb(0xFFFFFF, 0)] as CFArray,
                     locations: [0, 0.45, 1])!
  ctx.drawRadialGradient(g, startCenter: CGPoint(x: 60, y: 60), startRadius: 0, endCenter: CGPoint(x: 60, y: 60), endRadius: 60, options: [])
}
