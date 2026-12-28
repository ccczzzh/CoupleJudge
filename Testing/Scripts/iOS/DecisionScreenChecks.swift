import Foundation

@main @MainActor
struct DecisionScreenChecks {
    static func main() throws {
        var screen = DecisionScreen()
        func hidden() {
            precondition(screen.activeSide == nil && screen.draft == nil && screen.shared == nil)
        }
        func cover() {
            screen.hide()
            screen.hide()
            hidden()
            let counts = (screen.reads, screen.writes)
            screen.select(.park)
            screen.submit()
            screen.takeOver()
            screen.checkStatus()
            screen.reset()
            precondition(screen.covered && counts == (screen.reads, screen.writes))
            hidden()
            screen.resume()
            screen.resume()
        }
        for a in Idea.allCases {
            for b in Idea.allCases {
                screen.reset()
                precondition(screen.activeSide == .A && screen.writes == 0 && screen.reads == 1)
                screen.takeOver()
                screen.submit()
                screen.select(a)
                cover()
                precondition(screen.draft == nil && screen.activeSide == .A)
                screen.select(a)
                screen.submit()
                hidden()
                cover()
                screen.select(.cook)
                screen.submit()
                precondition(screen.handoff && screen.writes == 1)
                hidden()
                screen.takeOver()
                screen.takeOver()
                precondition(screen.activeSide == .B && screen.shared == nil && screen.draft == nil)
                screen.select(b)
                cover()
                precondition(screen.activeSide == .B && screen.shared == nil && screen.draft == nil)
                screen.select(b)
                screen.submit()
                precondition(screen.shared?.0 == a && screen.shared?.1 == b)
                cover()
                screen.select(.cook)
                screen.submit()
                precondition(screen.shared?.0 == a && screen.shared?.1 == b && screen.writes == 2)
                print("PASS screen", a.rawValue, b.rawValue)
            }
        }
        screen.reset()
        for (index, idea) in [Idea.park, .movie].enumerated() {
            screen.select(idea)
            screen.submit(simulateTimeout: true)
            hidden()
            precondition(screen.confirming && screen.message != nil)
            cover()
            screen.select(.cook)
            screen.submit()
            let reads = screen.reads
            screen.checkStatus(simulateOffline: true)
            precondition(screen.confirming && screen.message != nil && screen.reads == reads + 1)
            screen.checkStatus()
            screen.checkStatus()
            precondition(screen.reads == reads + 2 && screen.writes == index + 1)
            precondition(!screen.confirming && screen.message == nil)
            if index == 0 {
                precondition(screen.handoff)
                hidden()
                screen.takeOver()
            } else {
                precondition(screen.shared?.0 == .park && screen.shared?.1 == .movie)
            }
            print("PASS timeout, offline read, recovery without replay", index)
        }
        screen.reset()
        screen.select(.cook)
        screen.submit(simulateTimeout: true)
        screen.reset()
        screen.checkStatus()
        precondition(!screen.confirming && screen.message == nil && screen.writes == 0)
        precondition(screen.shared == nil && screen.draft == nil && screen.activeSide == .A)
        print("PASS reset while unconfirmed")

        let server = DecisionMock()
        let session = DecisionSession()
        func asUser(_ id: UUID) throws -> DecisionLease {
            try session.activate(session.beginRefresh(), user: id, expires: Date().addingTimeInterval(3600),
                                 couple: server.pair, version: 1)
            return try session.current()
        }
        let first = try asUser(server.pair.partner_a_id)
        let second = try asUser(server.pair.partner_b_id)
        let patch = try DecisionRequest.proposal(server.id, option: Idea.park.rawValue, reason: "演示选择")
        func response(_ req: DecisionRequest, _ user: DecisionLease, _ code: Int) -> Data {
            guard case .response(let r) = server.send(req, lease: user), r.status == code else { fatalError() }
            return r.data
        }
        _ = response(patch, second, 409)
        _ = response(.detail(UUID()), first, 404)
        _ = response(patch, first, 200)
        _ = response(patch, first, 409)
        let row = try JSONDecoder().decode(DecisionRecord.self, from: response(.detail(server.id), second, 200))
        precondition(row.partner_proposal_submitted && !row.my_proposal_submitted)
        precondition(row.option_a == nil && row.reason_a == nil && row.option_b == nil && row.reason_b == nil)
        precondition(server.writes == 1)
        print("PASS mock rejects wrong turn, unknown case and duplicate, withholds proposal")
    }
}
