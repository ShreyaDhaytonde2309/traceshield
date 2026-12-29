# Overview

## Problem

- Stolen passwords, phishing, scam calls and server attacks lead to payments the customer never meant to make.
- A payment can look approved although it was altered, or made under pressure.
- Stolen money moves through several accounts within minutes, and some leaves as cash.
- Freezing a whole account harms people who received money without knowing its source.
- One bank does not see what another bank has detected.

## Solution

An independent guard checks each payment before settlement. If money still gets out, the system traces it, holds only the stolen amount and warns other banks.

## Who uses it

| User | What they do |
|---|---|
| Customer | Signs payments, and can signal a threat with the panic PIN |
| Investigator | Reviews held payments, traces money and builds evidence |
| Other banks | Read fraud alerts before their customers pay |

## Features

| Feature | What it does |
|---|---|
| Signed payments | The customer device signs the exact amount and receiver |
| Risk engine | Scores device, payee, amount, speed and fraud reports |
| Panic PIN | Silently holds a payment made under threat |
| Money trail | Shows where stolen money went |
| Sticky money | Holds only the traced amount |
| Shared alerts | Banks share keyed hashes on a ledger |
| Evidence file | Builds a case report and anchors its fingerprint |
| Attack lab | Shows each defence against a live attack |

## Design choices

- The network enforces the rules, so skipping the guard does not move money.
- A panic payment looks normal to the person forcing it.
- Holds are tied to amounts, not to whole accounts.
- The ledger stores no names and no account numbers in readable form.

## Theme

Blockchain and cybersecurity.

## Out of scope

Real bank integration, real money, real customer data and production hardening.
