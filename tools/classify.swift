// Apple Vision runs locally. Pass relative thumbnail paths, one per line.
import Foundation
import Vision

while let path = readLine() {
    autoreleasepool {
        let request = VNClassifyImageRequest()
        do {
            try VNImageRequestHandler(url: URL(fileURLWithPath: path), options: [:]).perform([request])
            let labels = (request.results ?? []).filter { $0.confidence >= 0.10 }.prefix(10).map {
                $0.identifier.replacingOccurrences(of: "_", with: " ")
            }
            print(labels.joined(separator: "\t"))
        } catch {
            FileHandle.standardError.write(Data("Classification skipped for \(path)\n".utf8))
            print("")
        }
    }
}
