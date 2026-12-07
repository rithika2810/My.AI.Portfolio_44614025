# NGO Donation Insight & Thank-You Writer

## Problem and dataset source

NGO staff need a clear view of campaign and monthly donation trends and must send warm, accurate
thank-you letters. The app uses the synthetic `data/donations.csv` sample with 120 masked records.
The CSV contains donation_id, donor_ref, campaign, amount, donated_on, donor_type, and first_time.

## AI workflow

1. Upload or use the sample CSV.
2. Pandas validates columns, parses values, and computes all totals, averages, monthly values,
   and repeat-donor rate.
3. Groq receives only the selected donor context or monthly aggregate payload.
4. A letter draft is checked for digits and protected values.
5. Python inserts the exact amount and campaign into the final letter.

## Model used

`openai/gpt-oss-20b` via the Groq API.

## Test results

See [test-log.md](test-log.md). The first test run covers normal filters, missing campaign,
large corporate values, invalid files, API behavior, and AI validation.

## Prompt improvement and re-test

The letter prompt was tightened to prohibit numbers and campaign names; final values are inserted
in Python. This re-test approach is recorded honestly in [test-log.md](test-log.md).

## Responsible AI checks

- Only masked donor references are used.
- No real personal or confidential data is required.
- Counts and money calculations are performed only with Pandas.
- The AI is not allowed to promise impact figures.
- Letter drafts containing digits or protected values are rejected.
- Missing campaigns are shown as "Unspecified".

## Live app link

Add the deployed Streamlit Community Cloud URL here after deployment.
