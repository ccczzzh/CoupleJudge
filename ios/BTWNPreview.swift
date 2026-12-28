import SwiftUI

@main
@MainActor
struct BTWNPreviewApp: App {
    var body: some Scene {
        WindowGroup { DecisionDemo() }
    }
}

@MainActor
private struct DecisionDemo: View {
    @Environment(\.scenePhase) private var phase
    @State private var round = DecisionScreen()

    var body: some View {
        Group {
            if phase != .active || round.covered {
                VStack(spacing: 24) {
                    Image(systemName: "lock.fill").font(.largeTitle)
                    Text("页面已遮挡")
                    Button("继续演示") { round.resume() }
                        .buttonStyle(.borderedProminent)
                        .disabled(phase != .active)
                }
            } else {
                ScrollView {
                    VStack(alignment: .leading, spacing: 24) {
                        Text("之间   /   BTWN     ·     离线演示")
                            .font(.subheadline.bold()).foregroundStyle(.secondary)
                        Text("周末一起做什么？").font(.largeTitle.bold())
                        if let message = round.message {
                            Label(message, systemImage: "exclamationmark.triangle")
                            Button("查询当前状态") { round.checkStatus() }
                                .buttonStyle(.borderedProminent)
                                .accessibilityIdentifier("reconcile")
                        } else if let (a, b) = round.shared {
                            Text(a == b ? "我们想到一起了" : "两份想法，一起商量")
                                .font(.title2.bold())
                            result(.first, a)
                            result(.second, b)
                        } else if round.handoff {
                            Label("第一份提案已收好", systemImage: "envelope.fill")
                                .font(.title2.bold())
                            Text("请把手机交给小舟。两人提交后才会一起展示。")
                            Button("我是小舟，开始选择") { round.takeOver() }
                                .buttonStyle(.borderedProminent)
                                .accessibilityIdentifier("handoff")
                        } else {
                            Text(round.person.rawValue + "，选一个你喜欢的方案")
                                .font(.headline)
                            ForEach(Idea.allCases, id: \.self) { idea in
                                Button { round.select(idea) } label: {
                                    HStack {
                                        Label(idea.rawValue, systemImage: idea.icon)
                                        Spacer()
                                        Image(systemName: round.draft == idea ? "checkmark.circle.fill" : "circle")
                                            .accessibilityHidden(true)
                                    }
                                    .padding(16)
                                    .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 16))
                                }
                                .accessibilityValue(round.draft == idea ? "已选择" : "未选择")
                            }
                            Button("提交我的提案") { round.submit() }
                                .buttonStyle(.borderedProminent)
                                .controlSize(.large)
                                .disabled(round.draft == nil)
                                .accessibilityIdentifier("submit")
                            Button("模拟提交后超时") { round.submit(simulateTimeout: true) }
                                .font(.footnote)
                                .disabled(round.draft == nil)
                                .accessibilityIdentifier("simulateTimeout")
                        }
                        Divider()
                        Text("同机模拟两位参与者，仅用预设选项。切换角色无需认证，内容仅保留在本次演示内。")
                            .font(.footnote).foregroundStyle(.secondary)
                        Button("清空并重新开始") { round.reset() }
                            .accessibilityIdentifier("reset")
                    }
                    .padding(24)
                }
            }
        }
        .tint(.indigo)
        .onChange(of: phase, initial: true) { _, next in
            if next != .active { round.hide() }
        }
    }

    private func result(_ person: Person, _ idea: Idea) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(person.rawValue).font(.caption).foregroundStyle(.secondary)
            Label(idea.rawValue, systemImage: idea.icon).font(.title3.bold())
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(16)
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 16))
    }
}
