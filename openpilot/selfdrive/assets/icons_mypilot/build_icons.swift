// Draws MyPilot's icons. On a Mac, run from this folder: swift build_icons.swift
// Each icon is SVG paths on a 24 x 24 grid, split by "|". The first letter of a path is how it's drawn:
//   - line, = thick line, + fill, ~ faint fill, % half-lit fill, ^ faint line, x cut-out line, X wide cut-out line, o cut-out fill
import AppKit

let SCALE = 10.0  // px per grid unit

func C(_ x: Double, _ y: Double, _ r: Double) -> String { "M\(x - r) \(y)a\(r) \(r) 0 1 0 \(2 * r) 0a\(r) \(r) 0 1 0 \(-2 * r) 0z" }
func R(_ x: Double, _ y: Double, _ w: Double, _ h: Double, _ r: Double) -> String {
  "M\(x + r) \(y)h\(w - 2 * r)q\(r) 0 \(r) \(r)v\(h - 2 * r)q0 \(r) \(-r) \(r)h\(2 * r - w)q\(-r) 0 \(-r) \(-r)v\(2 * r - h)q0 \(-r) \(r) \(-r)z"
}
func both(_ p: String) -> String { "~\(p)|-\(p)" }

let car = "M6.3 4.8Q6.8 4 8 4h8q1.2 0 1.7.8L19.5 10.5 21 12v6h-1.5v2h-3v-2h-9v2h-3v-2H3v-6l1.5-1.5z"
let eye = "M2.5 12Q7 5.5 12 5.5T21.5 12Q17 18.5 12 18.5T2.5 12z"
let bookmark = "M6 3.500h12v17l-6-4.500-6 4.500z"
let warning = "+M12 2q1 0 1.600 1L23 19q1 2.500-1.500 2.500h-19Q0 21.500 1 19L10.400 3Q11 2 12 2z|xM12 9v5M12 17.700h.01"
let wheel = "-\(C(12, 12, 9))|-\(C(12, 12, 2.5))|-M3 11.500h6.500M14.500 11.500H21M12 14.500V21"
let driver = "+\(C(12, 7.5, 4.7))|+M3.500 21.500c0-5.500 3.500-8 8.500-8s8.500 2.500 8.500 8z"
let gpu = "-\(R(2.5, 6, 19, 11, 2))|-\(C(9, 11.5, 2.8))|-M15.500 9.500h2.500M15.500 13.500h2.500M6 17v3M11 17v3"
let info = "+\(C(12, 12, 10))|xM12 11.500v5.500M12 7.300h.01"
let device = "+\(R(2, 5, 20, 14, 3))|o\(C(12, 12, 4))|+\(C(12, 12, 2))"
let reset = "-M4 12a8 8 0 1 0 2.500-5.800M3.500 3v4.500H8|+\(C(12, 12, 1.9))"
let pair = "-M10 14a4.500 4.500 0 0 0 6.500 0l3-3a4.500 4.500 0 0 0-6.500-6.500L12 5.500M14 10a4.500 4.500 0 0 0-6.500 0l-3 3a4.500 4.500 0 0 0 6.500 6.500l1-1"
let enter = "M20 5v6a3 3 0 0 1-3 3H5M9 9.500 4.500 14 9 18.500"
let wifiArcs = ["M3 10a13 13 0 0 1 18 0", "M6.500 14a8 8 0 0 1 11 0"], wifiDot = C(12, 18.3, 1.7)
let cellBars = ["M4 19v-3", "M9.300 19v-6", "M14.600 19V9", "M20 19V5"]
func wifi(_ level: Int) -> String {
  "\(level > 0 ? "+" : "~")\(wifiDot)|\(level > 1 ? "-" : "^")\(wifiArcs[1])|\(level > 2 ? "-" : "^")\(wifiArcs[0])"
}
func cell(_ level: Int) -> String { cellBars.enumerated().map { ($0.offset < level ? "-" : "^") + $0.element }.joined(separator: "|") }

let white = 0xFFFFFF, green = 0x40DC78, orange = 0xFF9B3F, red = 0xFF3B4E

enum Crop {
  case tight  // to what is drawn
  case box(Double, Double, Double, Double)  // x, y, width, height
}
let round = Crop.box(1.7, 1.7, 20.6, 20.6)  // spins, so its center stays put
let road = "~M9 3h6l5 18H4z|-M9 3 4 21M15 3l5 18M12 6v2M12 11v2.500M12 17v3"

let icons: [(String, String, Int, Crop)] = [
  ("wheel_solid", "-\(C(12, 12, 9))|-\(C(12, 12, 8.4))|+M3.500 11Q12 8.500 20.500 11L20 13.200Q15.500 13.500 14 20.500h-4Q8.500 13.500 4 13.200z", white, round),
  ("wheel", wheel, white, round), ("wheel_green", wheel, green, round),
  // where dm_person.png has the head and shoulders, so the ring around it fits
  ("driver", driver, white, .box(-1.42, -5.17, 26.67, 26.67)),
  ("person", driver, white, .tight), ("driver_green", driver, green, .tight), ("driver_orange", driver, orange, .tight),
  ("car", "\(both(car))|-M5 11.500h14M7.500 14.800h1M15.500 14.800h1", white, .tight),
  // one road in three pieces, lit from far to near
  ("distance_1", road, white, .box(2, 2, 20, 20.0 / 3)), ("distance_2", road, white, .box(2, 2 + 20.0 / 3, 20, 20.0 / 3)),
  ("distance_3", road, white, .box(2, 2 + 40.0 / 3, 20, 20.0 / 3)),
  ("speed", "~M5 19a9.500 9.500 0 1 1 14 0z|-M5 19a9.500 9.500 0 1 1 14 0M12 14l4.500-5", white, .tight),
  ("turn_left", "~\(C(12, 12, 10))|+M11.500 6 5.500 12l6 6v-4h7v-4h-7z", white, .tight),
  ("blind_spot_left", "-\(R(13, 4, 7, 16, 3))|-M9 8a6 6 0 0 0 0 8M5.500 5.500a10 10 0 0 0 0 13", white, .tight),
  ("slowing", "+M9.500 3h5v9H20l-8 9.500L4 12h5.500z", white, .tight),
  ("bookmark", "\(both(bookmark))|-M12 7v5M9.500 9.500h5", white, .tight),
  ("bookmark_fill", "+\(bookmark)|-\(bookmark)|xM12 7v5M9.500 9.500h5", white, .tight),
  ("phone", "\(both(R(6.5, 2.5, 11, 19, 2.5)))|XM4 3l17 18|-M4 3l17 18", white, .tight),
  ("eye", "+\(eye)|o\(C(12, 12, 3.8))|+\(C(12, 12, 1.8))", white, .tight),
  ("gpu", gpu, white, .tight), ("gpu_green", gpu, green, .tight), ("gpu_orange", gpu, orange, .tight),

  ("look", "+\(C(4.5, 12, 3.4))|+\(C(12, 12, 3.4))|+\(C(19.5, 12, 3.4))", white, .tight),
  ("bell", "+M5 10a7 7 0 0 1 14 0v5l2 3.500H3L5 15z|+M9 20h6a3 3 0 0 1-6 0z", white, .tight),
  ("device", device, white, .tight),
  ("home", "+M12 2.500 1.500 12H5v9h5v-6h4v6h5v-9h3.500z", white, .tight),
  ("pin", "+M12 1.500a7.800 7.800 0 0 1 7.800 7.800c0 5.700-7.800 13.200-7.800 13.200S4.200 15 4.200 9.300A7.800 7.800 0 0 1 12 1.500z|o\(C(12, 9.3, 2.9))", white, .tight),
  ("work", "+\(R(2, 7, 20, 13.5, 2.5))|-M8.500 7V4.500h7V7|xM2 13h20", white, .tight),
  ("star", "+M12 2l3.100 6.500 7.100.9-5.200 4.900 1.300 7-6.300-3.400-6.300 3.400 1.300-7L1.800 9.400l7.100-.9z", white, .tight),
  ("stats", "+\(R(3.5, 12.5, 4, 8, 1.2))|+\(R(10, 7.5, 4, 13, 1.2))|+\(R(16.500, 3, 4, 17.500, 1.2))", white, .tight),
  ("recent", "-\(C(12, 12, 9))|-M12 7v5.500l3.500 2", white, .tight),
  ("search", "-\(C(10.5, 10.5, 6.8))|-M15.700 15.700 21 21", white, .tight),
  ("edit", "-M4 20l1-4.500L16.500 4l3.500 3.500L8.500 19zM14 6.500l3.500 3.500", white, .tight),
  ("more", "+\(C(5, 12, 2.4))|+\(C(12, 12, 2.4))|+\(C(19, 12, 2.4))|-\(R(1, 4, 22, 16, 5))", white, .tight),
  ("sleep", "+M20.500 14.500A9 9 0 1 1 9.500 3.500a7.200 7.200 0 0 0 11 11z", white, .tight),
  ("compass", "-\(C(12, 12, 9.5))|+M12 5l3.500 7h-7z|~M12 19l3.500-7h-7z", white, .tight),
  ("lead_distance", "\(both(R(6.5, 2.5, 11, 6.5, 2)))|-M12 21.500V12.500M9 15.300l3-3 3 3", white, .tight),
  ("side_cars", "+\(R(8.5, 10, 7, 11.5, 2.5))|\(both(R(1.5, 3, 5, 8.5, 1.8)))|\(both(R(17.5, 3, 5, 8.5, 1.8)))", white, .tight),
  ("model_border", "~\(R(1.5, 4.5, 21, 15, 4))|-\(R(1.5, 4.5, 21, 15, 4))|=M12 19.500H18.500q4 0 4-4V8.500q0-4-4-4", white, .tight),
  ("lane_change", "-M4 3v18M20 3v18|^M12 3v3.500M12 17.500v3.500|-M16 19q0-7-7.500-9.500M12 6.500 8 9.300l2.500 4", white, .tight),
  ("one_lane", "-M4 3v18M20 3v18M9.500 8.500 12.500 6v12", white, .tight),
  ("takeoff", "+M12 2.500 20 10.500h-5v4.500H9v-4.500H4z|+\(R(9, 17, 6, 2, 1))|~\(R(9, 20.5, 6, 2, 1))", white, .tight),
  ("traffic", "+\(R(7, 1.5, 10, 6, 2))|~\(R(7, 9, 10, 6, 2))|+\(R(7, 16.5, 10, 6, 2))", white, .tight),
  ("centering", "-M3.500 3v18M20.500 3v18|~\(R(9, 7, 6, 10, 2))|-\(R(9, 7, 6, 10, 2))", white, .tight),
  ("sounds", "+M3 9h4.500L13 4v16l-5.500-5H3z|-M16.500 8.500a5 5 0 0 1 0 7M19 5.500a9 9 0 0 1 0 13", white, .tight),
  ("lane", "-M7 3 3 21M17 3l4 18M12 4v3M12 10.500v3M12 17v3.500", white, .tight),
  ("traffic_light", "-\(R(6.5, 1.5, 11, 21, 4))|~\(C(12, 6.5, 2.1))|~\(C(12, 12, 2.1))|+\(C(12, 17.5, 2.3))", white, .tight),
  ("quiet", "+M5 10a7 7 0 0 1 14 0v5l2 3.500H3L5 15z|+M9 20h6a3 3 0 0 1-6 0z|XM4 3l17 18|-M4 3l17 18", white, .tight),
  ("document", "-M5 2.500h9l5 5v14H5zM8.500 11h7M8.500 15h7", white, .tight),
  ("tools", "-M4 6.500h8M18 6.500h2M4 12h2M12 12h8M4 17.500h8M18 17.500h2|-\(C(15, 6.5, 2.4))|-\(C(9, 12, 2.4))|-\(C(15, 17.5, 2.4))", white, .tight),
  ("key", "-\(C(7.5, 12, 4.5))|-M12 12h9.500v3.500M17.500 12v3", white, .tight),
  ("branch", "-\(C(6.5, 5, 2.3))|-\(C(6.5, 19, 2.3))|-\(C(17.5, 7.5, 2.3))|-M6.500 7.300v9.400M17.500 9.800q0 4-11 5", white, .tight),
  ("joystick", "-\(R(3, 15.5, 18, 6, 2))|-M12 15.500V8.500|+\(C(12, 5.5, 3.5))", white, .tight),
  ("roaming", "-\(C(12, 12, 9.5))|-M2.500 12h19M12 2.500q-4.500 4.500-4.500 9.500t4.500 9.500M12 2.500q4.500 4.500 4.500 9.500t-4.500 9.500", white, .tight),
  ("back", "-M15 4.500 7.500 12l7.500 7.500", white, .tight), ("next", "-M9 5l7 7-7 7", white, .tight),
  ("check", "+\(C(12, 12, 10))|xM7.500 12.500l3 3 6-6.500", white, .tight),
  ("close", "+\(C(12, 12, 10))|xM8.500 8.500l7 7M15.500 8.500l-7 7", white, .tight),
  ("question", "+\(C(12, 12, 10))|xM9 9.500a3 3 0 1 1 4.200 2.700Q12 12.800 12 14.300M12 17.300h.01", white, .tight),
  ("info", info, white, .tight), ("info_green", info, green, .tight),
  ("warning", warning, white, .tight), ("warning_orange", warning, orange, .tight), ("warning_red", warning, red, .tight),

  ("wifi_none", wifi(0), white, .tight), ("wifi_low", wifi(1), white, .tight), ("wifi_medium", wifi(2), white, .tight),
  ("wifi_full", wifi(3), white, .tight), ("wifi_off", "\(wifi(3))|XM4 3l17 18|-M4 3l17 18", white, .tight),
  ("cell_none", cell(0), white, .tight), ("cell_low", cell(1), white, .tight), ("cell_medium", cell(2), white, .tight),
  ("cell_high", cell(3), white, .tight), ("cell_full", cell(4), white, .tight), ("cell_green", cell(4), green, .tight),
  ("hotspot", "+\(C(12, 12, 2))|-M8 8a5.600 5.600 0 0 0 0 8M16 8a5.600 5.600 0 0 1 0 8M5 5a10 10 0 0 0 0 14M19 5a10 10 0 0 1 0 14", white, .tight),
  ("lock", "-\(R(5, 10.5, 14, 10, 2))|-M8 10.500v-3a4 4 0 0 1 8 0v3", white, .tight),
  ("trash", "-M6 6.500 7 20.500h10l1-14|-M4 6.500h16M9 6V3.500h6V6M10 10.500v6M14 10.500v6", white, .tight),

  ("restart", "-M20 12a8 8 0 1 1-2.500-5.800M20.500 3v4.500H16", white, .tight),
  ("power", "-M12 3v8M7 6a8 8 0 1 0 10 0", white, .tight),
  ("update", "-M12 3v12M7 10.500l5 5 5-5M4 20.500h16", white, .tight),
  ("up_to_date", "-\(C(12, 12, 9))|-M8 12.500l3 3 5.500-6", white, .tight),
  ("reset", reset, white, .tight), ("reset_red", reset, red, .tight),
  ("uninstall", "-M12 15V3M7 8l5-5 5 5M3 14v7h18v-7", white, .tight),
  ("camera", "-M3 7.500h4L8.500 5h7L17 7.500h4v12H3z|-\(C(12, 13, 3.5))", white, .tight),
  ("microphone", "-\(R(9, 3, 6, 11, 3))|-M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3.500M9 21.500h6", white, .tight),
  ("calibrate", "-\(C(12, 12, 7.5))|-M12 2v5M12 17v5M2 12h5M17 12h5", white, .tight),
  ("pair", pair, white, .tight), ("pair_green", pair, green, .tight),
  ("ssh", "+\(R(1.5, 3.5, 21, 17, 3))|xM6.500 9l3.500 3-3.500 3M12.500 15.500h5", white, .tight),
  ("usb", "-M12 21V4M9 6.500 12 3l3 3.500M12 17.500 7 14v-4M12 14l5-3V8|+\(C(7, 9, 1.7))|+M15.300 5h3.400v3.400h-3.400z", white, .tight),

  ("backspace", "+M8.500 4.500H20Q22 4.500 22 6.500v11q0 2-2 2H8.500L1.500 12z|xM11.500 9l6 6M17.500 9l-6 6", white, .tight),
  ("shift", "+M12 2.500 2 13h5.500v8h9v-8H22z", white, .tight), ("shift_off", "%M12 2.500 2 13h5.500v8h9v-8H22z", white, .tight),
  ("caps_lock", "+M12 1.500 2.500 11H8v5.500h8V11h5.500zM8 18.800h8V22H8z", white, .tight),
  ("enter", "-\(enter)", white, .tight), ("enter_off", "^\(enter)", white, .tight),
]

let widths: [Character: Double] = ["-": 2.1, "^": 2.1, "=": 4, "x": 2.1, "X": 5.6]

for (name, art, color, crop) in icons {
  let side = Int(32 * SCALE), offset = 6.0  // room around the grid
  let image = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: side, pixelsHigh: side, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                               isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: side * 4, bitsPerPixel: 32)!
  NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: image)
  for part in art.split(separator: "|") {
    let kind = part.first!, path = part.dropFirst()
    let style = widths[kind].map { "fill='none' stroke='#fff' stroke-width='\($0)' stroke-linecap='round' stroke-linejoin='round'" } ?? "fill='#fff'"
    let svg = "<svg xmlns='http://www.w3.org/2000/svg' width='\(side)' height='\(side)' viewBox='\(-offset) \(-offset) 32 32'><path d='\(path)' \(style)/></svg>"
    let layer = NSImage(data: svg.data(using: .utf8)!)!
    layer.draw(in: NSRect(x: 0, y: 0, width: side, height: side), from: .zero, operation: "xXo".contains(kind) ? .destinationOut : .sourceOver,
               fraction: "~^".contains(kind) ? 0.3 : kind == "%" ? 0.55 : 1)
  }
  NSGraphicsContext.current!.flushGraphics()

  let source = image.bitmapData!
  func alpha(_ x: Int, _ y: Int) -> UInt8 { source[y * image.bytesPerRow + x * 4 + 3] }
  var x0 = side, y0 = side, x1 = 0, y1 = 0
  switch crop {
  case .tight:
    for y in 0..<side { for x in 0..<side where alpha(x, y) > 8 { x0 = min(x0, x); x1 = max(x1, x + 1); y0 = min(y0, y); y1 = max(y1, y + 1) } }
  case let .box(x, y, w, h):
    (x0, y0) = (Int(((x + offset) * SCALE).rounded()), Int(((y + offset) * SCALE).rounded()))
    (x1, y1) = (x0 + Int((w * SCALE).rounded()), y0 + Int((h * SCALE).rounded()))
  }

  // the same color everywhere, even where it's see-through, so scaling adds no dark edges
  let out = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: x1 - x0, pixelsHigh: y1 - y0, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                             colorSpaceName: .deviceRGB, bitmapFormat: .alphaNonpremultiplied, bytesPerRow: (x1 - x0) * 4, bitsPerPixel: 32)!
  for y in y0..<y1 { for x in x0..<x1 {
    let p = out.bitmapData! + (y - y0) * out.bytesPerRow + (x - x0) * 4
    (p[0], p[1], p[2], p[3]) = (UInt8(color >> 16), UInt8(color >> 8 & 255), UInt8(color & 255), alpha(x, y))
  } }
  try! out.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "\(name).png"))
}
