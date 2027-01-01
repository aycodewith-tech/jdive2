// JdiveBar.swift — the native macOS companion for Jdive v2
//
// Why: the web notch (platforms/macos/notch.py) is a borderless WKWebView, so
// its "glass" is faked with a CSS blur and its icons are SVG.  This helper is
// the real thing — an NSPanel with NSVisualEffectView vibrancy and SF Symbols
// — and it talks to the SAME local server, so nothing about the app changes:
//
//     GET  http://127.0.0.1:<port>/api/status    every 500 ms (the notch block)
//     POST http://127.0.0.1:<port>/api/stop      the Hard Stop button
//     POST http://127.0.0.1:<port>/api/run       Send (voice transcript)
//
// Build:   ./native/build_bar.sh          → native/JdiveBar
// Run:     ./native/JdiveBar --port 8792
//
// States:  pill 260x36 · panel 480x470 · voice 500x340  (same as the spec)
//
// The panel is .nonactivatingPanel so it never steals focus from what you are
// doing; it floats above the menu bar at .popUpMenu level like the web notch.

import AppKit
import SwiftUI
import Foundation

// ─────────────────────────────────────────────────────────────────────────────
// model
// ─────────────────────────────────────────────────────────────────────────────
struct Step: Decodable, Identifiable {
    let i: Int
    let total: Int
    let desc: String
    let state: String
    var id: String { "\(i)-\(desc)" }
}

struct Tokens: Decodable {
    var burn: Int = 0
    var total: Int = 0
    var cost: Double = 0
    var calls: Int = 0
    var session: Int = 0
    var model: String = ""
}

struct Voice: Decodable {
    var state: String = "idle"
    var recording: Bool = false
    var partial: String = ""
    var last: String = ""
    var lang: String = "en-US"
    var key: String = ""
}

struct Notch: Decodable {
    var running: Bool = false
    var strict: Bool = false
    var model: String = ""
    var title: String = ""
    var steps: [Step] = []
    var tokens: Tokens = Tokens()
    var voice: Voice = Voice()
}

struct Status: Decodable {
    var profile: String = ""
    var notch: Notch = Notch()
}

final class JdiveAPI: ObservableObject {
    @Published var status = Status()
    @Published var online = false
    @Published var lastError = ""

    var port: Int = Int(ProcessInfo.processInfo.environment["JDIVE_PORT"] ?? "8792") ?? 8792
    private var timer: Timer?
    private var busy = false

    func start() {
        poll()
        timer = Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { _ in self.poll() }
    }

    private func url(_ path: String) -> URL? {
        URL(string: "http://127.0.0.1:\(port)\(path)")
    }

    func poll() {
        if busy { return }
        busy = true
        guard let u = url("/api/status") else { busy = false; return }
        var req = URLRequest(url: u)
        req.timeoutInterval = 2
        URLSession.shared.dataTask(with: req) { data, _, err in
            defer { self.busy = false }
            guard let data = data, let s = try? JSONDecoder().decode(Status.self, from: data) else {
                DispatchQueue.main.async {
                    self.online = false
                    self.lastError = err?.localizedDescription ?? "no response"
                }
                return
            }
            DispatchQueue.main.async {
                self.status = s
                self.online = true
                self.lastError = ""
            }
        }.resume()
    }

    func post(_ path: String, _ body: [String: Any] = [:]) {
        guard let u = url(path) else { return }
        var req = URLRequest(url: u)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try? JSONSerialization.data(withJSONObject: body)
        URLSession.shared.dataTask(with: req) { _, _, _ in }.resume()
    }

    func hardStop() {
        post("/api/stop")
        DispatchQueue.main.async { self.status.notch.running = false }
    }

    func newChat() { post("/api/sessions/new", ["title": ""]) }

    func send(_ text: String) {
        let t = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !t.isEmpty else { return }
        post("/api/run", ["input": t, "agent": ""])
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// views
// ─────────────────────────────────────────────────────────────────────────────
enum BarState { case pill, panel, voice }

func short(_ n: Int) -> String {
    if n >= 1_000_000 { return String(format: "%.1fM", Double(n) / 1e6) }
    if n >= 1_000 { return String(format: "%.1fK", Double(n) / 1e3) }
    return "\(n)"
}

struct Waveform: View {
    var active: Bool
    var body: some View {
        HStack(spacing: 3) {
            ForEach(0..<44, id: \.self) { i in
                Capsule()
                    .fill(Color.accentColor)
                    .frame(width: 3, height: active ? CGFloat(10 + (i * 37 % 58)) : 8)
                    .opacity(active ? 0.9 : 0.35)
                    .animation(active ? .easeInOut(duration: 0.55).repeatForever(autoreverses: true)
                                      : .default, value: active)
            }
        }
    }
}

struct PillView: View {
    @ObservedObject var api: JdiveAPI
    var body: some View {
        HStack(spacing: 8) {
            Circle().fill(orb).frame(width: 14, height: 14)
                .shadow(color: orb.opacity(0.7), radius: 5)
            Text("Jdive").font(.system(size: 12.5, weight: .semibold))
            Text("\(short(api.status.notch.tokens.burn))/m")
                .font(.system(size: 10.5)).foregroundStyle(.secondary)
            Spacer(minLength: 4)
            Image(systemName: api.status.notch.voice.recording ? "mic.fill" : "dot.radiowaves.left.and.right")
                .font(.system(size: 11)).foregroundStyle(.secondary)
            Circle()
                .fill(api.status.notch.running ? Color.accentColor
                      : (api.online ? Color.green : Color.red))
                .frame(width: 6, height: 6)
        }
        .padding(.horizontal, 12)
        .frame(width: 260, height: 36)
    }
    var orb: Color {
        if !api.online { return .red }
        if api.status.notch.running { return .accentColor }
        return .accentColor
    }
}

struct PanelView: View {
    @ObservedObject var api: JdiveAPI
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            // header
            HStack(alignment: .firstTextBaseline) {
                Text(api.status.notch.title.isEmpty ? "Jdive" : api.status.notch.title)
                    .font(.system(size: 15, weight: .semibold))
                if api.status.notch.strict {
                    Label("STRICT", systemImage: "bolt.fill")
                        .font(.system(size: 9.5, weight: .bold))
                        .padding(.horizontal, 5).padding(.vertical, 2)
                        .background(Color.orange.opacity(0.22), in: RoundedRectangle(cornerRadius: 5))
                        .foregroundStyle(.orange)
                }
                Spacer()
                Button { NSApp.terminate(nil) } label: { Image(systemName: "power") }
                    .buttonStyle(.borderless)
            }
            Text(subtitle).font(.system(size: 10.5)).foregroundStyle(.secondary)
                .padding(.top, 2)

            Divider().padding(.vertical, 8)

            // activity
            Text("ACTIVITY").font(.system(size: 9.5, weight: .bold))
                .tracking(0.7).foregroundStyle(.secondary)
            ScrollView {
                VStack(alignment: .leading, spacing: 5) {
                    if api.status.notch.steps.isEmpty {
                        Text("Nothing running. Ask Jdive something and the steps appear here.")
                            .font(.system(size: 11.5)).foregroundStyle(.secondary)
                            .padding(.top, 8)
                    }
                    ForEach(api.status.notch.steps) { s in
                        HStack(alignment: .top, spacing: 7) {
                            Image(systemName: icon(for: s.state))
                                .font(.system(size: 11))
                                .foregroundStyle(color(for: s.state))
                            Text("[\(s.i)/\(s.total)]").font(.system(size: 11, design: .monospaced))
                                .foregroundStyle(.secondary)
                            Text(s.desc).font(.system(size: 11.5)).lineLimit(1)
                        }
                    }
                }.frame(maxWidth: .infinity, alignment: .leading)
            }.frame(maxHeight: 150)

            Divider().padding(.vertical, 8)

            // tokens
            HStack(alignment: .firstTextBaseline, spacing: 6) {
                Text(short(api.status.notch.tokens.burn))
                    .font(.system(size: 15, weight: .bold, design: .monospaced))
                Text("tok / min").font(.system(size: 11)).foregroundStyle(.secondary)
                Spacer()
                Text("\(short(api.status.notch.tokens.total)) this run")
                    .font(.system(size: 11)).foregroundStyle(.secondary)
            }
            Text(String(format: "$%.4f · %d calls · %@ in this session",
                        api.status.notch.tokens.cost,
                        api.status.notch.tokens.calls,
                        short(api.status.notch.tokens.session)))
                .font(.system(size: 10.5)).foregroundStyle(.secondary).padding(.top, 2)
            ProgressView(value: min(1.0, Double(api.status.notch.tokens.burn) / 8000.0))
                .progressViewStyle(.linear).tint(.accentColor).padding(.top, 4)

            Spacer(minLength: 6)

            // footer
            HStack(spacing: 6) {
                footButton("stop.fill", "Hard Stop", .red, disabled: !api.status.notch.running) {
                    api.hardStop()
                }
                footButton("mic.fill", "Voice", .primary, disabled: false) { }
                footButton("arrow.up.right.square", "Open", .primary, disabled: false) {
                    NSWorkspace.shared.open(URL(string: "http://127.0.0.1:\(api.port)/")!)
                }
                footButton("plus", "New", .primary, disabled: false) { api.newChat() }
            }
        }
        .padding(.horizontal, 16).padding(.top, 10).padding(.bottom, 12)
        .frame(width: 480, height: 470, alignment: .top)
    }

    var subtitle: String {
        var bits = [api.status.notch.model.isEmpty ? "no model set" : api.status.notch.model]
        if !api.status.profile.isEmpty { bits.append("profile · \(api.status.profile)") }
        bits.append(api.status.notch.running ? "running" : (api.online ? "idle" : "server offline"))
        return bits.joined(separator: " · ")
    }

    func icon(for s: String) -> String {
        switch s {
        case "ok": return "checkmark.circle.fill"
        case "fail": return "xmark.circle.fill"
        case "running": return "arrowtriangle.right.circle.fill"
        default: return "circle"
        }
    }
    func color(for s: String) -> Color {
        switch s {
        case "ok": return .green
        case "fail": return .red
        case "running": return .accentColor
        default: return .secondary
        }
    }

    func footButton(_ symbol: String, _ title: String, _ tint: Color,
                    disabled: Bool, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            VStack(spacing: 3) {
                Image(systemName: symbol).font(.system(size: 13))
                Text(title).font(.system(size: 10, weight: .semibold))
            }
            .frame(maxWidth: .infinity, minHeight: 44)
            .background(Color.primary.opacity(0.06), in: RoundedRectangle(cornerRadius: 12))
        }
        .buttonStyle(.plain)
        .foregroundStyle(disabled ? AnyShapeStyle(Color.secondary)
                         : AnyShapeStyle(tint == .primary ? Color.primary : tint))
        .disabled(disabled)
    }
}

struct VoiceView: View {
    @ObservedObject var api: JdiveAPI
    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 7) {
                Circle().fill(Color.green).frame(width: 8, height: 8)
                    .shadow(color: .green, radius: 4)
                Text(api.status.notch.voice.recording ? "LISTENING" : "READY")
                    .font(.system(size: 11.5, weight: .bold)).tracking(0.7)
                Spacer()
                Text(api.status.notch.voice.lang.uppercased())
                    .font(.system(size: 10.5)).foregroundStyle(.secondary)
            }
            Waveform(active: api.status.notch.voice.recording)
                .frame(maxWidth: .infinity, minHeight: 70)
            Divider()
            ScrollView {
                Text(transcript)
                    .font(.system(size: 13.5))
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            Text("Hold your push-to-talk key anywhere · release to send")
                .font(.system(size: 10.5)).foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, alignment: .center)
            HStack(spacing: 8) {
                Button("Cancel") { }
                Button("Re-record") { }
                Button { api.send(transcript) } label: {
                    Label("Send", systemImage: "arrow.up").frame(maxWidth: .infinity)
                }
                .buttonStyle(.borderedProminent)
            }
            .controlSize(.large)
            .frame(height: 44)
        }
        .padding(.horizontal, 18).padding(.top, 10).padding(.bottom, 14)
        .frame(width: 500, height: 340, alignment: .top)
    }
    var transcript: String {
        let v = api.status.notch.voice
        let t = v.partial.isEmpty ? v.last : v.partial
        return t.isEmpty ? "listening…" : t
    }
}

struct RootView: View {
    @ObservedObject var api: JdiveAPI
    @Binding var state: BarState
    var body: some View {
        Group {
            switch state {
            case .pill: PillView(api: api)
            case .panel: PanelView(api: api)
            case .voice: VoiceView(api: api)
            }
        }
        .background(VisualEffect())
        .clipShape(RoundedCorner(radius: state == .pill ? 18 : 24, corners: [.bottomLeft, .bottomRight]))
        .overlay(
            RoundedCorner(radius: state == .pill ? 18 : 24, corners: [.bottomLeft, .bottomRight])
                .stroke(Color.white.opacity(0.10), lineWidth: 1)
        )
        .preferredColorScheme(.dark)
        .onTapGesture {
            if state == .pill { state = .panel }
        }
    }
}

// ── real vibrancy (this is what the web shell can only fake) ────────────────
struct VisualEffect: NSViewRepresentable {
    func makeNSView(context: Context) -> NSVisualEffectView {
        let v = NSVisualEffectView()
        v.material = .hudWindow
        v.blendingMode = .behindWindow
        v.state = .active
        return v
    }
    func updateNSView(_ v: NSVisualEffectView, context: Context) {}
}

struct RoundedCorner: Shape {
    var radius: CGFloat = 20
    var corners: CACornerMask = [.layerMinXMaxYCorner, .layerMaxXMaxYCorner]
    func path(in rect: CGRect) -> Path {
        var p = Path()
        let r = radius
        let bl = corners.contains(.layerMinXMaxYCorner)
        let br = corners.contains(.layerMaxXMaxYCorner)
        p.move(to: CGPoint(x: rect.minX, y: rect.minY))
        p.addLine(to: CGPoint(x: rect.maxX, y: rect.minY))
        if br {
            p.addLine(to: CGPoint(x: rect.maxX, y: rect.maxY - r))
            p.addQuadCurve(to: CGPoint(x: rect.maxX - r, y: rect.maxY),
                           control: CGPoint(x: rect.maxX, y: rect.maxY))
        } else { p.addLine(to: CGPoint(x: rect.maxX, y: rect.maxY)) }
        if bl {
            p.addLine(to: CGPoint(x: rect.minX + r, y: rect.maxY))
            p.addQuadCurve(to: CGPoint(x: rect.minX, y: rect.maxY - r),
                           control: CGPoint(x: rect.minX, y: rect.maxY))
        } else { p.addLine(to: CGPoint(x: rect.minX, y: rect.maxY)) }
        p.closeSubpath()
        return p
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// the panel
// ─────────────────────────────────────────────────────────────────────────────
final class BarPanel: NSPanel {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { false }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    let api = JdiveAPI()
    var panel: BarPanel!
    var state: BarState = .pill

    func size(_ s: BarState) -> CGSize {
        switch s {
        case .pill: return CGSize(width: 260, height: 36)
        case .panel: return CGSize(width: 480, height: 470)
        case .voice: return CGSize(width: 500, height: 340)
        }
    }

    func apply(_ s: BarState) {
        state = s
        let size = self.size(s)
        guard let screen = NSScreen.main else { return }
        let vf = screen.visibleFrame
        let x = (screen.frame.width - size.width) / 2
        // 8 px below the menu bar (or the physical notch)
        let top = screen.frame.height - vf.origin.y - vf.size.height
        let y = screen.frame.height - top - size.height
        NSAnimationContext.runAnimationGroup { ctx in
            ctx.duration = 0.22
            ctx.timingFunction = CAMediaTimingFunction(controlPoints: 0.32, 0.72, 0, 1)
            panel.animator().setFrame(NSRect(x: x, y: y, width: size.width, height: size.height),
                                      display: true)
        }
    }

    func applicationDidFinishLaunching(_ n: Notification) {
        let s = size(.pill)
        panel = BarPanel(contentRect: NSRect(x: 0, y: 0, width: s.width, height: s.height),
                         styleMask: [.borderless, .nonactivatingPanel, .fullSizeContentView],
                         backing: .buffered, defer: false)
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = true
        panel.level = .popUpMenu
        panel.collectionBehavior = [.canJoinAllSpaces, .stationary, .fullScreenAuxiliary]
        panel.isMovableByWindowBackground = false
        panel.hidesOnDeactivate = false

        let root = RootView(api: api, state: Binding(
            get: { self.state },
            set: { self.apply($0) }))
        let host = NSHostingView(rootView: root)
        host.autoresizingMask = [.width, .height]
        panel.contentView = host

        apply(.pill)
        panel.orderFrontRegardless()
        api.start()
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// main
// ─────────────────────────────────────────────────────────────────────────────
let args = CommandLine.arguments
if let i = args.firstIndex(of: "--port"), i + 1 < args.count, let p = Int(args[i + 1]) {
    setenv("JDIVE_PORT", "\(p)", 1)
}
if args.contains("--help") {
    print("""
    JdiveBar — the native macOS bar for Jdive v2

      --port N     Jdive's HTTP port (default 8792, or JDIVE_PORT)
      --help       this text

    It reads /api/status every 500 ms and drives /api/stop and /api/run.
    Start Jdive first:  python3 app.py
    """)
    exit(0)
}
if args.contains("--probe") {
    // headless check: fetch /api/status once and print what the bar would show
    let api = JdiveAPI()
    let sem = DispatchSemaphore(value: 0)
    guard let u = URL(string: "http://127.0.0.1:\(api.port)/api/status") else { exit(2) }
    URLSession.shared.dataTask(with: u) { data, _, err in
        if let data = data, let s = try? JSONDecoder().decode(Status.self, from: data) {
            print("online: true")
            print("profile: \(s.profile)")
            print("running: \(s.notch.running) · strict: \(s.notch.strict) · model: \(s.notch.model)")
            print("burn: \(s.notch.tokens.burn)/m · total: \(s.notch.tokens.total) · steps: \(s.notch.steps.count)")
            print("voice: \(s.notch.voice.state) · lang: \(s.notch.voice.lang)")
        } else {
            print("online: false — \(err?.localizedDescription ?? "no response")")
            exit(1)
        }
        sem.signal()
    }.resume()
    sem.wait()
    exit(0)
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.run()
