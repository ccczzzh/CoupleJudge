# Couple Decision Hub - Product Requirements Document (English)

## Vision
Create a WeChat Mini Program that helps couples resolve disagreements, receive fair recommendations, and better understand each other.

## Slogan
**When you cannot decide, let AI help you decide.**

## Mission
**The goal is not to determine who is right or wrong, but to help both sides better understand each other.**

## Product Roadmap Priority
### Phase 1 (Highest Priority)
- Couple Decision Assistant
- Couple Linking
- Love Bank
- Couple Advisor
- Decision Outcome Tracking
- Case Database

### Phase 2
- Community Judgement Square
- Judge Ranking System
- Community Cases

### Phase 3
- Date Recommendations
- Merchant Partnerships
- Weather and Location-based Suggestions

The primary focus is helping couples resolve disagreements. Public judging is a later-stage community feature.

## Couple Decision Engine
Inputs:
- Option A
- Option B
- Reasons from both sides

Decision Factors:
- Preferences
- Situation context
- Budget
- Weather (future enhancement)
- Location (future enhancement)

Output:
- Recommendation
- Explanation
- Compromise suggestions

## Love Bank
### Important Principle
Historical compromise data must NEVER influence the recommendation result.

The system should remain neutral.

### Purpose
Increase awareness of relationship contribution and balance.

### Reminder System
Example:

'Your partner has supported your preference 5 consecutive times.'

'Or, your partner has made significantly more compromises overall.'

If the same imbalance continues after several reminders:

Message to Partner A:
'You have compromised for your partner 8 consecutive times.'

Message to Partner B:
'Your partner has compromised for you 8 consecutive times.'

The purpose is awareness, not punishment.

## Automatic Compromise Detection
The system will NOT ask:
'Who compromised?'

Instead it records:

- Original choice of both users
- Final chosen outcome

Example:
- User A chose Hotpot
- User B chose BBQ
- Final result: Hotpot

System infers:
- User B compromised

This removes manual input and improves data quality.

## Decision Outcome Tracking
Every decision has a lifecycle:

- Created
- Recommended
- Awaiting Outcome
- Completed

After a decision is made:

Questions:
1. What was ultimately chosen?
2. Satisfaction rating (1-5 stars)
3. Would you do this again?
4. Did this resolve the disagreement?

Collected Metrics:
- Recommendation adoption rate
- Satisfaction score
- Repeat intention
- Resolution success rate

## Outcome Collection Logic
Preferred:
- Push notification (if user permits)

Fallback:
- On next app launch

If a decision remains unresolved:

'Last time you asked: What should we eat tonight?
What did you ultimately choose?'

Options:
- Option A
- Option B
- Other
- Did not decide

The app should not rely solely on notifications.

## Couple Advisor
Initial version without external AI.

Uses:
- Rules engine
- Templates
- Similar case matching
- Feedback learning

## Judgement Square (Future Community Feature)
Anonymous community voting.

Options:
- Male side has more reason
- Female side has more reason
- Both sides have valid reasons
- Insufficient information

Purpose:
- Additional perspective
- Community engagement
- Case database growth

## Long-Term Goal
Build the world's largest real relationship decision database.
