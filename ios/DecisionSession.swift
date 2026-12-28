import Foundation

// An authenticated session snapshot, never a credential or a source of server authority.
struct DecisionLease: Equatable {
    let epoch: UUID
    let user, partner, couple: UUID
    let version: Int
    let side: PartnerSide
    let expires: Date
}

@MainActor
final class DecisionSession {
    private var lease: DecisionLease?
    private var generation = UUID()

    func invalidate() {
        lease = nil
        generation = UUID()
    }

    // Capture before starting login or a relationship refresh.
    func beginRefresh() -> UUID {
        invalidate()
        return generation
    }

    func activate(_ ticket: UUID, user: UUID, expires: Date, couple: CoupleRecord,
                  version: Int, now: Date = Date()) throws {
        guard ticket == generation else { throw ClientFailure.stale }
        invalidate()
        guard expires.timeIntervalSince(now) > 60, couple.status == "active",
              (0...9_007_199_254_740_991).contains(version),
              couple.partner_a_id != couple.partner_b_id,
              user == couple.partner_a_id || user == couple.partner_b_id else {
            throw ClientFailure.unauthorized
        }
        let first = user == couple.partner_a_id
        lease = DecisionLease(epoch: generation, user: user,
                              partner: first ? couple.partner_b_id : couple.partner_a_id,
                              couple: couple.couple_id, version: version,
                              side: first ? .A : .B, expires: expires)
        generation = UUID()
    }

    func current(now: Date = Date()) throws -> DecisionLease {
        guard let active = lease else { throw ClientFailure.unauthorized }
        guard active.expires.timeIntervalSince(now) > 60 else {
            invalidate()
            throw ClientFailure.unauthorized
        }
        return active
    }
}
