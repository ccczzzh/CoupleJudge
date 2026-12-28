import Foundation

@main @MainActor
struct DecisionClientChecks {
    static func main() throws {
        let a = UUID(), b = UUID(), couple = UUID(), id = UUID()
        let now = Date(timeIntervalSince1970: 12345)
        let session = DecisionSession()
        let client = DecisionClient(session: session)
        let pair = CoupleRecord(couple_id: couple, partner_a_id: a, partner_b_id: b, status: "active")
        let headers = [("X-CJ-Couple-Id", couple.uuidString.lowercased()),
                       ("X-CJ-Relationship-Version", "7"), ("X-CJ-Relationship-Status", "active")]
        func login(_ user: UUID, seconds: Double = 300, ticket: UUID? = nil) throws {
            try session.activate(ticket ?? session.beginRefresh(), user: user,
                                 expires: now.addingTimeInterval(seconds), couple: pair, version: 7, now: now)
        }
        func expect(_ failure: ClientFailure, _ run: () throws -> Void) {
            do { try run(); fatalError("Expected failure") }
            catch { precondition(error as? ClientFailure == failure, "Unexpected failure: \(error)") }
        }
        func reply(_ mine: Bool = true, _ other: Bool = true, side: String? = nil,
                   fields: RelationFields? = nil, code: Int = 200, caseID: UUID? = nil) throws -> Delivery {
            let row: [String: Any] = ["case_id": (caseID ?? id).uuidString, "couple_id": couple.uuidString,
                "created_by": a.uuidString, "title": "test", "status": "open",
                "option_a": "a", "option_b": "b", "reason_a": "one", "reason_b": "two",
                "my_proposal_submitted": mine, "partner_proposal_submitted": other]
            var body = row
            if let side { body = ["decision": row, "side": side] }
            return .response(DecisionResponse(status: code, headers: fields ?? headers,
                data: try JSONSerialization.data(withJSONObject: body)))
        }
        let get = DecisionRequest.detail(id)
        let patch = try DecisionRequest.proposal(id, option: " a ", reason: " one\n")
        let fields = try JSONDecoder().decode([String:String].self, from: patch.body!)
        precondition(fields == ["option":"a", "reason":"one"])
        precondition(get.method == "GET" && get.path == "/api/v1/decisions/" + id.uuidString.lowercased())
        precondition(patch.method == "PATCH" && patch.path == get.path + "/proposal")
        expect(.invalidInput) { _ = try DecisionRequest.proposal(id, option: " ", reason: "x") }
        expect(.invalidInput) { _ = try DecisionRequest.proposal(id, option: "x", reason: "\n") }
        print("PASS request paths, trimmed body, no side, empty fields")

        func read() throws -> UUID { try client.start(get, now: now) }
        func write() throws -> UUID { try client.start(patch, now: now) }
        func finish(_ token: UUID, _ result: Delivery) throws { try client.finish(token, result, now: now) }
        func view() -> VisibleDecision? { client.visible(now: now) }
        expect(.unauthorized) { _ = try read() }
        expect(.unauthorized) { try login(UUID()) }
        expect(.unauthorized) { try login(a, seconds: 60) }
        let old = session.beginRefresh()
        try login(a)
        expect(.stale) { try login(b, ticket: old) }
        let first = try session.current(now: now)
        precondition(first.user == a && first.partner == b && first.side == .A)
        let late = try read()
        try login(b)
        expect(.stale) { try finish(late, reply(code: 401)) }
        let second = try session.current(now: now)
        precondition(second.user == b && second.side == .B)
        print("PASS identity, expiry margin, stale login and late 401")

        for (mine, other) in [(false,false), (false,true), (true,false), (true,true)] {
            try finish(read(), reply(mine, other))
            guard let value = view() else { fatalError() }
            let content = [value.optionA, value.reasonA, value.optionB, value.reasonB]
            precondition(content == (mine && other ? ["a","one","b","two"] : [nil,nil,nil,nil]))
        }
        client.hide()
        precondition(view() == nil)
        expect(.unauthorized) { _ = try read() }
        print("PASS four visibility combinations and hide")

        for invalid in [[], headers + [("x-cj-couple-id", couple.uuidString.lowercased())],
                        [headers[0], (headers[1].0,"8"), headers[2]],
                        [headers[0], (headers[1].0,"07"), headers[2]],
                        [headers[0], headers[1], (headers[2].0,"paused")],
                        [(headers[0].0,UUID().uuidString.lowercased()), headers[1], headers[2]]] {
            try login(a)
            expect(.invalidResponse) { try finish(read(), reply(fields: invalid)) }
            precondition(view() == nil)
            expect(.unauthorized) { _ = try read() }
        }
        try login(a)
        expect(.invalidResponse) { try finish(read(), reply(caseID: UUID())) }
        try login(a)
        expect(.invalidResponse) { try finish(read(), .response(DecisionResponse(status: 200,
            headers: headers, data: Data()))) }
        print("PASS missing, duplicate, mismatched, paused, malformed and wrong-case responses")

        try login(a)
        let request = try read()
        expect(.busy) { _ = try write() }
        expect(.timedOut) { try client.finish(request, reply(), now: now.addingTimeInterval(15)) }
        let next = try read()
        expect(.stale) { try finish(request, reply()) }
        expect(.offline) { try finish(next, .offline) }
        expect(.timedOut) { try finish(read(), .timeout) }
        expect(.http(500)) { try finish(read(), reply(code: 500)) }
        expect(.unauthorized) { try finish(read(), reply(code: 401)) }
        expect(.unauthorized) { _ = try read() }
        for code in [403,404,409] {
            try login(a)
            expect(.http(code)) { try finish(read(), reply(code: code)) }
            expect(.unauthorized) { _ = try read() }
        }
        print("PASS timeout boundary, busy, late callback, offline and HTTP failures")

        try login(a)
        let lost = try write()
        expect(.busy) { _ = try write() }
        expect(.writeUnconfirmed) { try finish(lost, .timeout) }
        try login(a)
        expect(.writeUnconfirmed) { _ = try write() }
        try finish(read(), reply(false,false))
        expect(.writeUnconfirmed) { _ = try write() }
        try finish(read(), reply(true,false))
        expect(.alreadySubmitted) { _ = try write() }
        expect(.stale) { try finish(lost, reply(side: "A")) }
        precondition(view()?.optionA == nil)
        print("PASS lost write, no blind replay, read reconciliation and duplicate callback")

        let another = try DecisionRequest.proposal(UUID(), option: "x", reason: "y")
        let mismatch = try client.start(another, now: now)
        expect(.invalidResponse) { try finish(mismatch, reply(side: "B", caseID: another.caseID)) }
        try login(b)
        let accepted = try client.start(another, now: now)
        try finish(accepted, reply(side: "B", caseID: another.caseID))
        precondition(view()?.optionB == "b")
        expect(.alreadySubmitted) { _ = try client.start(another, now: now) }
        precondition(client.visible(now: now.addingTimeInterval(240)) == nil)
        print("PASS receipt side, separate user, success, duplicate rejection and cache expiry")
    }
}
