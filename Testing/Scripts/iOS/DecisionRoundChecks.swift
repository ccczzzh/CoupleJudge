// Standalone Swift executable. Do not add to the application target.
@main
struct DecisionRoundChecks {
    static func fresh(_ r: Round) {
        precondition(r.person == .first && !r.handoff && r.shared == nil && r.draft == nil)
    }

    static func main() {
        var r = Round()
        r.submit()
        r.takeOver()
        fresh(r)
        print("PASS empty submission and early handoff rejected")

        for first in Idea.allCases {
            for second in Idea.allCases {
                r.select(.movie)
                r.select(first)
                precondition(r.draft == first && r.shared == nil)
                r.submit()
                precondition(r.handoff && r.shared == nil && r.draft == nil)
                r.select(.cook)
                r.submit()
                precondition(r.handoff && r.draft == nil && r.shared == nil)
                r.takeOver()
                r.takeOver()
                r.submit()
                precondition(r.person == .second && !r.handoff && r.draft == nil && r.shared == nil)
                r.select(second)
                precondition(r.draft == second && r.shared == nil)
                r.submit()
                precondition(r.shared?.0 == first && r.shared?.1 == second && !r.handoff)
                r.select(.park)
                r.submit()
                r.takeOver()
                precondition(r.draft == nil && r.shared?.0 == first && r.shared?.1 == second)
                r.reset()
                fresh(r)
                print("PASS", first.rawValue, second.rawValue)
            }
        }

        for stage in 0...3 {
            r.select(.park)
            if stage >= 1 { r.submit() }
            if stage >= 2 { r.takeOver() }
            if stage >= 3 { r.select(.cook) }
            r.reset()
            fresh(r)
            r.select(.movie)
            r.submit()
            precondition(r.handoff && r.shared == nil)
            r.takeOver()
            r.select(.park)
            r.submit()
            precondition(r.shared?.0 == .movie && r.shared?.1 == .park)
            r.reset()
            print("PASS reset and replay stage", stage)
        }
    }
}
