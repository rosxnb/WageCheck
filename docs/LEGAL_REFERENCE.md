# Legal reference

Every rate and legal rule WageCheck relies on, with the exact words of the source.

This file is generated from `src/wagecheck/rules/`. Change the data there, then run
`uv run wagecheck reference`. To check that every quote is still at its source, run
`uv run wagecheck sources`.

- **Read** says how the source was opened. *Direct* means a script can fetch it. *Browser* means
  the site refuses scripts, so it was read in a browser. *Search excerpt* means only an excerpt
  was seen and the page itself was not opened.
- **Reviewed** stays "not yet" until a person has read the source and agrees.

This is an engineering project, not legal advice.

## Rates

### Federal

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $7.25 | 2009-07-24 | 2026-12-15 | `us-2009-07-24` |

[29 U.S.C. 206(a)(1)(C)](https://www.govinfo.gov/link/uscode/29/206?link-type=html). Read: direct, 2026-12-15. Reviewed: not yet.

> $7.25 an hour, beginning 24 months after that 60th day

### California

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $16.50 | 2025-01-01 | next row | `us-ca-2025-01-01` |
| $16.90 | 2026-01-01 | next row | `us-ca-2026-01-01` |
| $17.40 | 2027-01-01 | 2027-12-31 | `us-ca-2027-01-01` |

[California DIR, Minimum Wage FAQ, question 1](https://www.dir.ca.gov/dlse/faq_minimumwage.htm). Read: direct, 2026-12-15. Reviewed: not yet.

> January 1, 2025 $16.50/hour $16.50/hour

> January 1, 2026 $16.90/hour $16.90/hour

[California DIR, News Release 2026-66](https://www.dir.ca.gov/DIRNews/2026/2026-66.html). Read: direct, 2026-12-15. Reviewed: not yet.

> Beginning January 1, 2027, California’s statewide minimum wage will increase to $17.40 per hour

### California fast food

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $20.00 | 2024-04-01 | 2026-12-15 | `us-ca-fast-food-2024-04-01` |

[California Labor Code 1475(d)(2)(A)](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=LAB&sectionNum=1475.). Read: browser, 2026-12-15. Reviewed: not yet.

> The hourly minimum wage for fast food restaurant employees shall be twenty dollars ($20) per hour, effective April 1, 2024.

### California health care: 10,000 or more employees

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $23.00 | 2024-10-16 | next row | `us-ca-health-large-system-2024-10-16` |
| $24.00 | 2025-07-01 | next row | `us-ca-health-large-system-2025-07-01` |
| $25.00 | 2026-07-01 | 2027-12-31 | `us-ca-health-large-system-2026-07-01` |

[California DIR, Health Care Worker Minimum Wage FAQ, question 12 (Labor Code 1182.14)](https://www.dir.ca.gov/dlse/Health-Care-Worker-Minimum-Wage-FAQ.htm). Read: direct, 2026-12-15. Reviewed: not yet.

> 10/16/24 to 6/30/25: $23

> 7/1/25 to 6/30/26: $24

> 7/1/26 to 12/31/27: $25

### California health care: dialysis clinics

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $23.00 | 2024-10-16 | next row | `us-ca-health-dialysis-2024-10-16` |
| $24.00 | 2025-07-01 | next row | `us-ca-health-dialysis-2025-07-01` |
| $25.00 | 2026-07-01 | 2027-12-31 | `us-ca-health-dialysis-2026-07-01` |

[California DIR, Health Care Worker Minimum Wage FAQ, question 12 (Labor Code 1182.14)](https://www.dir.ca.gov/dlse/Health-Care-Worker-Minimum-Wage-FAQ.htm). Read: direct, 2026-12-15. Reviewed: not yet.

> 10/16/24 to 6/30/25: $23

> 7/1/25 to 6/30/26: $24

> 7/1/26 to 12/31/27: $25

### California health care: safety net hospitals

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $18.00 | 2024-10-16 | next row | `us-ca-health-safety-net-2024-10-16` |
| $18.63 | 2025-07-01 | next row | `us-ca-health-safety-net-2025-07-01` |
| $19.28 | 2026-07-01 | next row | `us-ca-health-safety-net-2026-07-01` |
| $19.95 | 2027-07-01 | 2028-06-30 | `us-ca-health-safety-net-2027-07-01` |

[California DIR, Health Care Worker Minimum Wage FAQ, question 12 (Labor Code 1182.14)](https://www.dir.ca.gov/dlse/Health-Care-Worker-Minimum-Wage-FAQ.htm). Read: direct, 2026-12-15. Reviewed: not yet.

> 10/16/24 to 6/30/25: $18

> 7/1/25 to 6/30/26: $18.63

> 7/1/26 to 6/30/27: $19.28

> 7/1/27 to 6/30/28: $19.95

### California health care: community and rural clinics

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $21.00 | 2024-10-16 | next row | `us-ca-health-community-clinic-2024-10-16` |
| $22.00 | 2026-07-01 | next row | `us-ca-health-community-clinic-2026-07-01` |
| $25.00 | 2027-07-01 | 2028-12-31 | `us-ca-health-community-clinic-2027-07-01` |

[California DIR, Health Care Worker Minimum Wage FAQ, question 12 (Labor Code 1182.14)](https://www.dir.ca.gov/dlse/Health-Care-Worker-Minimum-Wage-FAQ.htm). Read: direct, 2026-12-15. Reviewed: not yet.

> 10/16/24 to 6/30/26: $21

> 7/1/26 to 6/30/27: $22

> 7/1/27 to 12/31/28: $25

### California health care: other covered facilities

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $21.00 | 2024-10-16 | next row | `us-ca-health-other-covered-2024-10-16` |
| $23.00 | 2026-07-01 | 2028-06-30 | `us-ca-health-other-covered-2026-07-01` |

[California DIR, Health Care Worker Minimum Wage FAQ, question 12 (Labor Code 1182.14)](https://www.dir.ca.gov/dlse/Health-Care-Worker-Minimum-Wage-FAQ.htm). Read: direct, 2026-12-15. Reviewed: not yet.

> 10/16/24 to 6/30/26: $21

> 7/1/26 to 6/30/28: $23

### California farm work under an approved job order

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $20.40 | 2027-01-01 | 2027-12-31 | `us-ca-agriculture-2027-01-01` |

[California DIR, Minimum Wage page (AB 2646)](https://www.dir.ca.gov/dlse/minimum_wage.htm). Read: direct, 2026-12-15. Reviewed: not yet.

> Starting January 1, 2027, approved agricultural employees and corresponding employees must be paid $20.40 per hour.

### San Francisco

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $19.18 | 2025-07-01 | next row | `us-ca-sf-2025-07-01` |
| $19.61 | 2026-07-01 | 2027-06-30 | `us-ca-sf-2026-07-01` |

[San Francisco OLSE, official Minimum Wage Ordinance notice, 2025](https://media.api.sf.gov/documents/July2025_Minimum_Wage_Poster_rSo1dsU.pdf). Read: direct, 2026-12-15. Reviewed: not yet.

> Beginning July 1, 2025, employers must pay all employees who work in San Francisco (including temporary and part-time employees) at least $19.18 per hour.

[San Francisco OLSE, official Minimum Wage Ordinance notice, 2026](https://media.api.sf.gov/documents/2025_MWO_poster_June2025_DLZ5u8Y.pdf). Read: direct, 2026-12-15. Reviewed: not yet.

> Beginning July 1, 2026, employers must pay all employees who work in San Francisco (including temporary and part-time employees) at least $19.61 per hour.

### Los Angeles

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $17.87 | 2025-07-01 | next row | `us-ca-la-2025-07-01` |
| $18.42 | 2026-07-01 | 2027-06-30 | `us-ca-la-2026-07-01` |

[Los Angeles Office of Wage Standards, official notice, 2026](https://wagesla.lacity.gov/sites/g/files/wph1941/files/2026-04/MWO-Notice-2026%208x11%20-%20English%20ADA260304.pdf). Read: direct, 2026-12-15. Reviewed: not yet.

> 7/1/2025 $17.87

> 7/1/2026 $18.42

### San Diego

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $17.25 | 2025-01-01 | next row | `us-ca-sd-2025-01-01` |
| $17.75 | 2026-01-01 | next row | `us-ca-sd-2026-01-01` |
| $18.35 | 2027-01-01 | 2027-12-31 | `us-ca-sd-2027-01-01` |

[City of San Diego, Earned Sick Leave and Minimum Wage Ordinance page](https://www.sandiego.gov/compliance/labor-standards-enforcement/earned-sick-leave-minimum-wage-ordinance). Read: direct, 2026-12-15. Reviewed: not yet.

> January 1, 2025 $17.25

> January 1, 2026 $17.75

[City of San Diego, official minimum wage notice, 2027](https://www.sandiego.gov/sites/default/files/2026-09/2027-minimum-wage-notice-5-languages-sept-2026.pdf). Read: direct, 2026-12-15. Reviewed: not yet.

> must be paid wages of not less than $18.35 per hour for all hours worked within the City's geographic boundaries

### San José

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $17.95 | 2025-01-01 | next row | `us-ca-sj-2025-01-01` |
| $18.45 | 2026-01-01 | next row | `us-ca-sj-2026-01-01` |
| $19.00 | 2027-01-01 | 2027-12-31 | `us-ca-sj-2027-01-01` |

[City of San José, Minimum Wage Ordinance page](https://www.sanjoseca.gov/your-government/departments-offices/public-works/labor-compliance/minimum-wage-ordinance). Read: direct, 2026-12-15. Reviewed: not yet.

> January 1, 2025 to December 31, 2025 $17.95

> Starting January 1, 2027, the City of Santa Jose’s minimum wage will increase from $18.45 (2026 minimum wage rate) to $19.00 per hour.

### Oakland

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $17.34 | 2026-01-01 | 2026-12-31 | `us-ca-oakland-2026-01-01` |

[City of Oakland, Minimum Wage, Sick Leave, and Other Labor Laws page](https://www.oaklandca.gov/Government/Departments/Workplace-Employment-Standards/Oakland-Minimum-Wage-Sick-Leave-and-Other-Labor-Laws). Read: direct, 2026-12-15. Reviewed: not yet.

> City Minimum Wage Effective January 1, 2026: $17.34 per hour.

### Berkeley

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $19.61 | 2026-07-01 | 2027-06-30 | `us-ca-berkeley-2026-07-01` |

[City of Berkeley, Workforce Standards and Enforcement page](https://berkeleyca.gov/doing-business/operating-berkeley/employer-requirements/workforce-standards-and-enforcement). Read: direct, 2026-12-15. Reviewed: not yet.

> $19.61/hour: Effective July 1, 2026

### Emeryville

| Rate | From | Verified through | Rule ID |
|---|---|---|---|
| $19.90 | 2025-07-01 | next row | `us-ca-emeryville-2025-07-01` |
| $20.34 | 2026-07-01 | 2027-06-30 | `us-ca-emeryville-2026-07-01` |

[City of Emeryville, Minimum Wage Ordinance page](https://www.emeryville.org/Services/Business/Permits-Regulations/Minimum-Wage-Ordinance). Read: direct, 2026-12-15. Reviewed: not yet.

> July 1, 2025 $19.90 (CPI) (all businesses)

> July 1, 2026 $20.34 (CPI) (all businesses)

## Rules

### How the layers combine

**Federal law is a floor. A higher state or city rate still applies.**

> No provision of this chapter or of any order thereunder shall excuse noncompliance with any Federal or State law or municipal ordinance establishing a minimum wage higher than the minimum wage established under this chapter

[29 U.S.C. 218(a)](https://www.govinfo.gov/link/uscode/29/218?link-type=html) (statute). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: All California checks. ID: `flsa-floor`

**In California the worker gets the highest of the federal, state and local rates.**

> when there are conflicting requirements in the laws, the employer must follow the stricter standard; that is, the one that is the most beneficial to the employee

[California DIR, Minimum Wage FAQ, question 3](https://www.dir.ca.gov/dlse/faq_minimumwage.htm) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: engine: the highest applicable rate is required. ID: `ca-most-protective`

**Paying less than the state or local minimum is unlawful in California.**

> the payment of a lower wage than the minimum so fixed is unlawful

[California Labor Code 1197](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=LAB&sectionNum=1197.) (statute). Read: browser, 2026-12-15. Reviewed: not yet.  
Used for: Every California violation. ID: `ca-lower-wage-unlawful`

**A worker or union cannot agree to less than the federal minimum.**

> The Fair Labor Standards Act provides minimum standards that may be exceeded, but cannot be waived or reduced.

[29 CFR 541.4](https://www.ecfr.gov/current/title-29/section-541.4) (regulation). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Background: an agreement to lower pay never changes a verdict. ID: `flsa-no-waiver`

**A union contract can waive San Francisco's rate, if it says so clearly. The state rate cannot be waived.**

> cannot be waived by an employee except through a bona fide collective bargaining agreement

[San Francisco OLSE, Minimum Wage Ordinance FAQ (2018), question 10](https://media.api.sf.gov/documents/287._MWO_2019_FAQs_-_English_12V_update_0.pdf) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: The union contract assumption on every city violation. ID: `sf-union-waiver`

### Texas

**Texas has no rate of its own. It adopts the federal one.**

> an employer shall pay to each employee the federal minimum wage under Section 6, Fair Labor Standards Act of 1938 (29 U.S.C. Section 206)

[Texas Labor Code 62.051](https://tcss.legis.texas.gov/resources/LA/htm/LA.62.htm) (statute). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Texas checks: the answer is the same whether or not federal law covers the employer. ID: `tx-adopts-federal-rate`

**The Texas chapter does not apply to people the federal act covers, so a typical violation cites federal law.**

> do not apply to a person covered by the Fair Labor Standards Act of 1938

[Texas Labor Code 62.151](https://tcss.legis.texas.gov/resources/LA/htm/LA.62.htm) (statute). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Texas checks. ID: `tx-yields-to-federal`

**Texas cities cannot set their own minimum wage for private employers, except in public contracts.**

> the minimum wage provided by this chapter supersedes a wage established in an ordinance, order, or charter provision governing wages in private employment, other than wages under a public contract

[Texas Labor Code 62.0515(a)](https://tcss.legis.texas.gov/resources/LA/htm/LA.62.htm) (statute). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Texas checks never ask for a city. ID: `tx-no-city-rates`

### Salaries

**A salary must work out to at least the hourly minimum.**

> whatever the basis on which the workers are paid, whether it be monthly, weekly, or on a piecework basis, they must receive at least the equivalent of the minimum hourly rate

[29 CFR 776.5](https://www.ecfr.gov/current/title-29/section-776.5) (regulation). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Every salaried check. ID: `salary-must-meet-hourly-rate`

**Monthly pay becomes weekly pay by multiplying by 12 and dividing by 52, not by dividing by 4. Semimonthly uses 24 and 52.**

> A monthly salary is subject to translation to its equivalent weekly wage by multiplying by 12 (the number of months) and dividing by 52 (the number of weeks).

[29 CFR 778.113(b)](https://www.ecfr.gov/current/title-29/section-778.113) (regulation). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: engine: PERIODS_PER_YEAR. ID: `salary-to-weekly`

**A California nonexempt salary pays only for non-overtime hours, so it cannot be spread over more than 40 a week.**

> Payment of a fixed salary to a nonexempt employee shall be deemed to provide compensation only for the employee’s regular, nonovertime hours, notwithstanding any private agreement to the contrary.

[California Labor Code 515(d)(2)](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=LAB&sectionNum=515.) (statute). Read: browser, 2026-12-15. Reviewed: not yet.  
Used for: engine: California salaries over 40 hours. ID: `ca-salary-covers-regular-hours`

**California does not let pay promised for some hours cover hours the contract leaves unpaid, even if the average is high enough.**

> The court reasoned that an employer who promises to compensate particular hours worked at a particular rate cannot borrow some of that compensation and apply it to other compensable hours

[Oman v. Delta Air Lines (Cal. 2020) S248726, discussing Armenta v. Osmose (2005)](https://courts.ca.gov/opinions/archive/S248726.PDF) (court). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: The 'salary covers all hours' assumption in California. ID: `ca-no-borrowing`

### Tips

**Federal law allows tips to count toward the minimum for workers who regularly get more than $30 a month in tips.**

> any employee engaged in an occupation in which he customarily and regularly receives more than $30 a month in tips

[29 U.S.C. 203(t), with the credit itself in 203(m)(2)](https://www.govinfo.gov/link/uscode/29/203?link-type=html) (statute). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Outside California, a tipped worker below the rate is escalated. ID: `flsa-tipped`

**Tips never count toward the minimum wage in California.**

> An employer may not use an employee's tips as a credit toward its obligation to pay the minimum wage per hour.

[California DIR, Minimum Wage FAQ, question 8](https://www.dir.ca.gov/dlse/faq_minimumwage.htm) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: California checks never ask about tips. ID: `ca-no-tip-credit`

### Lower lawful rates

**Federal law allows $4.25 an hour for workers under 20 in their first 90 days.**

> during the first 90 consecutive calendar days after such employee is initially employed by such employer, a wage which is not less than $4.25 an hour

[29 U.S.C. 206(g)(1)](https://www.govinfo.gov/link/uscode/29/206?link-type=html) (statute). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Assumption on every federal violation. ID: `flsa-youth-wage`

**California allows 85% of the minimum for learners during their first 160 hours.**

> may be paid not less than 85 percent of the minimum wage rounded to the nearest nickel during their first 160 hours of employment

[California DIR, Minimum Wage FAQ, question 4](https://www.dir.ca.gov/dlse/faq_minimumwage.htm) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Assumption on every California violation. ID: `ca-learners`

### Fast food

**The $20 rate covers limited-service restaurants in a chain of MORE than 60 locations nationally. The DIR FAQ says 'at least 60'. The statute wins, so exactly 60 is not enough.**

> a set of limited-service restaurants consisting of more than 60 establishments nationally

[California Labor Code 1474(a)](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=LAB&sectionNum=1474.) (statute). Read: browser, 2026-12-15. Reviewed: not yet.  
Used for: PayFacts.fast_food_chain_over_60. ID: `ca-fast-food-chain-size`

**Some restaurants in such chains are exempt: in-house bakeries selling bread, and those in grocery stores, airports, hotels, large event centers, theme parks, museums and casinos. The employer must prove the exemption.**

> Your employer will carry the burden of showing they are not covered by the new law.

[California DIR, Fast Food Minimum Wage FAQ](https://www.dir.ca.gov/dlse/Fast-Food-Minimum-Wage-FAQ.htm) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Assumption on every fast food violation. ID: `ca-fast-food-exemptions`

**A higher general city rate also applies to fast food workers.**

> The fast food restaurant establishment then must pay the higher local minimum wage.

[California DIR, Fast Food Minimum Wage FAQ](https://www.dir.ca.gov/dlse/Fast-Food-Minimum-Wage-FAQ.htm) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Emeryville ($20.34) beats the fast food rate ($20.00). ID: `ca-fast-food-local-rate`

### Health care

**Only workers providing care or support services at a covered facility get the higher rate, and the rate depends on the type of facility.**

> Only the health care workers providing services for covered health care facilities are entitled to the increased minimum wage.

[California DIR, Health Care Worker Minimum Wage FAQ, question 4](https://www.dir.ca.gov/dlse/Health-Care-Worker-Minimum-Wage-FAQ.htm) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: PayFacts.health_facility. ID: `ca-health-care-coverage`

### Agriculture

**The higher farm rate covers workers hired from outside the state under an approved job order, and California residents doing the same work beside them.**

> who performs the same, or substantially similar, work during the same time period as an approved agricultural employee employed by the same employer in the same county

[California DIR, Minimum Wage page (AB 2646)](https://www.dir.ca.gov/dlse/minimum_wage.htm) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: PayFacts.agricultural_job_order. ID: `ca-agriculture-coverage`

### City coverage

**San Francisco's rate applies to anyone who works at least two hours in the city in a week.**

> In a particular week performs at least two (2) hours of work for an Employer within the geographic boundaries of the City

[San Francisco Labor and Employment Code 1.3](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_laboremployment/0-0-0-6) (statute). Read: browser, 2026-12-15. Reviewed: not yet.  
Used for: engine: CITY_HOURS_TEST. ID: `sf-two-hours`

**The city rate is owed for hours worked inside the city, not for the whole week.**

> Employers shall pay Employees no less than the Minimum Wage for each hour worked within the geographic boundaries of the City.

[San Francisco Labor and Employment Code 1.4(a)](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_laboremployment/0-0-0-6) (statute). Read: browser, 2026-12-15. Reviewed: not yet.  
Used for: engine: hours worked outside the city are not judged by the city rate. ID: `sf-hours-inside-city`

**Los Angeles uses a two-hour test. The memo does not say 'per week'.**

> those who perform at least two hours of work within the geographic boundaries of the City for an Employer

[Los Angeles Bureau of Contract Administration, minimum wage memo, 30 January 2026](https://wagesla.lacity.gov/sites/g/files/wph1941/files/2026-04/2026%20MWR%20Increase%20Memo%2001-30-26%20ADA%20Final.pdf) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: engine: CITY_HOURS_TEST. ID: `la-two-hours`

**San Diego uses the same two-hour weekly test.**

> employees who perform at least two (2) hours of work in one work week within the geographic boundaries of the City of San Diego

[City of San Diego, official minimum wage notice, 2027](https://www.sandiego.gov/sites/default/files/2026-09/2027-minimum-wage-notice-5-languages-sept-2026.pdf) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: engine: CITY_HOURS_TEST. ID: `sd-two-hours`

**Oakland uses the same two-hour weekly test.**

> applies employers with employees who work 2 or more hours in a week

[City of Oakland, Minimum Wage, Sick Leave, and Other Labor Laws page](https://www.oaklandca.gov/Government/Departments/Workplace-Employment-Standards/Oakland-Minimum-Wage-Sick-Leave-and-Other-Labor-Laws) (guidance). Read: browser, 2026-12-15. Reviewed: not yet.  
Used for: engine: CITY_HOURS_TEST. ID: `oakland-two-hours`

**Berkeley uses a two-hour test. Its page does not say 'per week'.**

> The minimum wage standard applies to all employees who work at least two hours in the geographical limits of Berkeley

[City of Berkeley, Workforce Standards and Enforcement page](https://berkeleyca.gov/doing-business/operating-berkeley/employer-requirements/workforce-standards-and-enforcement) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: engine: CITY_HOURS_TEST. ID: `berkeley-two-hours`

**Emeryville uses the same two-hour weekly test.**

> who performs at least two hours of work in a calendar week within the geographic boundaries of the City of Emeryville

[City of Emeryville, 2026 official notice](https://www.emeryville.org/files/assets/city/v/1/2026-business-official-notice-english.pdf) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: engine: CITY_HOURS_TEST. ID: `emeryville-two-hours`

**San José uses the same two-hour weekly test.**

> You qualify if you work 2 or more hours per week.

[City of San José, official minimum wage notice, 2024](https://sanjoseca.gov/home/showpublisheddocument/106162/638337448022600000) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: engine: CITY_HOURS_TEST. ID: `san-jose-two-hours`

**San José's rate binds employers that pay its business tax or have a facility in the city.**

> employers who are subject to the San Jose Business License Tax or who maintain a facility in San Jose

[City of San José, official minimum wage notice, 2022](https://sanjoseca.gov/home/showpublisheddocument/80936/637768050476030000) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Assumption on San José violations. ID: `san-jose-employers`

**San Diego has separate, higher rates for large hotels, event centers and amusement parks. Los Angeles and Oakland have separate hotel rates too. These are not in our table, so hospitality work there is escalated.**

> Hotels & Amusement Parks: $19.00/hour

[City of San Diego, Hospitality Minimum Wage Ordinance fact sheet](https://www.sandiego.gov/sites/default/files/2026-08/hmwo-fact-sheet-employer.pdf) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: engine: HOSPITALITY_RATE_CITIES. ID: `sd-hospitality`

### Escalated questions

**Whether a worker is exempt depends on their duties as well as salary, so an employer's claim does not settle it.**

> primarily engaged in the duties that meet the test of the exemption

[California Labor Code 515(a)](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=LAB&sectionNum=515.) (statute). Read: browser, 2026-12-15. Reviewed: not yet.  
Used for: engine: claimed exempt workers are escalated. ID: `exempt-duties-test`

**Whether someone is an employee or a contractor is a legal question about how they actually work.**

> A fact-specific inquiry determines whether a person is an employee or an independent contractor.

[San Francisco OLSE, Minimum Wage Ordinance FAQ (2018), question 9](https://media.api.sf.gov/documents/287._MWO_2019_FAQs_-_English_12V_update_0.pdf) (guidance). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: engine: contractors are escalated. ID: `contractor-fact-specific`

**Federal law covers workers in interstate commerce and businesses with at least $500,000 in annual sales. Documents rarely show this, so it is stated as an assumption.**

> is an enterprise whose annual gross volume of sales made or business done is not less than $500,000

[29 U.S.C. 203(s)(1)(A)(ii)](https://www.govinfo.gov/link/uscode/29/203?link-type=html) (statute). Read: direct, 2026-12-15. Reviewed: not yet.  
Used for: Assumption on federal violations outside Texas and California. ID: `flsa-coverage`
