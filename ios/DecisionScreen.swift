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

    var reads: Int { server.reads }
    var writes: Int { server.writes }
    private(set) var confirming = false

    mutating func checkStatus(simulateOffline: Bool = false) {
        guard !covered, message != nil else { return }
        server.failNextRead = simulateOffline
        message = nil
        connect()
    }

    private(set) var covered = false

    mutating func hide() {
        covered = true
        clearPrivateState()
    }

    mutating func resume() {
        guard covered else { return }
        covered = false
        if !handoff && message == nil { connect() }
    }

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
        } catch { fail(error) }
    }

    private mutating func exchange(_ request: DecisionRequest) throws {
        let lease = try session.current()
        let attempt = try client.start(request)
        let delivery = server.send(request, lease: lease)
        try client.finish(attempt, delivery)
        guard let view = client.visible() else { throw ClientFailure.stale }
        if confirming && !view.submitted { throw ClientFailure.writeUnconfirmed }
        guard lease.side == (person == .first ? .A : .B),
              person == .first ? !view.partnerSubmitted : view.partnerSubmitted else {
            throw ClientFailure.invalidResponse
        }
        if view.submitted && view.partnerSubmitted {
            guard let a = view.optionA.flatMap(Idea.init(rawValue:)),
                  let b = view.optionB.flatMap(Idea.init(rawValue:)) else {
                throw ClientFailure.invalidResponse
            }
            shared = (a, b)
        }
        confirming = false
        handoff = view.submitted && !view.partnerSubmitted
        if handoff { clearPrivateState() }
    }

    private mutating func clearPrivateState() {
        draft = nil
        shared = nil
        client.hide()
    }

    private mutating func fail(_ error: Error) {
        clearPrivateState()
        switch error as? ClientFailure {
        case .writeUnconfirmed:
            confirming = true
            message = "提交结果未确认，请查询状态。不会重复提交。"
        case .offline, .timedOut:
            message = "暂时无法查询，请稍后再试。"
        default:
            message = "状态已变化，请重新查询。"
        }
    }

    mutating func select(_ idea: Idea) {
        guard !covered, !handoff, shared == nil, message == nil else { return }
        draft = idea
    }

    mutating func submit(simulateTimeout: Bool = false) {
        guard !covered, let choice = draft, !handoff, shared == nil, message == nil else { return }
        draft = nil
        server.loseNextReceipt = simulateTimeout
        do {
            try exchange(.proposal(server.id, option: choice.rawValue, reason: "演示选择"))
        } catch { fail(error) }
    }

    mutating func takeOver() {
        guard !covered, handoff, person == .first, message == nil else { return }
        handoff = false
        person = .second
        connect()
    }

    var activeSide: PartnerSide? { try? session.current().side }

    mutating func reset() {
        guard !covered else { return }
        clearPrivateState()
        client = DecisionClient(session: session)
        confirming = false
        server = DecisionMock()
        person = .first
        handoff = false
        message = nil
        connect()
    }
}
