# Alphadyne Asset Management Guide 2026

> Source: [https://www.quantt.co.uk/resources/alphadyne-asset-management-guide](https://www.quantt.co.uk/resources/alphadyne-asset-management-guide) · Published 2026-10-08 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A sourced 2026 guide to Alphadyne Asset Management: its $11bn investor-capital figure, global macro and rates platform, ownership, offices and careers._

## What is Alphadyne Asset Management?

Alphadyne Asset Management is a private, New York-headquartered investment manager founded in 2005. Its own description is unusually precise: a **multi-manager platform** pursuing global macro and fixed-income relative-value strategies with an absolute-return objective. That is a better starting point than treating Alphadyne as either a pure systematic fund or a single star-manager vehicle.

Founder and chief investment officer Philippe Khuong-Huu previously led Goldman Sachs's global interest-rate products group and held derivatives roles at J.P. Morgan. The 2026 regulatory filing names Jason Evans as president and chief risk officer ([Alphadyne Form ADV, 2026](https://reports.adviserinfo.sec.gov/reports/ADV/154176/PDF/154176.pdf)).

## Alphadyne at a glance

- **Established:** 2005
- **Head office:** New York
- **Investment focus:** global macro and fixed-income relative value
- **Investor capital:** approximately \$11bn at 1 January 2026
- **Regulatory AUM:** \$164.8bn at 31 December 2025
- **Reported staff:** 121 in the 2026 Form ADV data
- **Founder and CIO:** Philippe Khuong-Huu
- **Official contact:** [Alphadyne's website](https://adyne.com/)
- **Quantt directory:** [Alphadyne Asset Management](https://www.quantt.co.uk/quant-firms/alphadyne-asset-management)

The two asset figures are not interchangeable. Their difference is one of the most important facts to understand about the firm.

## Does Alphadyne manage \$11bn or \$164.8bn?

Both figures appear in Alphadyne's 2026 regulatory disclosures, but they answer different questions. Its Form ADV brochure says the investment manager had about **\$11bn in assets on a discretionary basis at 1 January 2026**. The Part 1 filing reports **\$164.8bn of regulatory AUM at 31 December 2025**.

For a derivatives-heavy macro manager, regulatory AUM can be much larger than investors' net capital because US reporting rules use gross values for certain derivatives and do not simply report fund net asset value. Quoting \$164.8bn as though Alphadyne had attracted that amount of investor capital would therefore be misleading. This guide uses \$11bn for the conventional size of the business and gives the regulatory figure separately ([Alphadyne Form ADV, 2026](https://reports.adviserinfo.sec.gov/reports/ADV/154176/PDF/154176.pdf)).

The filing also identifies three master funds: Alphadyne International, Alphadyne Global Rates and Alphadyne Diversified Strategies. Fund names and capital can change, so these are a filing-date snapshot rather than a permanent product list.

## Who owns Alphadyne and where does it operate?

Alphadyne is privately controlled. The 2026 Form ADV records Khuong-Huu as the person who sets strategic direction and shows his related entities with controlling ownership. The firm is not a subsidiary of a bank or listed asset manager.

The same filing describes sub-advisers in the United Kingdom, Japan, Hong Kong, Singapore and Denmark. Alphadyne's current contact page also lists Bangalore. The distinction matters: the regulated advisory entities are not the same thing as every group office. The global arrangement suits rates and currency markets, which trade across time zones ([Alphadyne office list, accessed 8 September 2026](https://adyne.com/); [Alphadyne Form ADV, 2026](https://reports.adviserinfo.sec.gov/reports/ADV/154176/PDF/154176.pdf)).

## What does Alphadyne actually trade?

The regulatory description says its funds use directional macro and relative-value strategies focused principally on **global interest-rate and foreign-exchange markets** across North America, Europe and Asia. Its public profile additionally mentions equity, commodity and credit markets, but it does not publish book-level allocations.

That wording supports a few careful conclusions:

- **Relative value is central.** A trade can depend on differences between related instruments, curves or countries rather than a simple forecast that bond prices will rise.
- **Directional risk is also permitted.** Alphadyne is not accurately described as a market-neutral arbitrage shop.
- **Rates and FX are the documented core.** Claims that sovereign credit, equity indices or a named systematic book are the largest strategy cannot be verified publicly.
- **Multiple managers matter.** Research and risk infrastructure must compare positions whose notionals, convexity, liquidity and stress behaviour are not directly comparable.

A simple curve steepener illustrates the point. The economic view may be about the gap between short and long yields, but the implementation must account for duration, convexity, carry, roll-down and central-bank event risk. In a multi-manager firm, it must also be aggregated with other books that may express the same factor through swaps, options or currencies.

## How is Alphadyne different from other macro funds?

Alphadyne's clearest differentiator is the combination of fixed-income specialism and a multi-manager structure. Brevan Howard and Rokos also trade global macro, but public disclosures do not support neat rankings such as "most systematic" or "most rates-focused". Those comparisons sound confident while concealing a lack of portfolio data.

For a prospective quant, the more useful comparison is organisational. A multi-manager platform needs:

- common risk and stress-testing across otherwise distinct books;
- pricing and market data that remain consistent across regions;
- attribution that can separate manager skill from shared factor exposure;
- controls around liquidity, financing and crowded relative-value positions.

That creates roles beyond signal generation. Portfolio analytics, quantitative risk, derivatives technology, data engineering and execution can all sit close to investment decisions. See the [Rokos Capital Management guide](rokos-capital-management-guide.md) and [Brevan Howard interview guide](brevan-howard-interview.md) for two related but not identical employers.

## How does Alphadyne recruit?

Alphadyne's current public site does not expose a vacancy board or standing graduate scheme. Its [leadership page](https://adyne.com/leadership.html) says the firm seeks qualified candidates from time to time and invites applications by email to <recruiting@adyne.com>, treated in confidence. Verify that address against the live site before sending personal information.

That sparse public process should shape your approach:

1.  **Apply to a specific capability.** State whether your fit is rates research, macro analysis, risk, engineering or trading support.
2.  **Show instrument knowledge.** For a rates role, know how DV01, curve risk, carry and convexity affect a relative-value trade.
3.  **Connect models to risk.** A good forecast is not enough if financing, liquidity or correlated drawdowns make it unusable.
4.  **Be clear about your contribution.** Experienced candidates should separate their own work from the team's track record without disclosing a former employer's confidential information.
5.  **Check the current requirement.** Do not infer Python, C++ or any other language from a generic firm guide when the vacancy can tell you directly.

No authoritative source reviewed on 8 September 2026 confirmed a universal 60-minute screen, take-home dataset, four-to-six-interview onsite or two-week decision time. Candidate reports may help you prepare, but they should not be presented as firm policy.

## What should candidates study?

For quantitative and risk roles, the highest-value topics are term-structure mechanics, derivatives pricing, time-series statistics and portfolio risk. You should be able to explain why a nominally hedged trade can still lose through basis, convexity, liquidity or regime change.

For technology roles, prepare around the actual system boundary. A pricing-library job is different from a data-platform job; both are different from low-latency execution. Ask how the team validates market data, reproduces historical states and controls model changes.

Macro candidates should bring one current trade idea with a falsifiable thesis. Define the catalyst, instrument, horizon, carry, stop condition and the evidence that would make you change your mind. A view without an implementation is commentary, not a trade.

Be equally prepared to explain why the trade may fail.

Our [hedge fund manager salary guide](hedge-fund-manager-salary-guide.md) explains how economics can differ across platforms. The [quant research interview questions](quant-research-interview-questions.md) page is useful for technical practice, but add rates-specific preparation.

## Pay, fund access and evidence limits

Alphadyne does not publish role-by-role compensation, and the wide pay ranges that circulate online are anecdotal estimates that vary by role, office, year and performance. Where a vacancy provides a lawful base-salary range, remember that it may exclude bonus and can apply only to one location.

The firm also does not publicly state a permanent open-or-closed status for every fund. Investor eligibility, capacity and terms belong in current offering documents, not a careers guide. This article does not offer investment advice or access to an Alphadyne fund.

## Frequently Asked Questions

### How much does Alphadyne Asset Management manage?

Its 2026 filing says approximately \$11bn of investor assets at 1 January 2026 and \$164.8bn of regulatory AUM at 31 December 2025. The larger number reflects regulatory calculation conventions and should not be read as net investor capital.

### Who founded Alphadyne?

Alphadyne identifies Philippe Khuong-Huu as a founding member and CIO. Regulatory disclosures also identify Bart Broadman as a co-founding principal; he ceased to hold any managerial or economic interest in the investment manager in January 2020.

### What strategies does Alphadyne run?

Its regulatory filing describes directional macro and relative-value strategies focused principally on global interest rates and foreign exchange. Public descriptions also mention equity, commodity and credit markets, but allocations are private.

### Where are Alphadyne's offices?

The 2026 regulatory filing identifies New York and sub-advisers in the United Kingdom, Japan, Hong Kong, Singapore and Denmark. Alphadyne's contact page, checked on 8 September 2026, also lists Bangalore. A listed office is not the same thing as a separately regulated advisory entity.

### How do I apply to Alphadyne?

Alphadyne's leadership page invites applications by email to <recruiting@adyne.com>. The site did not expose a live vacancy board when checked on 8 September 2026, and the firm does not publish a universal graduate calendar or interview sequence.
