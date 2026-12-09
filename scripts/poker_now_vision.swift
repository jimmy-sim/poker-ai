// Local, single-image observations for the manual Poker Now state reader.
// Uses macOS Vision and CoreGraphics; does not contact a game or network service.
import Foundation
import Vision
import ImageIO
import CoreGraphics

struct Token: Codable {
    let text: String
    let x: Double
    let y: Double // top-origin, normalized
    let w: Double
    let h: Double
}

struct CardCandidate: Codable {
    let region: String
    let x: Double
    let y: Double
    let w: Double
    let h: Double
    let rankReads: [String]
    let suitColor: String?
    let upperWidthRatio: Double?
    let darkened: Bool
}

struct Output: Codable {
    let width: Int
    let height: Int
    let tokens: [Token]
    let cards: [CardCandidate]
    let dealerMarkers: [[String: Double]]
}

func recognize(_ image: CGImage, level: VNRequestTextRecognitionLevel) throws -> [Token] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = level
    request.usesLanguageCorrection = false
    request.minimumTextHeight = 0.005
    try VNImageRequestHandler(cgImage: image).perform([request])
    return (request.results ?? []).compactMap { item in
        guard let value = item.topCandidates(1).first else { return nil }
        let box = item.boundingBox
        return Token(text: value.string, x: box.minX, y: 1 - box.maxY,
                     w: box.width, h: box.height)
    }
}

struct Box {
    var left: Int
    var top: Int
    var right: Int
    var bottom: Int
    var area: Int
    var width: Int { right - left + 1 }
    var height: Int { bottom - top + 1 }
}

func pixels(_ image: CGImage) -> [UInt8]? {
    let w = image.width, h = image.height
    var data = [UInt8](repeating: 0, count: w * h * 4)
    let color = CGColorSpaceCreateDeviceRGB()
    let info = CGImageAlphaInfo.premultipliedLast.rawValue
    guard let context = CGContext(data: &data, width: w, height: h, bitsPerComponent: 8,
                                  bytesPerRow: w * 4, space: color, bitmapInfo: info) else { return nil }
    context.draw(image, in: CGRect(x: 0, y: 0, width: w, height: h))
    return data
}

func whiteBoxes(_ data: [UInt8], width w: Int, height h: Int,
                region: (Int, Int, Int, Int), minimum: UInt8 = 235) -> [Box] {
    let (x0, y0, x1, y1) = region
    var seen = [UInt8](repeating: 0, count: w * h)
    var output: [Box] = []
    for y in y0..<y1 {
        for x in x0..<x1 {
            let start = y * w + x
            if seen[start] != 0 { continue }
            seen[start] = 1
            let pixel = start * 4
            if data[pixel] < minimum || data[pixel + 1] < minimum || data[pixel + 2] < minimum { continue }
            var queue = [start]
            var head = 0
            var box = Box(left: x, top: y, right: x, bottom: y, area: 0)
            while head < queue.count {
                let item = queue[head]; head += 1
                let px = item % w, py = item / w
                box.left = min(box.left, px); box.right = max(box.right, px)
                box.top = min(box.top, py); box.bottom = max(box.bottom, py)
                box.area += 1
                for next in [item - 1, item + 1, item - w, item + w] {
                    let nx = next % w, ny = next / w
                    if nx < x0 || nx >= x1 || ny < y0 || ny >= y1 || seen[next] != 0 { continue }
                    seen[next] = 1
                    let p = next * 4
                    if data[p] >= minimum && data[p + 1] >= minimum && data[p + 2] >= minimum { queue.append(next) }
                }
            }
            if box.area >= Int(Double(w * h) * 0.002) && box.height > 15 { output.append(box) }
        }
    }
    return output
}

func blueMarkers(_ data: [UInt8], width w: Int, height h: Int) -> [[String: Double]] {
    let x0 = Int(Double(w) * 0.18), x1 = Int(Double(w) * 0.70)
    let y0 = Int(Double(h) * 0.55), y1 = Int(Double(h) * 0.83)
    var seen = [UInt8](repeating: 0, count: w * h)
    var result: [[String: Double]] = []
    func blue(_ p: Int) -> Bool {
        let r = Int(data[p]), g = Int(data[p + 1]), b = Int(data[p + 2])
        return b > 125 && b > r * 14 / 10 && b > g * 12 / 10
    }
    for y in y0..<y1 {
        for x in x0..<x1 {
            let start = y * w + x
            if seen[start] != 0 { continue }
            seen[start] = 1
            if !blue(start * 4) { continue }
            var queue = [start], head = 0
            var box = Box(left: x, top: y, right: x, bottom: y, area: 0)
            while head < queue.count {
                let item = queue[head]; head += 1
                let px = item % w, py = item / w
                box.left = min(box.left, px); box.right = max(box.right, px)
                box.top = min(box.top, py); box.bottom = max(box.bottom, py)
                box.area += 1
                for next in [item - 1, item + 1, item - w, item + w] {
                    let nx = next % w, ny = next / w
                    if nx < x0 || nx >= x1 || ny < y0 || ny >= y1 || seen[next] != 0 { continue }
                    seen[next] = 1
                    if blue(next * 4) { queue.append(next) }
                }
            }
            let minArea = max(8, Int(Double(w * h) * 0.00002))
            if box.area >= minArea && box.width < Int(Double(w) * 0.035)
                && box.height < Int(Double(h) * 0.055) {
                result.append(["x": Double(box.left + box.right) / Double(2 * w),
                               "y": Double(box.top + box.bottom) / Double(2 * h),
                               "area": Double(box.area)])
            }
        }
    }
    return result
}

func suitFeatures(_ data: [UInt8], width w: Int, box: Box) -> (String?, Double?) {
    let left = box.left + Int(Double(box.width) * 0.14)
    let right = box.left + Int(Double(box.width) * 0.90)
    let top = box.top + Int(Double(box.height) * 0.47)
    let bottom = box.top + Int(Double(box.height) * 0.91)
    var reds: [(Int, Int)] = [], darks: [(Int, Int)] = []
    for y in top..<bottom {
        for x in left..<right {
            let p = (y * w + x) * 4
            let r = Int(data[p]), g = Int(data[p + 1]), b = Int(data[p + 2])
            if r > 50 && r > g * 13 / 10 && r > b * 13 / 10 { reds.append((x, y)) }
            if r < 60 && g < 60 && b < 60 { darks.append((x, y)) }
        }
    }
    let points = reds.count > darks.count ? reds : darks
    let color: String? = points.count > (right - left) * (bottom - top) / 18
        ? (reds.count > darks.count ? "red" : "black") : nil
    guard color != nil, let minY = points.map({ $0.1 }).min(),
          let maxY = points.map({ $0.1 }).max(), maxY > minY else { return (nil, nil) }
    func spread(_ y: Int) -> Int {
        let row = points.filter { abs($0.1 - y) <= max(1, (maxY - minY) / 20) }.map { $0.0 }
        guard let lo = row.min(), let hi = row.max() else { return 0 }
        return hi - lo + 1
    }
    let upper = spread(minY + (maxY - minY) / 5)
    let middle = spread(minY + (maxY - minY) / 2)
    return (color, middle > 0 ? Double(upper) / Double(middle) : nil)
}

func cardCandidate(_ image: CGImage, _ data: [UInt8], box: Box, region: String,
                   darkened: Bool = false) -> CardCandidate {
    let rankRect = CGRect(x: box.left + box.width / 12, y: box.top + box.height / 14,
                          width: box.width * 5 / 9, height: box.height * 5 / 9)
    var rankReads: [String] = []
    if let crop = image.cropping(to: rankRect) {
        for level: VNRequestTextRecognitionLevel in [.accurate, .fast] {
            if let found = try? recognize(crop, level: level) { rankReads += found.map { $0.text } }
        }
    }
    let (color, ratio) = suitFeatures(data, width: image.width, box: box)
    let sample = ((box.top + box.height / 4) * image.width
                  + box.left + box.width * 4 / 5) * 4
    let muted = region == "visible_hole" && data[sample] < 165
        && data[sample + 1] < 165 && data[sample + 2] < 165
    return CardCandidate(region: region, x: Double(box.left) / Double(image.width),
                         y: Double(box.top) / Double(image.height),
                         w: Double(box.width) / Double(image.width),
                         h: Double(box.height) / Double(image.height),
                         rankReads: rankReads, suitColor: color,
                         upperWidthRatio: ratio, darkened: darkened || muted)
}

guard CommandLine.arguments.count == 2 else { fputs("usage: poker_now_vision IMAGE\n", stderr); exit(2) }
let url = URL(fileURLWithPath: CommandLine.arguments[1])
guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
      let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
      let bitmap = pixels(image) else { fputs("cannot read image\n", stderr); exit(3) }
do {
    let tokens = try recognize(image, level: .accurate)
    let w = image.width, h = image.height
    let pot = tokens.filter { $0.text.range(of: #"^\d{1,6}$"#, options: .regularExpression) != nil
        && $0.x > 0.40 && $0.x < 0.55 && $0.y > 0.20 && $0.y < 0.50 }
        .max { $0.h < $1.h }
    let boardTop = Int(Double(h) * min(0.6, max(0.2, (pot?.y ?? 0.30) + 0.045)))
    let board = whiteBoxes(bitmap, width: w, height: h,
                           region: (Int(Double(w) * 0.24), boardTop,
                                    Int(Double(w) * 0.60), min(h, boardTop + Int(Double(h) * 0.25))))
        .filter { Double($0.width) / Double($0.height) > 0.50
            && Double($0.width) / Double($0.height) < 1.15 }
        .sorted { $0.left < $1.left }
        .map { cardCandidate(image, bitmap, box: $0, region: "board") }
    let holeRegion = (Int(Double(w) * 0.44), Int(Double(h) * 0.66),
                      Int(Double(w) * 0.70), Int(Double(h) * 0.91))
    let brightHoleGroups = whiteBoxes(bitmap, width: w, height: h, region: holeRegion)
    let allHoleGroups = brightHoleGroups.isEmpty
        ? whiteBoxes(bitmap, width: w, height: h, region: holeRegion, minimum: 75)
        : brightHoleGroups
    let holeGroups = allHoleGroups
        .filter { Double($0.width) / Double($0.height) > 0.40
            && Double($0.width) / Double($0.height) < 2.2 }
        .sorted { $0.left < $1.left }
    let holeCards = holeGroups.flatMap { group -> [CardCandidate] in
        if Double(group.width) / Double(group.height) <= 1.05 {
            return [cardCandidate(image, bitmap, box: group, region: "visible_hole",
                                  darkened: brightHoleGroups.isEmpty)]
        }
        let left = Box(left: group.left, top: group.top,
                       right: group.left + Int(Double(group.width) * 0.57),
                       bottom: group.bottom, area: group.area / 2)
        let right = Box(left: group.left + Int(Double(group.width) * 0.43),
                        top: group.top, right: group.right, bottom: group.bottom,
                        area: group.area / 2)
        return [cardCandidate(image, bitmap, box: left, region: "visible_hole",
                              darkened: brightHoleGroups.isEmpty),
                cardCandidate(image, bitmap, box: right, region: "visible_hole",
                              darkened: brightHoleGroups.isEmpty)]
    }
    let output = Output(width: w, height: h, tokens: tokens, cards: board + holeCards,
                        dealerMarkers: blueMarkers(bitmap, width: w, height: h))
    let encoded = try JSONEncoder().encode(output)
    FileHandle.standardOutput.write(encoded)
} catch {
    fputs("local Vision processing failed: \(error)\n", stderr)
    exit(4)
}
