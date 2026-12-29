# Overview

## Problem

- Stolen credentials, phishing, scam calls and server attacks lead to unauthorized payments.
- A payment can look approved although it was altered or made under pressure.
- Stolen money moves through several accounts within minutes.
- One bank does not see what another bank has detected.

## Solution

An independent guard checks each payment before settlement. If money still gets out, the system traces it and slows only the stolen amount.

## Features

| Feature | What it does |
|---|---|
| Signed payment | The customer device signs the exact amount and receiver |
| Risk check | Scores device, payee, amount and speed |
| Panic PIN | Silently holds a payment made under threat |
| Money trail | Shows where stolen money went |
| Sticky money | Tags and slows only the stolen amount |
| Shared alerts | Banks share hashed warnings on a permissioned ledger |
| Evidence file | Creates a case report and anchors its fingerprint |

## Out of scope

Real bank integration, real money, real customer data and production hardening.
