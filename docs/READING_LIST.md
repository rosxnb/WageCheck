# Reading list

Primary sources for minimum wage in the US, California, San Francisco and Texas. Read in order. Parts 1 to 4 are enough to write the engine (about 4 hours). Part 5 covers what the engine escalates, and Part 6 is for interviews.

The exact quotes used by the engine are in [LEGAL_REFERENCE.md](LEGAL_REFERENCE.md), and the conclusions are in [RESEARCH_LOG.md](RESEARCH_LOG.md). This list is for learning the area in order.

**Opened** means the relevant text was read at the official source between 12 and 15 Dec 2026, some of it in a browser. **Not opened** means nothing about it has been checked. Links marked † are standard addresses for the section and were not tested.

## 1. How US wage law is layered (30 min)

Federal law sets a floor. States and cities can go higher. Usually the worker gets the highest rate that applies to them.

| Read | Status | Answer this |
|---|---|---|
| [29 U.S.C. 218(a)](https://www.govinfo.gov/link/uscode/29/218?link-type=html) | Opened | Which words let a city rate beat the federal one? |
| [29 CFR 541.4](https://www.ecfr.gov/current/title-29/section-541.4) and [778.5](https://www.ecfr.gov/current/title-29/section-778.5) † | Opened (text via the eCFR API) | Can a worker agree to less than the minimum? |
| [California DIR minimum wage FAQ](https://www.dir.ca.gov/dlse/faq_minimumwage.htm), questions 3 and 5 | Opened | How does California say conflicts are resolved? |

**Know the difference between:** a statute (passed by a legislature), a regulation (agency rules made under a statute), and guidance (an agency's reading, usually not binding). Cite the strongest one you have.

## 2. The federal floor (75 min)

| Read | Status | Answer this |
|---|---|---|
| [29 U.S.C. 206(a)(1)](https://www.govinfo.gov/link/uscode/29/206?link-type=html) | Opened | The statute never says "July 24, 2009". Derive that date from the text. |
| [29 U.S.C. 206(g)](https://www.govinfo.gov/link/uscode/29/206?link-type=html) | Opened | Who can lawfully be paid less for their first 90 days? Which fact would we need? |
| [29 U.S.C. 203](https://www.govinfo.gov/link/uscode/29/203?link-type=html) (e), (g), (m), (s), (t) | Opened | What makes an employer covered at all? What does "employ" include? |
| [29 CFR 776.2 to 776.5](https://www.ecfr.gov/current/title-29/part-776) † | Opened (API) | How is a salaried worker compared with an hourly minimum? |
| [29 CFR 778.113](https://www.ecfr.gov/current/title-29/section-778.113) † | Opened (API) | How do you turn a monthly salary into a weekly one? Why isn't it "divide by 4"? |
| [29 CFR 785.11 to 785.19](https://www.ecfr.gov/current/title-29/part-785) † | Section list only | Do unpaid breaks and unrequested extra work count as hours? |
| [DOL Fact Sheet 14, coverage](https://www.dol.gov/agencies/whd/fact-sheets/14-flsa-coverage) | Not opened | Is there a simple test for "covered"? |

## 3. California and San Francisco (75 min)

| Read | Status | Answer this |
|---|---|---|
| [California DIR minimum wage FAQ](https://www.dir.ca.gov/dlse/faq_minimumwage.htm) | Opened | Which industries have their own higher rate? Can tips count? |
| [DIR News Release 2026-66](https://www.dir.ca.gov/DIRNews/2026/2026-66.html) | Opened | Why does the exempt salary threshold move with the minimum wage? |
| [Labor Code 1182.12](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=LAB&sectionNum=1182.12.) | Opened (browser) | How is each year's rate calculated, and by when must it be announced? |
| [Labor Code 1197](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=LAB&sectionNum=1197.) † | Opened (browser) | Which sentence makes paying less unlawful? |
| [Wage Order 5, section 4](https://www.dir.ca.gov/IWC/WageOrders2025/IWCArticle05.pdf) | Opened (2025 edition) | The order says "for all hours worked". Why might that matter? |
| [San Francisco 2026 official notice](https://media.api.sf.gov/documents/2025_MWO_poster_June2025_DLZ5u8Y.pdf) | Opened | What is the weekly hours test? |
| [San Francisco ordinance FAQ](https://media.api.sf.gov/documents/287._MWO_2019_FAQs_-_English_12V_update_0.pdf) | Opened (dated 2018) | Compare question 10 here with question 5 of the state FAQ. Can a union contract waive each one? |
| [San Francisco Labor and Employment Code, Article 1](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_laboremployment/0-0-0-6) | 1.3 and 1.4 opened (browser) | Does the code still match the 2018 FAQ? |
| [UC Berkeley inventory of local minimum wages](https://laborcenter.berkeley.edu/inventory-of-us-city-and-county-minimum-wage-ordinances) | Not opened | How many California cities would we need to cover? (Not a primary source: use it to find ordinances.) |

## 4. Texas (30 min)

All from [Texas Labor Code chapter 62](https://tcss.legis.texas.gov/resources/LA/htm/LA.62.htm), opened.

| Section | Answer this |
|---|---|
| 62.051 | Where does the Texas rate come from? |
| 62.151 | Who does the chapter not apply to? So which law should a typical Texas `violation` cite? |
| 62.0515 | Can Houston set its own minimum wage for private employers? What is the exception? |
| 62.052 | Compare the monthly tip amount with 29 U.S.C. 203(t). Does the mismatch ever matter, given 62.151? |

## 5. What we escalate, and why (60 min)

You need to explain these, not implement them.

| Topic | Read | Status | Why it's hard |
|---|---|---|---|
| Exempt workers | [29 U.S.C. 213(a)(1)](https://www.govinfo.gov/link/uscode/29/213?link-type=html), [29 CFR 541.2, 541.100, 541.600, 541.602](https://www.ecfr.gov/current/title-29/part-541) † | Opened | Job duties decide it, and a title or salary alone doesn't |
| California's exempt test | [Labor Code 515](https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=LAB&sectionNum=515.), [DIR overtime exemptions FAQ](https://www.dir.ca.gov/dlse/FAQ_OvertimeExemptions.htm) | 515 (a) and (d) opened (browser), FAQ reachable | Higher salary floor than federal, and a different duties test |
| Tips | [29 CFR 531.50 to 531.59](https://www.ecfr.gov/current/title-29/part-531) †, [DIR tips FAQ](https://www.dir.ca.gov/dlse/faq_tipsandgratutities.htm) | Section list only, FAQ reachable | Allowed toward the minimum federally, not in California |
| Averaging over a week | [Oman v. Delta Air Lines (Cal. 2020)](https://courts.ca.gov/opinions/archive/S248726.PDF), which discusses Armenta v. Osmose (2005). Search it for "averag" | Opened (those passages only) | California doesn't let pay for some hours cover hours the contract leaves unpaid. But day or salary pay can still be averaged over the hours it covers. Which of those is our salary conversion? |
| Contractors | San Francisco FAQ, question 9 | Opened | Whether someone is an employee is itself a legal question |
| Overtime | [29 U.S.C. 207(a)](https://www.govinfo.gov/link/uscode/29/207?link-type=html), [DIR overtime FAQ](https://www.dir.ca.gov/dlse/faq_overtime.htm) | 207(a) opened, FAQ reachable | California counts by the day as well as the week. Out of scope for this version. |

## 6. Two stories worth knowing (20 min)

**A rule that was struck down.** The federal exempt salary floor is $684 a week. A 2024 rule raised it, courts vacated that rule, and the regulation was formally restored on 15 May 2026. Read both and note which dates each was in force: [2024 rule](https://www.federalregister.gov/documents/2024/04/26/2024-08038/defining-and-delimiting-the-exemptions-for-executive-administrative-professional-outside-sales-and), [2026 rule](https://www.federalregister.gov/documents/2026/05/15/2026-09839/defining-and-delimiting-the-exemptions-for-executive-administrative-professional-outside-sales-and) (abstract opened). *For our design:* "latest published" is not the same as "in force".

**Why we don't trust summaries.** While building this list, one calculator site gave San Francisco's July 2026 rate as $17.35. The city's own notice says $19.61. The city's 2026 notice is also stored under a file name that says "2025 June2025". *For our design:* cite the document, check what it says inside, and record when you checked.

## Edge cases

All ten are settled in [RESEARCH_LOG.md](RESEARCH_LOG.md#edge-cases), each with a test in `tests/test_engine.py`.
