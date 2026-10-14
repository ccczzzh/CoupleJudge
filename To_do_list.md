# CoupleJudge MVP Development Plan

Version: 1.0

Author: Zheng Cui

Estimated Development Time:
8 Weeks

Available Time:

- Weekdays: 2 Hours / Day
- Weekends: 3 Hours / Day

Total Estimated Effort:

120-150 Hours

---

# Goal

Build the first usable MVP and get real couples using the product.

Success Criteria:

- Users can register
- Users can link with their partner
- Users can create decisions
- System can provide recommendations
- Users can record final choices
- System automatically detects compromises
- Users can review relationship contribution data

IMPORTANT:

Do NOT build community features.

Do NOT build AI chat features.

Do NOT build advertising systems.

Do NOT build merchant integrations.

Focus only on:

Decision
→ Outcome
→ Learning

---

# Required Software

## Essential

### Cursor

Purpose:

AI-assisted code editor

Priority:

High

---

### Git

Purpose:

Version Control

Priority:

High

---

### GitHub Desktop

Purpose:

Manage commits and repositories

Priority:

Medium

---

### WeChat Developer Tools

Purpose:

Mini Program development and testing

Priority:

High

---

### Supabase

Purpose:

- Authentication
- PostgreSQL Database
- Storage

Priority:

High

---

### Figma

Purpose:

UI Design

Priority:

Medium

---

# Optional Tools

### Postman

Purpose:

API testing

---

### DBeaver

Purpose:

Database management

---

# Technical Stack

Frontend:

Taro
React
TypeScript

Backend:

FastAPI

Database:

Supabase PostgreSQL

Deployment:

Supabase (MVP)

Future:

FastAPI Server
Redis
ElasticSearch

---

# WEEK 1

Goal:

Set up development environment

---

## Day 1

Estimated Time:

2 Hours

Tasks:

- Install Cursor
- Install Git
- Install GitHub Desktop
- Install WeChat Developer Tools
- Create GitHub Repository
- Initialize Project

Deliverable:

Empty project running locally

---

## Day 2

Estimated Time:

2 Hours

Tasks:

- Create Supabase project
- Configure authentication
- Create users table
- Create couples table

Deliverable:

Database connected

---

## Day 3

Estimated Time:

2 Hours

Tasks:

- Create Taro project
- Configure React + TypeScript
- Launch project in WeChat simulator

Deliverable:

Mini Program starts successfully

---

## Day 4

Estimated Time:

2 Hours

Tasks:

Create Login page

Features:

- WeChat Login
- First Login detection

Deliverable:

User can login

---

## Day 5

Estimated Time:

2 Hours

Tasks:

Create User Profile page

Fields:

- Age Range
- Region
- Employment Status

Deliverable:

User profile saved

---

## Weekend

Estimated Time:

3 Hours

Tasks:

Create Couple Linking page

Features:

- Generate Invite Code
- Enter Invite Code
- Link Couple Accounts

Deliverable:

Two users can become a couple

---

# WEEK 2

Goal:

Create Decision Flow

---

## Day 6

Estimated Time:

2 Hours

Tasks:

Create decision table

Fields:

- Title
- Category
- Option A
- Option B
- Status

Deliverable:

Database ready

---

## Day 7

Estimated Time:

2 Hours

Tasks:

Build Create Decision page

Deliverable:

Decision creation working

---

## Day 8

Estimated Time:

2 Hours

Tasks:

Add:

- Reason for Option A
- Reason for Option B

Deliverable:

Arguments captured

---

## Day 9

Estimated Time:

2 Hours

Tasks:

Build Recommendation page

Deliverable:

Recommendation screen

---

## Day 10

Estimated Time:

2 Hours

Tasks:

Build Rule Engine V1

Factors:

- Preference
- Category
- Simple weighting

Deliverable:

Recommendation generated

---

## Weekend

Estimated Time:

3 Hours

Tasks:

Connect:

Create Decision

↓

Recommendation

↓

Result

Deliverable:

Complete decision flow

---

# WEEK 3

Goal:

Decision Outcome Tracking

---

## Day 11

Estimated Time:

2 Hours

Tasks:

Create outcome table

Deliverable:

Outcome schema complete

---

## Day 12

Estimated Time:

2 Hours

Tasks:

Create Pending Decisions page

Deliverable:

Outstanding decisions visible

---

## Day 13

Estimated Time:

2 Hours

Tasks:

Collect Final Choice

Options:

- Option A
- Option B
- Other
- No Decision

Deliverable:

Decision outcome saved

---

## Day 14

Estimated Time:

2 Hours

Tasks:

Create Star Rating

1-5 Stars

Deliverable:

Satisfaction captured

---

## Day 15

Estimated Time:

2 Hours

Tasks:

Create:

Would you choose this again?

Deliverable:

Repeat preference captured

---

## Weekend

Estimated Time:

3 Hours

Tasks:

End-to-end testing

Deliverable:

Decision cycle completed

---

# WEEK 4

Goal:

Compromise Detection

---

## Day 16

Estimated Time:

2 Hours

Tasks:

Create compromise_record table

Deliverable:

Compromise database ready

---

## Day 17

Estimated Time:

2 Hours

Tasks:

Build compromise detector

Deliverable:

Logic implemented

---

## Day 18

Estimated Time:

2 Hours

Tasks:

Automatically determine:

Who compromised?

Deliverable:

Auto detection complete

---

## Day 19

Estimated Time:

2 Hours

Tasks:

Track:

Consecutive compromise count

Deliverable:

Running streak tracking

---

## Day 20

Estimated Time:

2 Hours

Tasks:

Track:

Lifetime compromise count

Deliverable:

Long-term statistics

---

## Weekend

Estimated Time:

3 Hours

Tasks:

Testing

Deliverable:

Compromise system stable

---

# WEEK 5

Goal:

Love Bank

---

## Day 21

Estimated Time:

2 Hours

Tasks:

Create Love Bank UI

---

## Day 22

Estimated Time:

2 Hours

Tasks:

Display:

Total Contribution

---

## Day 23

Estimated Time:

2 Hours

Tasks:

Display:

Consecutive Support Count

---

## Day 24

Estimated Time:

2 Hours

Tasks:

Add reminder:

Partner has supported you 5 times

---

## Day 25

Estimated Time:

2 Hours

Tasks:

Add advanced reminder logic

---

## Weekend

Estimated Time:

3 Hours

Tasks:

Improve UI

Deliverable:

Love Bank usable

---

# WEEK 6

Goal:

Couple Advisor MVP

No AI

Rule-based only

---

## Day 26

Food category

---

## Day 27

Travel category

---

## Day 28

Family category

---

## Day 29

Time Management category

---

## Day 30

Build recommendation templates

Deliverable:

Basic advisor available

---

## Weekend

Testing and improvements

---

# WEEK 7

Goal:

History and Analytics

---

## Day 31

Decision History page

---

## Day 32

Search history

---

## Day 33

Personal statistics

---

## Day 34

Relationship statistics

---

## Day 35

Data validation

---

## Weekend

User flow optimisation

---

# WEEK 8

Goal:

Internal Beta

---

## Day 36

Bug Fixes

---

## Day 37

UI Improvements

---

## Day 38

Create onboarding guide

---

## Day 39

Final testing

---

## Day 40

Prepare beta release

---

## Weekend

Find:

3-5 Couples

Run real-world test

Observe:

- Do they use it?
- Do they return?
- Do they finish decisions?
- Do they submit outcomes?

---

# MVP Success Criteria

Minimum Success:

10 Couples

Using product repeatedly

---

Target Success:

50 Couples

At least:

40% Monthly Retention

---

# Do NOT Build Yet

❌ Community Square

❌ Public Voting

❌ Judge Levels

❌ Merchant System

❌ Ad System

❌ GPT Integration

❌ AI Chat

❌ Weather Features

❌ Location Features

❌ Recommendation Engine V2

❌ Advanced Analytics

Focus only on:

Decision

↓

Outcome

↓

Learning

↓

Database Growth
`


https://www.figma.com/board/QPT43bI8jZgv5FNud2D9Wz/Whiteboard?node-id=0-1&p=f&t=VrdWlBu17YGSUQZX-0
