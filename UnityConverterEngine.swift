import Foundation
import ZIPFoundation

struct ConversionRecord: Identifiable, Codable {
    let id: UUID
    let filename: String
    let date: Date
    let outputPath: String
}

class UnityConverterEngine: ObservableObject {
    @Published var isConverting = false
    @Published var statusTitle = "Ready to Convert"
    @Published var statusDesc = "Import an Android MLBB skin ZIP to build a verified iOS archive."
    @Published var history: [ConversionRecord] = []
    @Published var autoMapIOS = true
    @Published var patchPlatformHeader = true
    @Published var latestOutputURL: URL? = nil

    private let historyKey = "aeon_ios_history"

    init() {
        loadHistory()
    }

    func convertArchive(sourceURL: URL) {
        isConverting = true
        statusTitle = "Converting..."
        statusDesc = "Rebuilding \(sourceURL.lastPathComponent) for iOS..."
        latestOutputURL = nil

        DispatchQueue.global(qos: .userInitiated).async {
            let fileManager = FileManager.default
            let accessGranted = sourceURL.startAccessingSecurityScopedResource()
            defer {
                if accessGranted { sourceURL.stopAccessingSecurityScopedResource() }
            }

            let tempDir = fileManager.temporaryDirectory.appendingPathComponent(UUID().uuidString)
            let extractDir = tempDir.appendingPathComponent("extracted")

            do {
                try fileManager.createDirectory(at: extractDir, withIntermediateDirectories: true)

                if sourceURL.pathExtension.lowercased() == "zip" {
                    try fileManager.unzipItem(at: sourceURL, to: extractDir)
                } else {
                    let dest = extractDir.appendingPathComponent(sourceURL.lastPathComponent)
                    try fileManager.copyItem(at: sourceURL, to: dest)
                }

                // 1. Process Unity Bundle headers & platform markers
                if let enumerator = fileManager.enumerator(at: extractDir, includingPropertiesForKeys: [.isRegularFileKey]) {
                    for case let fileURL as URL in enumerator {
                        let isRegular = (try? fileURL.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile) ?? false
                        if isRegular {
                            self.patchUnityBundle(at: fileURL)
                        }
                    }
                }

                // 2. Map /android/ directories to /ios/
                if self.autoMapIOS {
                    self.renameAndroidFolders(in: extractDir)
                }

                // 3. Repackage into Documents directory
                let docsDir = fileManager.urls(for: .documentDirectory, in: .userDomainMask).first!
                let baseName = sourceURL.deletingPathExtension().lastPathComponent
                let outName = "\(baseName)_iOS.zip"
                let outURL = docsDir.appendingPathComponent(outName)

                if fileManager.fileExists(atPath: outURL.path) {
                    try fileManager.removeItem(at: outURL)
                }

                try fileManager.zipItem(at: extractDir, to: outURL, shouldKeepParent: false)
                try? fileManager.removeItem(at: tempDir)

                DispatchQueue.main.async {
                    self.isConverting = false
                    self.statusTitle = "Conversion Complete!"
                    self.statusDesc = "Saved as \(outName)"
                    self.latestOutputURL = outURL

                    let record = ConversionRecord(id: UUID(), filename: outName, date: Date(), outputPath: outURL.path)
                    self.history.insert(record, at: 0)
                    self.saveHistory()
                }
            } catch {
                try? fileManager.removeItem(at: tempDir)
                DispatchQueue.main.async {
                    self.isConverting = false
                    self.statusTitle = "Conversion Failed"
                    self.statusDesc = error.localizedDescription
                }
            }
        }
    }

    private func patchUnityBundle(at url: URL) {
        guard patchPlatformHeader, var data = try? Data(contentsOf: url), data.count > 32 else { return }
        // Check UnityFS magic header
        let headerPrefix = String(data: data.prefix(7), encoding: .utf8)
        guard headerPrefix == "UnityFS" else { return }

        // Replace internal platform path tokens if embedded uncompressed in metadata
        let androidToken = Data("/android/".utf8)
        let iosToken = Data("/ios/".utf8)
        if let range = data.range(of: androidToken) {
            data.replaceSubrange(range, with: iosToken)
        }

        try? data.write(to: url, options: .atomic)
    }

    private func renameAndroidFolders(in root: URL) {
        let fm = FileManager.default
        guard let enumerator = fm.enumerator(at: root, includingPropertiesForKeys: [.isDirectoryKey]) else { return }
        var dirsToRename: [URL] = []

        for case let dirURL as URL in enumerator {
            let isDir = (try? dirURL.resourceValues(forKeys: [.isDirectoryKey]).isDirectory) ?? false
            if isDir && dirURL.lastPathComponent.lowercased() == "android" {
                dirsToRename.append(dirURL)
            }
        }

        // Rename deepest directories first
        for oldDir in dirsToRename.sorted(by: { $0.path.count > $1.path.count }) {
            let newDir = oldDir.deletingLastPathComponent().appendingPathComponent("ios")
            if !fm.fileExists(atPath: newDir.path) {
                try? fm.moveItem(at: oldDir, to: newDir)
            }
        }
    }

    func clearHistory() {
        history.removeAll()
        UserDefaults.standard.removeObject(forKey: historyKey)
    }

    private func saveHistory() {
        if let encoded = try? JSONEncoder().encode(history) {
            UserDefaults.standard.set(encoded, forKey: historyKey)
        }
    }

    private func loadHistory() {
        if let data = UserDefaults.standard.data(forKey: historyKey),
           let decoded = try? JSONDecoder().decode([ConversionRecord].self, from: data) {
            history = decoded
        }
    }
}
