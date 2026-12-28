enum Person: String {
    case first = "小晴"
    case second = "小舟"

    var other: Person { self == .first ? .second : .first }
}

enum Idea: String, CaseIterable {
    case park = "去公园散步"
    case movie = "在家看电影"
    case cook = "一起做晚饭"

    var icon: String {
        switch self {
        case .park: "leaf"
        case .movie: "film"
        case .cook: "fork.knife"
        }
    }
}

struct Round {
    private(set) var person = Person.first
    private(set) var handoff = false
    private var submissions: [Person: Idea] = [:]
    private(set) var draft: Idea?

    mutating func select(_ idea: Idea) {
        guard !handoff, submissions[person] == nil else { return }
        draft = idea
    }

    mutating func reset() {
        self = Round()
    }

    var shared: (Idea, Idea)? {
        guard let a = submissions[.first], let b = submissions[.second] else { return nil }
        return (a, b)
    }

    mutating func submit() {
        guard !handoff, submissions[person] == nil, let choice = draft else { return }
        submissions[person] = choice
        draft = nil
        handoff = shared == nil
    }

    mutating func takeOver() {
        guard handoff else { return }
        person = person.other
        handoff = false
    }
}
