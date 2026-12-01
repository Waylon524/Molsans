import CoreGraphics
import Foundation

struct GlyphDrawing: Decodable {
    let commands: [[Double]]
    let width: Double
}

func lighten(_ filled: CGPath, name: String, by width: CGFloat) -> CGPath {
    let zero = ["zero", "uni2070", "uni2080"].contains(name)
    // Close tiny seams at sharp reversals before insetting the integer outline.
    let seal: CGFloat = ["V", "v", "w", "uni0394", "M.science"].contains(name) ? 3 : 0
    var parts = filled.componentsSeparated(using: .winding)
    if zero {
        // The ring is the widest component. Its floating slash needs a smaller inset.
        parts.sort { $0.boundingBoxOfPath.width > $1.boundingBoxOfPath.width }
    }
    let result = CGMutablePath()
    for (index, part) in parts.enumerated() {
        var base = part
        if seal > 0 {
            let edge = part.copy(strokingWithWidth: seal, lineCap: .round, lineJoin: .round, miterLimit: 2)
            base = part.union(edge, using: .winding).normalized(using: .winding)
        }
        let inset = width * (zero && index > 0 ? 0.58 : 1) + seal
        let rim = base.copy(strokingWithWidth: inset, lineCap: .round, lineJoin: .round, miterLimit: 2)
        result.addPath(base.subtracting(rim, using: .winding))
    }
    return result
}

let input = try JSONDecoder().decode([String: GlyphDrawing].self,
                                     from: FileHandle.standardInput.readDataToEndOfFile())
var result = [String: [[Double]]]()
for (name, drawing) in input {
    let source = CGMutablePath()
    for row in drawing.commands {
        func point(_ i: Int) -> CGPoint { CGPoint(x: row[i], y: row[i+1]) }
        switch Int(row[0]) {
        case 0: source.move(to: point(1))
        case 1: source.addLine(to: point(1))
        case 2: source.addQuadCurve(to: point(3), control: point(1))
        case 3: source.addCurve(to: point(5), control1: point(1), control2: point(3))
        default: source.closeSubpath()
        }
    }
    if source.isEmpty {
        result[name] = []
        continue
    }
    let filled = source.normalized(using: .winding)
    let adjusted: CGPath
    if drawing.width < 0 {
        adjusted = lighten(filled, name: name, by: -drawing.width)
    } else {
        let rim = filled.copy(strokingWithWidth: drawing.width, lineCap: .round, lineJoin: .round, miterLimit: 2)
        adjusted = filled.union(rim, using: .winding)
    }
    var outline = [[Double]]()
    adjusted.normalized(using: .winding).applyWithBlock { entry in
        let t = entry.pointee.type
        let count = t == .moveToPoint || t == .addLineToPoint ? 1 : t == .addQuadCurveToPoint ? 2 : t == .addCurveToPoint ? 3 : 0
        var row = [Double(t.rawValue)]
        for i in 0..<count { row += [entry.pointee.points[i].x, entry.pointee.points[i].y] }
        outline.append(row)
    }
    result[name] = outline
}
FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject: result))
