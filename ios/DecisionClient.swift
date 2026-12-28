import Foundation

struct DecisionResponse {
    let status: Int
    let headers: RelationFields
    let data: Data
}

enum Delivery {
    case response(DecisionResponse)
    case offline, timeout
}

// One per app session store. The transport must echo the local attempt ID,
// never send it as a server idempotency key. No automatic retries.
@MainActor
final class DecisionClient {
    private struct Key: Hashable { let user, couple, decision: UUID }
    private struct Attempt {
        let id: UUID
        let lease: DecisionLease
        let key: Key
        let writing: Bool
        let deadline: Date
    }
    private let session: DecisionSession
    private var pending: Attempt?
    private var uncertain = Set<Key>()
    private var submitted = Set<Key>()
    private var cached: (DecisionLease, VisibleDecision)?

    init(session: DecisionSession) { self.session = session }

    func visible(now: Date = Date()) -> VisibleDecision? {
        guard let entry = cached, (try? session.current(now: now)) == entry.0 else {
            cached = nil
            return nil
        }
        return entry.1
    }

    func hide() {
        cached = nil
        pending = nil
        session.invalidate()
    }

    // Call immediately before dispatch. A lost write remains blocked across
    // reauthentication in this client until a read confirms submission.
    func start(_ request: DecisionRequest, now: Date = Date()) throws -> UUID {
        let lease = try session.current(now: now)
        if let old = pending, old.lease == lease && old.deadline > now {
            throw ClientFailure.busy
        }
        pending = nil
        let key = Key(user: lease.user, couple: lease.couple, decision: request.caseID)
        let writing = request.body != nil
        if writing {
            guard !submitted.contains(key) else { throw ClientFailure.alreadySubmitted }
            guard uncertain.insert(key).inserted else { throw ClientFailure.writeUnconfirmed }
        }
        cached = nil
        let id = UUID()
        pending = Attempt(id: id, lease: lease, key: key, writing: writing,
                          deadline: now.addingTimeInterval(15))
        return id
    }

    func finish(_ id: UUID, _ delivery: Delivery, now: Date = Date()) throws {
        guard let a = pending, a.id == id else { throw ClientFailure.stale }
        pending = nil
        guard try session.current(now: now) == a.lease else { throw ClientFailure.stale }
        guard now < a.deadline else {
            throw a.writing ? ClientFailure.writeUnconfirmed : ClientFailure.timedOut
        }
        let response: DecisionResponse
        switch delivery {
        case .offline: throw a.writing ? ClientFailure.writeUnconfirmed : ClientFailure.offline
        case .timeout: throw a.writing ? ClientFailure.writeUnconfirmed : ClientFailure.timedOut
        case .response(let value): response = value
        }
        if response.status == 401 { hide(); throw ClientFailure.unauthorized }
        guard (200..<300).contains(response.status) else {
            if [403, 404, 409].contains(response.status) { hide() }
            throw a.writing ? ClientFailure.writeUnconfirmed : ClientFailure.http(response.status)
        }
        do {
            let decoder = JSONDecoder()
            let row: DecisionRecord
            if a.writing {
                let receipt = try decoder.decode(ProposalReceipt.self, from: response.data)
                guard receipt.side == a.lease.side, receipt.decision.my_proposal_submitted else {
                    throw ClientFailure.invalidResponse
                }
                row = receipt.decision
            } else {
                row = try decoder.decode(DecisionRecord.self, from: response.data)
            }
            let view = try VisibleDecision(row, id: a.key.decision, lease: a.lease,
                                           headers: response.headers)
            if view.submitted {
                submitted.insert(a.key)
                uncertain.remove(a.key)
            } else if submitted.contains(a.key) {
                throw ClientFailure.stale
            }
            cached = (a.lease, view)
        } catch {
            hide()
            throw ClientFailure.invalidResponse
        }
    }
}
