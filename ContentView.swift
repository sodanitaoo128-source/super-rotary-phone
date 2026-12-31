import SwiftUI
import UniformTypeIdentifiers

enum AppTab {
    case workflow, folder, history, settings
}

struct ContentView: View {
    @StateObject private var engine = UnityConverterEngine()
    @State private var selectedTab: AppTab = .workflow
    @State private var isDarkMode = true
    @State private var showFileImporter = false
    @State private var shareURL: URL? = nil

    private var accentColor: Color { Color(red: 0.486, green: 0.365, blue: 0.980) }
    private var bgColor: Color { isDarkMode ? Color(red: 0.043, green: 0.039, blue: 0.063) : Color(red: 0.957, green: 0.957, blue: 0.973) }
    private var cardColor: Color { isDarkMode ? Color(red: 0.082, green: 0.075, blue: 0.118) : Color.white }
    private var iconBg: Color { isDarkMode ? Color(red: 0.118, green: 0.106, blue: 0.180) : Color(red: 0.929, green: 0.918, blue: 0.973) }
    private var borderColor: Color { isDarkMode ? Color(red: 0.145, green: 0.133, blue: 0.212) : Color(red: 0.878, green: 0.863, blue: 0.922) }

    var body: some View {
        ZStack {
            bgColor.ignoresSafeArea()

            VStack(spacing: 20) {
                // Header
                HStack {
                    HStack(spacing: 12) {
                        ZStack {
                            RoundedRectangle(cornerRadius: 10)
                                .fill(iconBg)
                                .frame(width: 38, height: 38)
                            Image(systemName: "chevron.up")
                                .font(.system(size: 16, weight: .bold))
                                .foregroundColor(accentColor)
                        }
                        VStack(alignment: .leading, spacing: 2) {
                            Text("Aeon")
                                .font(.system(size: 18, weight: .bold))
                                .foregroundColor(isDarkMode ? .white : .black)
                            Text("● aeonoffline")
                                .font(.system(size: 12, weight: .medium))
                                .foregroundColor(.green)
                        }
                    }

                    Spacer()

                    HStack(spacing: 8) {
                        headerButton(icon: isDarkMode ? "sun.max.fill" : "moon.fill") {
                            isDarkMode.toggle()
                        }
                        headerButton(icon: "clock.arrow.circlepath") {
                            selectedTab = .history
                        }
                        headerButton(icon: "slider.horizontal.3") {
                            selectedTab = .settings
                        }
                    }
                }

                // Hero Card
                VStack(alignment: .leading, spacing: 10) {
                    HStack {
                        Text("UNITY BUNDLE CONVERTER")
                            .font(.system(size: 11, weight: .semibold))
                            .tracking(1)
                            .foregroundColor(.gray)
                        Spacer()
                        Text("ANDROID → iOS")
                            .font(.system(size: 11, weight: .bold))
                            .foregroundColor(accentColor)
                            .padding(.horizontal, 10)
                            .padding(.vertical, 4)
                            .background(accentColor.opacity(0.18))
                            .clipShape(Capsule())
                    }

                    Text(engine.statusTitle)
                        .font(.system(size: 24, weight: .bold))
                        .foregroundColor(isDarkMode ? .white : .black)

                    Text(engine.statusDesc)
                        .font(.system(size: 13))
                        .foregroundColor(.gray)
                        .lineLimit(3)

                    if let outURL = engine.latestOutputURL {
                        Button(action: { shareURL = outURL }) {
                            HStack {
                                Image(systemName: "square.and.arrow.up")
                                Text("Save / Share \(outURL.lastPathComponent)")
                                    .fontWeight(.semibold)
                            }
                            .font(.system(size: 13))
                            .foregroundColor(.white)
                            .padding(.horizontal, 14)
                            .padding(.vertical, 8)
                            .background(accentColor)
                            .cornerRadius(10)
                        }
                        .padding(.top, 4)
                    }
                }
                .padding(20)
                .background(cardColor)
                .cornerRadius(20)
                .overlay(RoundedRectangle(cornerRadius: 20).stroke(borderColor, lineWidth: 1))

                // 4 Action Buttons
                HStack(spacing: 12) {
                    navButton(title: "Import ZIP", icon: "doc.badge.plus", isActive: selectedTab == .workflow) {
                        selectedTab = .workflow
                        showFileImporter = true
                    }
                    navButton(title: "Folder", icon: "folder", isActive: selectedTab == .folder) {
                        selectedTab = .folder
                    }
                    navButton(title: "History", icon: "clock", isActive: selectedTab == .history) {
                        selectedTab = .history
                    }
                    navButton(title: "Settings", icon: "gearshape", isActive: selectedTab == .settings) {
                        selectedTab = .settings
                    }
                }

                // Dynamic Content Area
                ScrollView(showsIndicators: false) {
                    if selectedTab == .workflow {
                        workflowSection
                    } else if selectedTab == .folder || selectedTab == .history {
                        recordsSection(title: selectedTab == .folder ? "CONVERTED ARCHIVES" : "CONVERSION HISTORY")
                    } else {
                        settingsSection
                    }
                }

                // Main Bottom Button
                Button(action: { showFileImporter = true }) {
                    HStack(spacing: 14) {
                        Image(systemName: "arrow.down.doc.fill")
                            .font(.system(size: 22))
                        VStack(alignment: .leading, spacing: 2) {
                            Text(engine.isConverting ? "Converting..." : "Import ZIP or Bundle")
                                .font(.system(size: 15, weight: .bold))
                            Text("Outputs <Skin>_iOS.zip offline")
                                .font(.system(size: 12))
                                .opacity(0.85)
                        }
                        Spacer()
                    }
                    .foregroundColor(.white)
                    .padding(16)
                    .background(LinearGradient(colors: [accentColor, accentColor.opacity(0.8)], startPoint: .leading, endPoint: .trailing))
                    .cornerRadius(16)
                    .shadow(color: accentColor.opacity(0.35), radius: 12, y: 6)
                }
                .disabled(engine.isConverting)
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 12)
        }
        .fileImporter(
            isPresented: $showFileImporter,
            allowedContentTypes: [.zip, .data, .item],
            allowsMultipleSelection: false
        ) { result in
            if case .success(let urls) = result, let url = urls.first {
                engine.convertArchive(sourceURL: url)
            }
        }
        .sheet(item: Binding(
            get: { shareURL.map { ShareItem(url: $0) } },
            set: { shareURL = $0?.url }
        )) { item in
            ActivityView(activityItems: [item.url])
        }
    }

    private func headerButton(icon: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: icon)
                .font(.system(size: 14))
                .foregroundColor(isDarkMode ? .white : .black)
                .frame(width: 36, height: 36)
                .background(cardColor)
                .clipShape(Circle())
                .overlay(Circle().stroke(borderColor, lineWidth: 1))
        }
    }

    private func navButton(title: String, icon: String, isActive: Bool, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            VStack(spacing: 8) {
                ZStack {
                    Circle()
                        .fill(isActive ? accentColor : cardColor)
                        .frame(width: 52, height: 52)
                        .overlay(Circle().stroke(isActive ? Color.clear : borderColor, lineWidth: 1))
                    Image(systemName: icon)
                        .font(.system(size: 20))
                        .foregroundColor(isActive ? .white : (isDarkMode ? .white : .black))
                }
                Text(title)
                    .font(.system(size: 12, weight: .medium))
                    .foregroundColor(.gray)
            }
            .frame(maxWidth: .infinity)
        }
    }

    private var workflowSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("WORKFLOW")
                .font(.system(size: 11, weight: .semibold))
                .tracking(1)
                .foregroundColor(.gray)

            VStack(spacing: 18) {
                workflowStep(icon: "tray.and.arrow.down", title: "Select Android Skin ZIP", desc: "Pick from Files or iCloud Drive. Your original archive stays untouched.")
                workflowStep(icon: "arrow.triangle.2.circlepath", title: "Automatic iOS Rebuild", desc: "Remaps core iOS shader CABs and maps /android/ → /ios/.")
                workflowStep(icon: "shippingbox", title: "Export iOS ZIP", desc: "Packages com.mobile.legends into <SkinName>_iOS.zip ready for iOS.")
            }
            .padding(16)
            .background(cardColor)
            .cornerRadius(18)
            .overlay(RoundedRectangle(cornerRadius: 18).stroke(borderColor, lineWidth: 1))
        }
    }

    private func workflowStep(icon: String, title: String, desc: String) -> some View {
        HStack(alignment: .top, spacing: 14) {
            ZStack {
                RoundedRectangle(cornerRadius: 10)
                    .fill(iconBg)
                    .frame(width: 34, height: 34)
                Image(systemName: icon)
                    .font(.system(size: 15))
                    .foregroundColor(accentColor)
            }
            VStack(alignment: .leading, spacing: 4) {
                Text(title)
                    .font(.system(size: 14, weight: .semibold))
                    .foregroundColor(isDarkMode ? .white : .black)
                Text(desc)
                    .font(.system(size: 12))
                    .foregroundColor(.gray)
                    .fixedSize(horizontal: false, vertical: true)
            }
            Spacer()
        }
    }

    private func recordsSection(title: String) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(title)
                .font(.system(size: 11, weight: .semibold))
                .tracking(1)
                .foregroundColor(.gray)

            VStack(spacing: 14) {
                if engine.history.isEmpty {
                    Text("No converted files yet.")
                        .font(.system(size: 13))
                        .foregroundColor(.gray)
                        .frame(maxWidth: .infinity, alignment: .center)
                        .padding(.vertical, 12)
                } else {
                    ForEach(engine.history) { item in
                        HStack {
                            VStack(alignment: .leading, spacing: 3) {
                                Text(item.filename)
                                    .font(.system(size: 13, weight: .semibold))
                                    .foregroundColor(isDarkMode ? .white : .black)
                                Text(item.date.formatted(date: .abbreviated, time: .shortened))
                                    .font(.system(size: 11))
                                    .foregroundColor(.gray)
                            }
                            Spacer()
                            Button("Export") {
                                shareURL = URL(fileURLWithPath: item.outputPath)
                            }
                            .font(.system(size: 12, weight: .semibold))
                            .foregroundColor(accentColor)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 6)
                            .background(iconBg)
                            .cornerRadius(8)
                        }
                    }
                }
            }
            .padding(16)
            .background(cardColor)
            .cornerRadius(18)
            .overlay(RoundedRectangle(cornerRadius: 18).stroke(borderColor, lineWidth: 1))
        }
    }

    private var settingsSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("SETTINGS")
                .font(.system(size: 11, weight: .semibold))
                .tracking(1)
                .foregroundColor(.gray)

            VStack(spacing: 16) {
                Toggle("Patch UnityFS Platform Header", isOn: $engine.patchPlatformHeader)
                    .font(.system(size: 13, weight: .medium))
                    .foregroundColor(isDarkMode ? .white : .black)

                Toggle("Auto-Map /android/ → /ios/", isOn: $engine.autoMapIOS)
                    .font(.system(size: 13, weight: .medium))
                    .foregroundColor(isDarkMode ? .white : .black)

                Button(action: { engine.clearHistory() }) {
                    Text("Clear Conversion History")
                        .font(.system(size: 13, weight: .semibold))
                        .foregroundColor(.red)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 10)
                        .background(Color.red.opacity(0.15))
                        .cornerRadius(10)
                }
            }
            .padding(16)
            .background(cardColor)
            .cornerRadius(18)
            .overlay(RoundedRectangle(cornerRadius: 18).stroke(borderColor, lineWidth: 1))
        }
    }
}

struct ShareItem: Identifiable {
    let id = UUID()
    let url: URL
}

struct ActivityView: UIViewControllerRepresentable {
    let activityItems: [Any]
    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: activityItems, applicationActivities: nil)
    }
    func updateUIViewController(_ uiViewController: UIActivityViewController, context: Context) {}
}
