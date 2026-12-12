# Research log

Why each rule in the engine is the way it is. The exact quotes and links are in [LEGAL_REFERENCE.md](LEGAL_REFERENCE.md), under the IDs shown here like `this`.

Sources were read on 15 December 2026. Nothing here has been reviewed by a lawyer.

## Conclusions

### 1. The highest applicable rate wins

Federal law is a floor (`flsa-floor`), and California says the employer must follow the standard that is best for the worker (`ca-most-protective`). So the engine collects every rate that applies and compares pay with the highest.

### 2. The federal rate date is derived, not stated

29 U.S.C. 206(a)(1) never says "July 24, 2009". It says $5.85 starts on the 60th day after May 25, 2007, which is July 24, 2007, and $7.25 starts 24 months after that.

### 3. Texas has no rate of its own

Texas adopts the federal rate (`tx-adopts-federal-rate`) and its law steps aside for anyone federal law covers (`tx-yields-to-federal`). Either way the answer is $7.25, so the engine does not need to know which law covers a Texas employer. Cities cannot set a private-sector rate (`tx-no-city-rates`), so it never asks for a Texas city.

### 4. Salaries become hourly rates in exact arithmetic

A month is not four weeks. Monthly pay is multiplied by 12 and divided by 52 (`salary-to-weekly`). The engine uses fractions, so rounding never decides a verdict. Displayed rates round down, so $19.6099 is never shown as meeting $19.61.

### 5. A California salary is not spread over overtime hours

California treats a nonexempt salary as pay for regular hours only (`ca-salary-covers-regular-hours`). Take $1,000 for 60 hours. Dividing by 60 gives $16.67, which looks like a minimum wage violation. Dividing by the 40 regular hours gives $25.00, and the real problem is unpaid overtime. So:

- Below the rate even when divided by 40: `violation`.
- Otherwise, over 40 hours: `escalate`, because overtime is out of scope.

Federal law has no such rule, so a Texas salary is divided by all the hours.

### 6. Unknown facts are tried, not assumed

For each unknown fact with a fixed set of values, the engine checks every value. If all give the same verdict, the fact does not matter. If not, the answer is `needs_info`. At $25.00 in San Francisco the industry does not matter. At $19.61 it does.

### 7. Assumptions are written on the decision

Some facts could change a verdict but are almost never in a pay document: a learner in their first 160 hours (`ca-learners`), a worker under 20 in their first 90 days (`flsa-youth-wage`), a union waiver of a city rate (`sf-union-waiver`). Asking every time would make every answer `needs_info`. Ignoring them would hide a gap. So each one is listed in `assumptions`.

### 8. The fast food rate covers chains of more than 60

The state's FAQ says "at least 60" locations. The statute says "more than 60" (`ca-fast-food-chain-size`). A statute outranks guidance, so the engine asks for more than 60. This only matters for a chain of exactly 60.

The Fast Food Council can raise the $20.00 rate each year. No increase was found, so the rate is trusted only through the day it was checked.

### 9. City rates cover hours worked inside the city

San Francisco's rate is owed "for each hour worked within the geographic boundaries of the City" (`sf-hours-inside-city`), once the worker reaches two hours a week there (`sf-two-hours`). If part of the week is worked elsewhere, another city's rate may apply to it, so the engine never passes that case.

### 10. An hourly wage is judged by day, a salary by week

Each hour is owed the rate in force when it was worked, so hourly pay needs only the date. A salary covers a week that may cross a rate change. If the answer differs on each side of the change, the engine escalates.

## Edge cases

| # | Case | Answer | Why |
|---|---|---|---|
| 1 | One hour in San Francisco, 39 elsewhere in California | `escalate` | Under the two-hour test, and the other 39 may be in a city with its own rate |
| 2 | Hours in the city unknown, pay between the state and city rates | `needs_info` | The two-hour test decides it |
| 3 | New York at $10.00, and at $7.00 | `escalate`, `violation` | We hold no New York rate, but $7.00 is below the federal floor. Assumes federal coverage |
| 4 | Workweek crossing 1 January | Hourly: by day. Salary: `escalate` if the answer differs | Conclusion 10 |
| 5 | Monthly salary at the threshold | $3,399.07 passes, $3,399.06 fails | 784.40 x 52 / 12 = 3,399.0666... |
| 6 | Zero hours, negative pay, 200 hours | Rejected as input | A week has 168 hours. Zero pay is accepted, because unpaid work is a real violation |
| 7 | Fast food worker in San Francisco | `needs_info` between $19.61 and $20.00 | The missing fact is whether the chain has more than 60 locations |
| 8 | Classification not stated | `needs_info` | If exempt or a contractor, the answer is `escalate` |
| 9 | Pay in another currency | Pay is left unknown | Converting would need an exchange rate the law does not define |
| 10 | "SF", "san francisco", "South San Francisco" | The first two match, the third does not | It is a separate city, so names match exactly or not at all |

## Sources that disagreed

- **Fast food chain size:** "at least 60" in the DIR FAQ, "more than 60" in Labor Code 1474(a). The statute wins.
- **San José employers:** the 2022 notice limits the rate to employers that pay the city's business tax or have a facility there. The 2024 notice leaves this out. It is listed as an assumption.
- **Los Angeles and Berkeley:** their pages give a two-hour test without saying "per week". The other cities say per week, and the engine treats all of them that way.
- **Health care safety net schedule:** the DIR table skips from 6/30/32 to 7/1/33. The table stops at 2028 here, so the gap has no effect.

## Not covered

Overtime, meal and rest breaks, piece rates and commissions, meal and lodging credits, the farm and small-business exemptions in federal law, public contract and living wage rates, and hotel rates in Los Angeles, San Diego and Oakland.

## Questions for a lawyer

1. **Does a claimed "nonexempt" label ever need checking for a minimum wage question?** Reading A: no, since nonexempt workers have the most protection. Reading B: yes, since some workers are outside the law entirely, such as outside salespeople. We use A. Under B, the engine would ask about the role.
2. **Is a burden-of-proof rule enough to call a fast food case a violation?** The FAQ says the employer must prove an exemption. Reading A: so a violation is the right default. Reading B: escalate until the exemption is ruled out. We use A and state the assumption.
3. **When a California salary covers 40 hours but daily hours pass eight, is the minimum wage check still valid?** Reading A: yes, daily overtime is a separate claim. Reading B: the regular hours shrink, which raises the hourly rate. Both give the same or a better rate for the employer, so a `pass` stands, but a `violation` could change.
4. **Do Los Angeles and Berkeley apply the two-hour test per week?** If it is per pay period or in total, workers with very short weekly hours would be covered when we say they are not.
5. **Can other cities' rates be waived by a union contract, as San Francisco's can?** We state the assumption for every city. If not, it can be removed for the others.
