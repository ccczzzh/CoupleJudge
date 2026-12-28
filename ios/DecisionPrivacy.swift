import Foundation

typealias RelationFields = [(String, String)]

struct VisibleDecision {
    let id: UUID
    let submitted, partnerSubmitted: Bool
    let optionA, reasonA, optionB, reasonB: String?

    init(_ row: DecisionRecord, id: UUID, lease: DecisionLease, headers: RelationFields) throws {
        func single(_ name: String) throws -> String {
            let matches = headers.filter { $0.0.lowercased() == name }
            guard matches.count == 1 else { throw ClientFailure.invalidResponse }
            return matches[0].1
        }
        guard try single("x-cj-couple-id") == lease.couple.uuidString.lowercased(),
              try single("x-cj-relationship-status") == "active",
              try single("x-cj-relationship-version") == String(lease.version),
              row.case_id == id, row.couple_id == lease.couple,
              row.created_by == lease.user || row.created_by == lease.partner else {
            throw ClientFailure.invalidResponse
        }
        self.id = id
        submitted = row.my_proposal_submitted
        partnerSubmitted = row.partner_proposal_submitted
        let reveal = submitted && partnerSubmitted
        optionA = reveal ? row.option_a : nil
        reasonA = reveal ? row.reason_a : nil
        optionB = reveal ? row.option_b : nil
        reasonB = reveal ? row.reason_b : nil
    }
}
