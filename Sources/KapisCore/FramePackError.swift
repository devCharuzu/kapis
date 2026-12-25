import Foundation

/// Written for artists: each message names the file or setting, and says what to change.
public enum FramePackError: LocalizedError, Equatable {
    case noManifest
    case badManifest(String)
    case newerFormat(Int)
    case badSetting(String, String)
    case missingFile(String)
    case outsideFolder(String)
    case tooLarge(String)
    case notPNG(String)
    case badImageSize(String, String)
    case badOverlay(String, String)
    case idTaken(String)

    public var errorDescription: String? {
        switch self {
        case .noManifest:
            return "This folder has no frame.json file."
        case .badManifest(let detail):
            return "frame.json could not be read. \(detail)"
        case .newerFormat(let format):
            return "This frame uses format \(format). This version of kapis reads format 1."
        case .badSetting(let key, let detail):
            return "In frame.json, “\(key)” \(detail)"
        case .missingFile(let name):
            return "The picture “\(name)” is missing from the folder."
        case .outsideFolder(let name):
            return "“\(name)” points outside the frame folder. Keep every picture inside it."
        case .tooLarge(let name):
            return "“\(name)” is larger than 5 MB."
        case .notPNG(let name):
            return "“\(name)” is not a PNG picture."
        case .badImageSize(let name, let detail):
            return "“\(name)” is the wrong size. \(detail)"
        case .badOverlay(let name, let detail):
            return "The overlay “\(name)” \(detail)"
        case .idTaken(let id):
            return "The id “\(id)” belongs to a frame that comes with kapis. Choose a different id."
        }
    }
}
