import Foundation

// Synchronous, synthetic server. Round owns the hidden proposals.
@MainActor
final class DecisionMock {
    let pair = CoupleRecord(couple_id: UUID(), partner_a_id: UUID(), partner_b_id: UUID(), status: "active")
    let id = UUID()
    private var round = Round()
    private(set) var reads = 0
    private(set) var writes = 0

    var loseNextReceipt = false
    var failNextRead = false

    func send(_ request: DecisionRequest, lease: DecisionLease) -> Delivery {
        func reject(_ status: Int) -> Delivery {
            .response(DecisionResponse(status: status, headers: [], data: Data()))
        }
        let first = lease.side == .A
        guard lease.couple == pair.couple_id, lease.version == 1,
              lease.user == (first ? pair.partner_a_id : pair.partner_b_id),
              lease.partner == (first ? pair.partner_b_id : pair.partner_a_id) else { return reject(403) }
        guard request.caseID == id else { return reject(404) }
        if let body = request.body {
            guard let fields = try? JSONDecoder().decode([String:String].self, from: body),
                  fields.count == 2, let option = fields["option"], let idea = Idea(rawValue: option),
                  fields["reason"] == "演示选择" else { return reject(400) }
            guard round.shared == nil, first ? !round.handoff : round.handoff else { return reject(409) }
            if !first { round.takeOver() }
            round.select(idea)
            round.submit()
            writes += 1
            if loseNextReceipt { loseNextReceipt = false; return .timeout }
        } else {
            reads += 1
            if failNextRead { failNextRead = false; return .offline }
        }
        let both = round.shared != nil
        let a = round.handoff || both
        var row: [String: Any] = [
            "case_id": id.uuidString, "couple_id": pair.couple_id.uuidString,
            "created_by": pair.partner_a_id.uuidString, "title": "周末一起做什么？",
            "status": both ? "complete" : "open",
            "my_proposal_submitted": first ? a : both,
            "partner_proposal_submitted": first ? both : a
        ]
        if let (left, right) = round.shared {
            row["option_a"] = left.rawValue
            row["option_b"] = right.rawValue
            row["reason_a"] = "演示选择"
            row["reason_b"] = "演示选择"
        }
        var payload = row
        if request.body != nil { payload = ["side": lease.side.rawValue, "decision": row] }
        guard let data = try? JSONSerialization.data(withJSONObject: payload) else { return reject(500) }
        return .response(DecisionResponse(status: 200, headers: [
            ("X-CJ-Couple-Id", pair.couple_id.uuidString.lowercased()),
            ("X-CJ-Relationship-Status", "active"), ("X-CJ-Relationship-Version", "1")
        ], data: data))
    }
}
