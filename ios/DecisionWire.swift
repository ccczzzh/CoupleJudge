import Foundation

// Wire fields match frontend/src/services/{couple,decision}-api.ts.
enum ClientFailure: Error, Equatable {
    case invalidInput, unauthorized, stale, invalidResponse, busy, alreadySubmitted
    case offline, timedOut, http(Int), writeUnconfirmed
}

struct CoupleRecord: Decodable {
    let couple_id, partner_a_id, partner_b_id: UUID
    let status: String
}

enum PartnerSide: String, Decodable { case A, B }

struct DecisionRecord: Decodable {
    let case_id, couple_id, created_by: UUID
    let title, status: String
    let description, invitation_status, option_a, reason_a, option_b, reason_b: String?
    let my_proposal_submitted, partner_proposal_submitted: Bool
}

struct ProposalReceipt: Decodable {
    let side: PartnerSide
    let decision: DecisionRecord
}

struct DecisionRequest {
    let caseID: UUID
    let body: Data?
    var method: String { body == nil ? "GET" : "PATCH" }
    var path: String {
        "/api/v1/decisions/" + caseID.uuidString.lowercased() + (body == nil ? "" : "/proposal")
    }

    static func detail(_ id: UUID) -> Self { Self(caseID: id, body: nil) }

    static func proposal(_ id: UUID, option: String, reason: String) throws -> Self {
        let fields = ["option": option, "reason": reason].mapValues {
            $0.trimmingCharacters(in: .whitespacesAndNewlines)
        }
        guard fields.values.allSatisfy({ !$0.isEmpty }) else { throw ClientFailure.invalidInput }
        return Self(caseID: id, body: try JSONEncoder().encode(fields))
    }

    private init(caseID: UUID, body: Data?) {
        self.caseID = caseID
        self.body = body
    }
}
