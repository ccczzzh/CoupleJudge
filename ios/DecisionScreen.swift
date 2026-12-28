import Foundation

@MainActor
struct DecisionScreen {
    private let session = DecisionSession()
    private var client: DecisionClient
    private var server = DecisionMock()
    private(set) var person = Person.first
    private(set) var draft: Idea?
    private(set) var shared: (Idea, Idea)?
    private(set) var handoff = false
    private(set) var message: String?

    init() {
        client = DecisionClient(session: session)
        connect()
    }

    private mutating func connect() {
        do {
            let pair = server.pair
            let user = person == .first ? pair.partner_a_id : pair.partner_b_id
            try session.activate(session.beginRefresh(), user: user, expires: Date().addingTimeInterval(3600),
                                 couple: pair, version: 1)
            try exchange(.detail(server.id))
        } catch { fail() }
    }

    private mutating func exchange(_ request: DecisionRequest) throws {
        let lease = try session.current()
        let attempt = try client.start(request)
        let delivery = server.send(request, lease: lease)
        try client.finish(attempt, delivery)
        guard let view = client.visible() else { throw ClientFailure.stale }
        if view.submitted && view.partnerSubmitted {
            guard let a = view.optionA.flatMap(Idea.init(rawValue:)),
                  let b = view.optionB.flatMap(Idea.init(rawValue:)) else {
                throw ClientFailure.invalidResponse
            }
            shared = (a, b)
        }
        handoff = view.submitted && !view.partnerSubmitted
    }

    private mutating func fail() {
        draft = nil
        shared = nil
        client.hide()
        message = "无法确认当前状态，请重置演示。"
    }

    mutating func select(_ idea: Idea) {
        guard !handoff, shared == nil, message == nil else { return }
        draft = idea
    }

    mutating func submit() {
        guard let choice = draft, !handoff, shared == nil, message == nil else { return }
        draft = nil
        do {
            try exchange(.proposal(server.id, option: choice.rawValue, reason: "演示选择"))
        } catch { fail() }
    }

    mutating func takeOver() {
        guard handoff else { return }
        handoff = false
        person = .second
        connect()
    }

    mutating func reset() {
        client.hide()
        client = DecisionClient(session: session)
        server = DecisionMock()
        person = .first
        draft = nil
        shared = nil
        handoff = false
        message = nil
        connect()
    }
}
