# Domain experts: expat finance

Delegate domain questions to these agents during requirements, and again if a question comes up later. Never answer tax, pension or investment questions from memory.

| Agent (`expat-finance:`) | Owns | Writes in `docs/domain/` |
|---|---|---|
| `portugal-tax-advisor` | Portuguese tax | `pt-tax.md` |
| `us-tax-advisor` | US tax, and the combined result | `us-tax.md`, `us-pt-cross-border.md` |
| `retirement-planning-advisor` | How much to spend, when, from which source | `retirement.md` |
| `investment-advisor` | What is held, its return, risk and cost | `investment.md` |

- **Order for cross-border questions:** Portugal, then US, then the combined result. Retirement and investment work that depends on tax comes after. Independent questions can run in parallel.
- `docs/domain/user-profile.md` says who the product serves. Experts read it first.
- Code and tests cite rule IDs. Rates, thresholds and dates are dated data with their source, never constants in code.
- **Unverified** and **Contested** rules are shown to the product owner at Gate 1. Code may rely on one only if they accept it, and the product must tell its users about the uncertainty.
- Review the rules each January, after each Portuguese State Budget and US tax act, and before each release. A rule not confirmed for the current tax year counts as Unverified.
- Before release, licensed US and Portuguese professionals confirm the rules the product calculates with. Record who and when in the rule's file.
